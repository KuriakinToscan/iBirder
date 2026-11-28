#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#
#  Este programa é um software livre: você pode redistribuí-lo e/ou 
#  modificá-lo sob os termos da Licença Pública Geral GNU conforme 
#  publicada pela Free Software Foundation, tanto a versão 3 da 
#  Licença, como (a seu critério) qualquer versão posterior.
#
#  Este programa é distribuído na esperança de que possa ser útil, 
#  mas SEM NENHUMA GARANTIA; sem uma garantia implícita de 
#  ADEQUAÇÃO A QUALQUER MERCADO OU APLICAÇÃO EM PARTICULAR. 
#  Veja a Licença Pública Geral GNU para mais detalhes.
#
#  Você deve ter recebido uma cópia da Licença Pública Geral GNU 
#  junto com este programa. Se não, veja <https://www.gnu.org/licenses/>.

import time
from PySide6.QtCore import QObject, Signal, QThread, QTimer

# Importações dos Workers das Etapas
from modules.step1_identity.id_worker import LocalIdentificationWorker
from modules.step2_biology.wiki_worker import BuscadorWorker
from modules.step3_geography.iucn_worker import IUCNWorker
from modules.step4_vocalization.audio_worker import AudioWorker
from modules.step5_taxonomy.ebird_worker import EBirdWorker
from modules.step3_geography.geo_analyst import GeoAnalyst
from modules.step3_geography.conservation_worker import NationalConservationWorker
import logging

# Etapa 6: Persistência (EXIF) - Placeholder para futura integração direta
# from modules.step6_persistence.exif_manager import EXIFManager

class GeoWorker(QThread):
    """
    Worker especializado para processamento geográfico assíncrono (nominatim/biomas).
    Extraído para uma classe separada para evitar bloqueios na Thread Principal ao 
    utilizar as ferramentas do GeoAnalyst.
    """
    finished = Signal(dict)
    
    def __init__(self, lat, lon, parent=None):
        super().__init__(parent)
        self.lat = lat
        self.lon = lon
        
    def run(self):
        analyst = GeoAnalyst()
        details = analyst.get_full_details(self.lat, self.lon)
        self.finished.emit(details)

class Orchestrator(QObject):
    """
    O Cérebro Central (Pipeline de 6 Etapas).
    Gerencia a execução em cascata dos workers, o registro no SessionLogger
    e emite sinais de progresso para a Interface Gráfica, mantendo o total
    desacoplamento das regras de negócio.
    """
    
    # Emite aviso sobre atualização do app (info de core/verificacao_versao.ler_release)
    app_update_available = Signal(dict)
    app_update_verificada = Signal(dict, str, bool)  # info, erro, manual
    
    # Sinais para atualizar a Janela Principal (View)
    
    step1_identificacao_concluida = Signal(dict)
    step1_identificacao_erro = Signal(str)
    step1_progress_updated = Signal(str)  # Expondo o progresso para a UI
    
    step2_wiki_concluida = Signal(dict)
    step2_wiki_erro = Signal()
    
    step3_iucn_concluida = Signal(dict)
    step3_geo_concluida = Signal(dict)
    step3_conservacao_concluida = Signal(dict)
    
    step4_audio_concluido = Signal(list)
    step4_audio_erro = Signal()
    
    step5_ebird_concluido = Signal(dict)
    
    # Novo sinal para plotagem externa (v0.4.3)
    audio_processed = Signal(list)    # Lista de vocalizações prontas para o mapa
    limpar_painel_audio = Signal()    # Solicita que a UI limpe a lista de áudios

    def __init__(self, session_logger, parent=None):
        super().__init__(parent)
        self.session_logger = session_logger
        
        # Referências seguras para as threads
        self.id_worker = None
        self.wiki_worker = None
        self.iucn_worker = None
        self.geo_worker = None
        self.audio_worker = None
        self.ebird_worker = None
        self.conservation_worker = None
        
        self.species_cache = {} # Cache de taxonomia e geografia RAM
        self._rank_atual = "especie"  # especie, genero, familia ou ordem (identificação ao menor táxon)
        
        # Estado Geográfico Armazenado pelo Pipeline
        self.current_lat = None
        self.current_lon = None
        self.has_location = False # Flag de estado (v0.4.3)
        
        # Travas de Redundância v0.8.9
        self._last_geo_run = {"sci_name": None, "lat": None, "lon": None}

        # Controle de resultados atrasados (v1.2):
        # - _geracao muda a cada nova foto/busca manual/reset; resultados de gerações
        #   anteriores são descartados (evita misturar dados de duas aves).
        # - _tokens[etapa] muda a cada novo worker da mesma etapa (ex.: nova localização),
        #   descartando o resultado do worker substituído.
        # - Workers substituídos ainda em execução ficam em _workers_orfaos até terminarem:
        #   destruir uma QThread em execução derruba o aplicativo.
        self._geracao = 0
        self._tokens = {}
        self._workers_orfaos = []
        self._timer_orfaos = QTimer(self)
        self._timer_orfaos.setInterval(2000)
        self._timer_orfaos.timeout.connect(self._liberar_orfaos)
        
        # Aviso de nova versão do app (Releases do GitHub)
        start_ota_time = time.time()
        from core.updater import AppUpdater
        self.app_updater = AppUpdater(parent=self)
        self.app_updater.app_update_available.connect(self.app_update_available.emit)
        self.app_updater.verificacao_concluida.connect(self.app_update_verificada.emit)
        self.app_updater.check_for_updates()
        
        # Exibe performance do boot técnico no log
        ota_ms = (time.time() - start_ota_time) * 1000
        logging.debug(f"Dispatch da Thread OTA (Updater) em {ota_ms:.2f} ms")

    # --- Controle de workers e resultados atrasados ---

    def _nova_geracao(self):
        self._geracao += 1
        logging.debug(f"Nova geração do pipeline: {self._geracao}")

    def _trocar_worker(self, etapa, antigo):
        """Invalida resultados pendentes da etapa e libera o worker anterior com segurança."""
        self._tokens[etapa] = self._tokens.get(etapa, 0) + 1
        self._descartar_worker(antigo)

    def _conectar(self, etapa, sinal, slot):
        """Conecta o sinal de um worker entregando o resultado só se ele ainda for atual."""
        geracao, token = self._geracao, self._tokens.get(etapa, 0)

        def entregar(*args):
            if geracao != self._geracao or token != self._tokens.get(etapa, 0):
                logging.debug(f"Resultado atrasado descartado: etapa {etapa} (geração {geracao}).")
                return
            slot(*args)

        sinal.connect(entregar)

    def _descartar_worker(self, worker):
        if worker is None:
            return
        try:
            if worker.isRunning():
                worker.requestInterruption()
                self._workers_orfaos.append(worker)
                if not self._timer_orfaos.isActive():
                    self._timer_orfaos.start()
            else:
                worker.deleteLater()
        except RuntimeError:
            pass  # objeto C++ já destruído

    def _liberar_orfaos(self):
        ainda_rodando = []
        for w in self._workers_orfaos:
            try:
                if w.isRunning():
                    ainda_rodando.append(w)
                else:
                    w.deleteLater()
            except RuntimeError:
                pass
        self._workers_orfaos = ainda_rodando
        if not ainda_rodando:
            self._timer_orfaos.stop()

    def encerrar(self, timeout_ms=3000):
        """Chamado ao fechar o app: invalida resultados e aguarda as threads terminarem."""
        self._nova_geracao()
        workers = [self.id_worker, self.wiki_worker, self.iucn_worker, self.geo_worker,
                   self.audio_worker, self.ebird_worker, self.conservation_worker,
                   getattr(getattr(self, "app_updater", None), "worker", None)] + self._workers_orfaos
        for w in workers:
            try:
                if w and w.isRunning():
                    w.requestInterruption()
            except RuntimeError:
                pass
        # Limite total (não por thread) para o fechamento não demorar
        prazo = time.monotonic() + timeout_ms / 1000
        for w in workers:
            try:
                if w and w.isRunning():
                    w.wait(max(0, int((prazo - time.monotonic()) * 1000)))
            except RuntimeError:
                pass

    def verificar_atualizacao_app(self):
        """Verificação manual de nova versão (menu de ajuda): sempre consulta o GitHub."""
        self.app_updater.check_for_updates(manual=True)

    def ignorar_versao_app(self, versao):
        self.app_updater.ignorar_versao(versao)

    def start_pipeline_identificacao(self, image_path, skip_model=False, is_photo=True):
        """
        ETAPA 1: Identificação Visual.
        Dispara o worker de IA para analisar a imagem. 
        Este é o ponto de entrada principal do fluxo após o carregamento de uma foto.
        """
        logging.info(f"Iniciando identificação para: {image_path}")
        self._nova_geracao()
        self._trocar_worker("id", self.id_worker)

        self.id_worker = LocalIdentificationWorker(image_path, parent=self)
        self.id_worker.skip_model = skip_model
        self.id_worker.is_photo = is_photo
        self.id_worker.lat, self.id_worker.lon = self.current_lat, self.current_lon
        self._conectar("id", self.id_worker.finished, self._on_step1_finished)
        self._conectar("id", self.id_worker.error, self._on_step1_error)
        self._conectar("id", self.id_worker.progress_updated, self.step1_progress_updated.emit)
        self.id_worker.start()

    def update_location(self, lat, lon):
        """Atualiza estado geográfico sem disparar pipeline."""
        self.current_lat = lat
        self.current_lon = lon
        self.has_location = (lat is not None and lon is not None)
        
    def reset(self):
        """Interrompe todos os workers e limpa estado interno."""
        logging.info("Reset total solicitado. Interrompendo workers...")
        # Resultados ainda pendentes passam a ser descartados ao chegar
        self._nova_geracao()

        for w in [self.id_worker, self.wiki_worker, self.iucn_worker, self.geo_worker,
                  self.audio_worker, self.ebird_worker, self.conservation_worker]:
            self._descartar_worker(w)
                
        # Limpar referências
        self.id_worker = None
        self.wiki_worker = None
        self.iucn_worker = None
        self.geo_worker = None
        self.audio_worker = None
        self.ebird_worker = None
        self.conservation_worker = None
        
        self.current_lat = None
        self.current_lon = None
        self.has_location = False
        self._last_sci_name = None
        self._rank_atual = "especie"
        
        # Invalidação total de caches para evitar poluição entre diferentes aves (v0.6.9)
        self.species_cache = {}
        self._cache_audio = {}
        self._last_geo_run = {"sci_name": None, "lat": None, "lon": None}
        
    def start_cascade_from_step2(self, sci_name):
        """
        Dispara as etapas 2 a 5 a partir de um nome científico.
        Utilizado quando o usuário clica em uma espécie da lista de resultados 
        ou para re-identificação manual.
        """
        logging.info(f"Iniciando cascata para: {sci_name}")
        self._nova_geracao()
        self._iniciar_etapas_paralelas(sci_name)

    def _iniciar_etapas_paralelas(self, sci_name):
        """
        Etapas independentes rodam ao mesmo tempo (v1.2):
          2 (Biologia/WikiAves) | 3 (IUCN + Geo -> 4 Áudio -> ...) | 5 (Taxonomia)
        Antes eram encadeadas (2 -> 3 -> 4 -> 5): a etapa mais lenta atrasava todas,
        uma falha no WikiAves interrompia o resto e, sem GPS, a taxonomia nunca rodava.
        Todas compartilham o mesmo taxon do iNaturalist via TaxonService.
        """
        from modules.step1_identity.hierarquia import rank_por_nome, rotulo_taxon
        self._last_sci_name = sci_name
        self._rank_atual = rank_por_nome(sci_name)
        if self.session_logger:
            # Busca manual depois de um gênero (ou o contrário): o registro passa a valer para o novo táxon
            self.session_logger.atualizar_ultimo_registro(
                {"rank": self._rank_atual, "rotulo_taxon": rotulo_taxon(sci_name, self._rank_atual)})
        if self._rank_atual != "especie":
            self._iniciar_etapas_taxon_superior(sci_name, self._rank_atual)
            return
        self.start_step2_biology(sci_name)
        self.start_step3_geography(sci_name)
        self.start_step5_taxonomy(sci_name)

    # Fichas, listas de conservação e sons existem só para espécie
    NAO_SE_APLICA = "Não se aplica (identificação acima de espécie)"

    def _iniciar_etapas_taxon_superior(self, nome, rank):
        """
        Identificação no nível de gênero, família ou ordem: sem WikiAves, IUCN, listas MMA/CITES nem
        sons (são de espécie; nunca herdar a categoria de uma espécie para o gênero). Ficam a taxonomia
        (eBird embarcado, sem internet), a geografia da foto e o mapa de distribuição do táxon (GBIF).
        """
        from modules.step1_identity.hierarquia import NOMES_RANK, rotulo_taxon, taxonomia_embarcada
        superiores = taxonomia_embarcada().superiores(nome, rank)
        rotulo = rotulo_taxon(nome, rank)
        nivel = NOMES_RANK[rank]
        logging.info(f"Identificação no nível de {nivel}: {rotulo} (fichas de espécie não se aplicam).")
        taxonomia = {"classe": "Aves", "ordem": superiores.get("ordem") or "Desconhecida",
                     "familia": superiores.get("familia") or "Desconhecida", "nome_ingles": "",
                     "ebird_code": "", "raridade_regional": self.NAO_SE_APLICA, "link_ebird": ""}
        self.step2_wiki_concluida.emit({
            "original_scientific_name": nome, "rank": rank, "rotulo_taxon": rotulo,
            "nome_comum": "", "nome_ingles": "", "etimologia": "", "link_origem": "",
            "caracteristicas": (f"Identificação no nível de {nivel} ({rotulo}). A ficha do WikiAves, as listas "
                                f"de conservação e os sons existem só para espécies: se souber a espécie, "
                                f"escolha uma das candidatas ou digite o nome."),
            "ordem": taxonomia["ordem"], "familia": taxonomia["familia"],
        })
        iucn = {"iucn_status": self.NAO_SE_APLICA}
        conservacao = {"status_icmbio": self.NAO_SE_APLICA, "status_cites": self.NAO_SE_APLICA,
                       "categoria_icmbio": None, "endemismo": self.NAO_SE_APLICA,
                       "ocorrencia_brasil": None, "outras_avaliacoes": [], "is_brazil": True}
        if self.session_logger:
            self.session_logger.atualizar_ultimo_registro({**iucn, **conservacao})
        self.step3_iucn_concluida.emit(iucn)
        self.step3_conservacao_concluida.emit(conservacao)
        self.start_step3_geography(nome)
        self._on_step5_finished(taxonomia)

    def get_audio_data_by_id(self, audio_id):
        """Busca os dados completos de um áudio no cache central pelo ID (v1.0.0)."""
        if not hasattr(self, '_cache_audio') or not self._cache_audio:
            return None
            
        str_id = str(audio_id)
        # Iterar sobre todos os áudios em cache (de todas as espécies buscadas na sessão)
        for sci_name, audios in self._cache_audio.items():
            for audio in audios:
                p_id = audio.get('id') or audio.get('url', '')
                if str(p_id) == str_id:
                    return audio
        return None

    def reprocessar_localizacao(self, lat, lon):
        """Atualiza coordenadas, invalida cache de áudio e reinicia busca geo-acústica."""
        # Trava de Redundância (v0.4.3)
        if self.current_lat == lat and self.current_lon == lon and self.has_location:
            # Só ignora se realmente já processamos este local com sucesso
            logging.debug("Localização já confirmada e idêntica. Ignorando redundância.")
            return

        logging.info(f"Reprocessando localização manual: {lat}, {lon}")
        self.current_lat = lat
        self.current_lon = lon
        self.has_location = (lat is not None and lon is not None)
        
        # Fluxo de Limpeza (v0.4.3)
        self.limpar_painel_audio.emit()

        # Invalida cache de áudio da espécie atual
        sci_name = getattr(self, "_last_sci_name", None)
        if sci_name and hasattr(self, "_cache_audio"):
            if sci_name in self._cache_audio:
                del self._cache_audio[sci_name]
                logging.debug(f"Cache de áudio para {sci_name} invalidado.")

        # Descarta a busca de áudio da localização anterior
        self._trocar_worker("audio", self.audio_worker)
        self.audio_worker = None

        if sci_name:
            self.start_step3_geography(sci_name)

    # --- Callbacks e Engatilhamentos ---
    
    def _on_step1_error(self, err_msg):
        self.step1_identificacao_erro.emit(err_msg)

    def _on_step1_finished(self, dados_identificacao):
        logging.debug("Etapa 1 Concluída.")
        
        # Opcional: Registrar Etapa 1 direto no log (já feito na janela, mas poderia ser aqui centralizado)
        # self.session_logger.registrar_identificacao(dados_identificacao)
        
        # Envia pra View pintar o passarinho
        self.step1_identificacao_concluida.emit(dados_identificacao)
        
        nome_cientifico = dados_identificacao.get("nome_cientifico")
        status_msg = dados_identificacao.get("status_msg", "")
        
        self._last_sci_name = nome_cientifico
        
        # REGISTRO CENTRALIZADO: ETAPA 1
        conf_valor = dados_identificacao.get("confianca", "N/A")
        logging.info(f"Espécie Identificada: {nome_cientifico} ({conf_valor})")
        
        if self.session_logger:
            registro = {
                 "nome_cientifico": nome_cientifico,
                 "status_msg": status_msg,
                 "confianca": conf_valor
            }
            # Gênero, família ou ordem (identificação ao menor táxon): rank e taxonomia local
            for chave in ("rank", "rotulo_taxon", "familia", "ordem", "classe"):
                if dados_identificacao.get(chave):
                    registro[chave] = dados_identificacao[chave]
            self.session_logger.registrar_identificacao(registro)

        # CASCATA LINEAR: Só inicia a Etapa 2 se a espécie for válida (v0.6.1)
        # Bloqueia explicitamente nomes genéricos ou falhas de confiança
        if nome_cientifico == "Identificação Inconclusiva" or status_msg == "Baixa confiança":
            logging.warning("Identificação Inconclusiva detectada. Interrompendo cascata automática.")
            return

        logging.info(f"Táxon validado. Iniciando cascata para: {nome_cientifico}")
        self._iniciar_etapas_paralelas(nome_cientifico)
            
    # --- Etapa 2 ---
    def start_step2_biology(self, sci_name):
        self._trocar_worker("wiki", self.wiki_worker)
        self.wiki_worker = BuscadorWorker(sci_name, parent=self)
        self._conectar("wiki", self.wiki_worker.info_found, self._on_step2_finished)
        self._conectar("wiki", self.wiki_worker.error_occurred, lambda _msg: self.step2_wiki_erro.emit())
        self.wiki_worker.start()
        
    def _on_step2_finished(self, resultados):
        cons = resultados.get("status_conservacao", "N/A")
        logging.info(f"Etapa 2 (Biologia) Concluída. Conservação: {cons}")
        
        if self.session_logger:
            self.session_logger.atualizar_ultimo_registro(resultados)
        self.step2_wiki_concluida.emit(resultados)
        
        if self.session_logger:
            self.session_logger.flush()

    # --- Etapa 3 ---
    def start_step3_geography(self, sci_name):
        """Etapa 3: Geografia (IUCN + GeoAnalyst/Nominatim)."""
        # Trava de Redundância Atômica v0.8.9
        if (self._last_geo_run["sci_name"] == sci_name and 
            self._last_geo_run["lat"] == self.current_lat and 
            self._last_geo_run["lon"] == self.current_lon):
            logging.debug(f"Geografia para {sci_name} já processada nesta posição.")
            return

        self._last_geo_run = {"sci_name": sci_name, "lat": self.current_lat, "lon": self.current_lon}
        self._last_sci_name = sci_name
        
        # 3A. Busca de Status IUCN (Internacional); não se aplica acima de espécie
        if self._rank_atual == "especie":
            self._trocar_worker("iucn", self.iucn_worker)
            self.iucn_worker = IUCNWorker(sci_name, parent=self)
            self._conectar("iucn", self.iucn_worker.finished, self._on_step3_finished)
            self.iucn_worker.start()

        # 3B. GeoAnalyst (Nominatim/Biomas): Resolve endereço e contexto geográfico
        if self.current_lat and self.current_lon:
            self._trocar_worker("geo", self.geo_worker)
            self.geo_worker = GeoWorker(self.current_lat, self.current_lon, parent=self)
            self._conectar("geo", self.geo_worker.finished, self._on_step3_geo_finished)
            self.geo_worker.start()
        else:
            logging.info("Lat/Lon ausentes. Etapa 3-Geo aguardando localização manual.")
            # REGISTRO DE DADOS AUSENTES (v0.4.6/0.4.8)
            if self.session_logger:
                self.session_logger.atualizar_ultimo_registro({
                    "municipio": "Não informado", "estado": "N/A", "bioma": "Não mapeado"
                })
            # REMOVIDO: self.start_step4_vocalization(sci_name)
            # Agora aguarda o reprocessar_localizacao ser chamado pela UI

    def _on_step3_geo_finished(self, details):
        mun = details.get('municipio', 'N/D')
        uf = details.get('estado', 'N/D')
        bio = details.get('bioma', 'N/D')
        logging.info(f"Etapa 3 (Geo) Concluída. Local: {mun}-{uf}, Bioma: {bio}")
        
        # Atualiza coordenadas do Orchestrator com a precisão do Analyst (centroide se necessário)
        self.current_lat = details.get('lat')
        self.current_lon = details.get('lon')
        
        # REGISTRO INTEGRAL: ETAPA 3 (v0.4.6)
        if self.session_logger:
            self.session_logger.atualizar_ultimo_registro(details)
            
        self.step3_geo_concluida.emit(details)
        
        # DISPARO SEQUENCIAL DO ÁUDIO (sons são de espécie)
        if self._rank_atual != "especie":
            self.step4_audio_erro.emit()
        elif self._last_sci_name:
            logging.info(f"Engatilhando Step 4 (Áudio) para {self._last_sci_name}")
            self.start_step4_vocalization(self._last_sci_name)

    def _on_step3_finished(self, results):
        iucn = results.get("iucn_status", "Indisponível")
        logging.info(f"Etapa 3 (IUCN) Concluída. Status: {iucn}")
        if self.session_logger:
            self.session_logger.atualizar_ultimo_registro({"iucn_status": iucn})
        self.step3_iucn_concluida.emit(results)
        
        # CASCATA LINEAR CONTINUA: 3A (IUCN) -> 3C (Conservação Nacional) (v1.6.5)
        # Identificamos o país a partir do último registro seguro
        pais, estado = "Brazil", None
        if self.session_logger and self.session_logger.buffer:
            pais = self.session_logger.buffer[-1].get("pais", "Brazil")
            estado = self.session_logger.buffer[-1].get("estado")

        self.start_step3_conservation(self._last_sci_name, pais=pais, estado=estado)

    # --- Etapa 3C (v1.6.5) ---
    def start_step3_conservation(self, sci_name, pais="Brazil", estado=None):
        self._trocar_worker("conservacao", self.conservation_worker)
        self.conservation_worker = NationalConservationWorker(sci_name, country=pais, estado=estado, parent=self)
        self._conectar("conservacao", self.conservation_worker.finished, self._on_step3_conservation_finished)
        self.conservation_worker.start()
        
    def _on_step3_conservation_finished(self, results):
        logging.info("Etapa 3C (Conservação Nacional) Concluída.")
        if self.session_logger:
            self.session_logger.atualizar_ultimo_registro(results)
        self.step3_conservacao_concluida.emit(results)
        
    # --- Etapa 4 ---
    def start_step4_vocalization(self, sci_name):
        if not hasattr(self, '_cache_audio'):
            self._cache_audio = {}
            
        if sci_name in self._cache_audio:
            logging.info(f"Cache Hit em Áudio para {sci_name}.")
            audios = self._cache_audio[sci_name]
            self.step4_audio_concluido.emit(audios)
            self.audio_processed.emit(audios) # Garantir plotagem no mapa em cache hit (v0.4.32)
            return
            
        self._trocar_worker("audio", self.audio_worker)
        
        # Extrair dados regionais da caderneta de campo (SessionLogger) se disponíveis
        municipio = None
        estado = None
        bioma = None
        pais = None
        if self.session_logger and self.session_logger.buffer:
            ultimo_registro = self.session_logger.buffer[-1]
            municipio = ultimo_registro.get("municipio")
            estado = ultimo_registro.get("estado")
            bioma = ultimo_registro.get("bioma")
            pais = ultimo_registro.get("pais")
            
            # Validação para evitar valores genéricos
            if municipio in ["Não identificado", "Não informado", "N/D"]: municipio = None
            if estado in ["Não identificado", "Não informado", "N/D", "N/A"]: estado = None

        logging.info(f"Iniciando busca de áudio regionalizada para {sci_name}")
        logging.debug(f"Contexto: {municipio}-{estado} | Bioma: {bioma} | País: {pais}")
        self.audio_worker = AudioWorker(
            sci_name, 
            lat=self.current_lat, 
            lon=self.current_lon, 
            municipio=municipio,
            estado=estado,
            bioma=bioma,
            pais=pais,
            parent=self
        )
        
        # Conectar sinal com wrapper (lambda) para interceptar o save state
        self._conectar("audio", self.audio_worker.audio_found, lambda audios: self._on_step4_finished_intercept(sci_name, audios))
        self._conectar("audio", self.audio_worker.search_failed, lambda: self._on_step4_failed_intercept(sci_name))
        self.audio_worker.start()

    def _on_step4_finished_intercept(self, sci_name, audios):
        if sci_name:
            self._cache_audio[sci_name] = audios
            logging.info(f"Etapa 4 (Áudio) Concluída. Encontrados {len(audios)} vocalizações.")
        
        # Registrar Vocalização e Auditoria (v0.9.6)
        if self.session_logger:
            vocal_data = {"vocalizacoes": len(audios)}
            for i, audio in enumerate(audios[:3]):
                key = f"vocal_top{i+1}"
                vocal_data[key] = {
                    "id": audio.get("id_original") or audio.get("id"),
                    "distancia_km": audio.get("distancia_km"),
                    "localidade": audio.get("audit_geo"),
                    "camada": audio.get("camada"),
                    "link_registro": audio.get("link_observacao"),
                    "link_audio": audio.get("link_audio")
                }
            self.session_logger.atualizar_ultimo_registro(vocal_data)
            
        self.step4_audio_concluido.emit(audios)
        self.audio_processed.emit(audios) # Emitir para plotagem externa (v0.4.3)
        if self.session_logger:
            self.session_logger.flush()
        
    def _on_step4_failed_intercept(self, sci_name):
        # Cache negative hit
        if sci_name:
             self._cache_audio[sci_name] = []
        
        logging.warning(f"Etapa 4 (Áudio) Falhou. Nenhuma vocalização encontrada para {sci_name}")
        if self.session_logger:
             self.session_logger.atualizar_ultimo_registro({"vocalizacoes": 0})
             
        self.step4_audio_erro.emit()
        
    # --- Etapa 5 ---
    def start_step5_taxonomy(self, sci_name):
        if sci_name in self.species_cache:
            logging.info(f"Cache Hit em eBird Taxonomia para {sci_name}.")
            self._on_step5_finished(self.species_cache[sci_name])
            return

        self._trocar_worker("taxonomia", self.ebird_worker)
        self.ebird_worker = EBirdWorker(sci_name, lat=self.current_lat, lon=self.current_lon, parent=self)
        # Necessitamos injetar sci_name param em Lambda para caching posterior
        self._conectar("taxonomia", self.ebird_worker.finished, lambda res: self._on_step5_finished(res, sci_name=sci_name))
        self.ebird_worker.start()
        
    def _on_step5_finished(self, results, sci_name=None):
        fam = results.get("familia", "N/D")
        ordem = results.get("ordem", "N/D")
        logging.info(f"Etapa 5 (Taxonomia) Concluída. Família: {fam}, Ordem: {ordem}")
        
        if sci_name and sci_name not in self.species_cache:
            self.species_cache[sci_name] = results
            
        if self.session_logger:
            # Lógica de Proteção de Dados (v0.9.5):
            # Só atualizamos se o eBird trouxer algo válido, evitando sobrescrever dados bons do WikiAves.
            tax_patch = {}
            for chave in ["nome_ingles", "classe", "ordem", "familia", "ebird_code", "raridade_regional", "link_ebird"]:
                valor = results.get(chave)
                if valor and str(valor) not in ["", "Desconhecida", "Desconhecido", "N/A", "N/D"]:
                    tax_patch[chave] = valor
            
            # Nome comum do iNaturalist só entra se o WikiAves (fonte preferida) ainda não preencheu
            ultimo = self.session_logger.buffer[-1] if self.session_logger.buffer else {}
            if results.get("nome_comum") and not ultimo.get("nome_comum"):
                tax_patch["nome_comum"] = results["nome_comum"]

            if tax_patch:
                self.session_logger.atualizar_ultimo_registro(tax_patch)
                
        self.step5_ebird_concluido.emit(results)
        
        # Batch Flush Finalizado (v0.4.4)
        if self.session_logger:
            self.session_logger.flush()
        
        logging.debug("Preparado para o EXIF Manager.")
