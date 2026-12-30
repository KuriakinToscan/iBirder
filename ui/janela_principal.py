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

# ADVERTÊNCIA: Proibido adicionar barras de menu ou ferramentas tradicionais conforme RULES v1.1.
import sys
import os
import logging
import shiboken6
import urllib.parse
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFileDialog,
                             QScrollArea, QFrame, QMessageBox, QLineEdit, QStatusBar, QCheckBox, QStackedWidget,
                             QTabWidget, QDialog)
from PySide6.QtCore import Qt, QTimer, QSettings, QUrl
from PySide6.QtGui import (QDesktopServices, QKeySequence, QShortcut
)
from PIL import Image, ExifTags
from datetime import datetime

# Importações do Core
from modules.step3_geography.geo_utils import extract_lat_lon
from ui.dialogo_aviso import DialogoAviso
from ui.widgets.cabecalho import Cabecalho
from modules.step1_identity.worker_referencia import ReferenceImageWorker
from core.rotulo_certeza import html_certeza
from core.style_manager import StyleManager
from ui.dialogs.exif_config_dialog import ExifConfigDialog
from modules.step6_persistence.exif_manager import EXIFManager
from ui.widgets.map_widget import MapWidget
from ui.custom_widgets import ImageCardWidget, VocalAuditCard
from ui.dialogs.location_dialog import LocationDialog
from ui.dialogs.vocal_detail_dialog import VocalDetailDialog
from ui.dialogs.manual_dialog import ManualUsuarioDialog
from core.session_logger import SessionLogger
from core.config import carregar_config, salvar_config
from ui.estado_identificacao import EstadoIdentificacao
from ui.layouts import PAINEIS_EXTRAS, Paineis, obter_layout
from ui.layouts.base import encadear_tab
from ui.telas import TelaInicial
from ui.widgets.busca_especies import BuscaEspecies
from ui.widgets.layout_fluxo import LayoutFluxo
from ui.widgets.cartao_candidata import PainelCartoes
from ui.widgets.componentes_layout import Gaveta, SecaoRecolhivel, TextoAutoAltura, definir_animacoes
from ui.widgets.painel_fila import PainelFila

# GeoWorker migrado para o Orchestrator v0.4.2

def alvo_foco_inicial(layout):
    """
    Onde o foco começa (revisão de 09/12/2026): nunca no Recomeçar do cabeçalho. Nos layouts com
    fila, na fila (o campo da espécie tomaria as setas ← →); nos Cartões, no próprio layout.
    """
    if "fila" in layout.paineis_extras:
        return "fila"
    if "cartoes" in layout.paineis_extras:
        return "raiz"
    return "campo"


class JanelaPrincipal(QMainWindow):
    """
    Controlador Principal da Interface Gráfica (View).
    
    Arquitetura:
    - Segue o padrão Feature-Based: a UI não processa dados, apenas emite sinais
      para o Orchestrator e reage aos resultados retornados.
    - Soberania de Estilo: Utiliza o StyleManager para garantir que componentes
      Chromium (Mapas/Players) não quebrem o tema visual do Windows.
    - Persistência de Sessão: Integrada ao SessionLogger para auditoria em tempo real.
    """
    PLACEHOLDER_TEXT = "Aguardando identificação...."
    # Espécie já definida (IA ou busca manual), esperando a resposta do WikiAves
    CONSULTANDO_WIKIAVES = "Consultando o WikiAves..."

    def __init__(self, nome_icone_janela="marca/ibirder_icone_app.svg", modo_inicial="online", ai_status="READY", imagem_inicial=None):
        super().__init__()
        
        # Trava de Estilo (v0.6.9): Impede recursão infinita no changeEvent
        # Deve ser inicializada ANTES de setWindowTitle/resize para evitar AttributeError
        self._bloqueio_palette = False
        
        self.nome_icone_janela = nome_icone_janela
        self.ai_status = ai_status
        
        # Logging de Sessão Temporária (v0.3.15)
        self.session_logger = SessionLogger()
        
        # O Cérebro do Aplicativo (Orchestrator via Feature-Based Architecture)
        # O Orchestrator gerencia a execução assíncrona para não travar a interface.
        from core.orchestrator import Orchestrator
        self.orchestrator = Orchestrator(self.session_logger, parent=self)

        # Resumo da etapa atual (sem foto, identificando, conferir, gravada...) para os layouts
        self.estado = EstadoIdentificacao(self)
        
        # Conexões de Sinais (Pipeline em Cascata)
        self.orchestrator.step1_identificacao_concluida.connect(self._ao_concluir_identificacao)
        self.orchestrator.step1_identificacao_erro.connect(self._ao_erro_identificacao)
        self.orchestrator.step1_progress_updated.connect(self._ao_progresso_identificacao)
        self.orchestrator.step2_wiki_concluida.connect(self._ao_receber_info_especie)
        self.orchestrator.step2_wiki_erro.connect(self._ao_erro_wiki)
        self.orchestrator.step3_iucn_concluida.connect(self._ao_concluir_iucn)
        self.orchestrator.step3_geo_concluida.connect(self._ao_concluir_geo_analise)
        self.orchestrator.step3_conservacao_concluida.connect(self._ao_concluir_conservacao_nacional)
        self.orchestrator.step4_audio_concluido.connect(self._ao_encontrar_audio)
        self.orchestrator.step4_audio_erro.connect(self._ao_erro_audio)
        self.orchestrator.audio_processed.connect(self._plotar_pins_audio)
        self.orchestrator.limpar_painel_audio.connect(self._limpar_painel_audio)
        self.orchestrator.step5_ebird_concluido.connect(self._ao_concluir_ebird)
        self.orchestrator.app_update_available.connect(self._ao_app_update_disponivel)
        self.orchestrator.app_update_verificada.connect(self._ao_verificar_versao)
        self.estado.conectar(self.orchestrator)
        
        self.setWindowTitle("iBirder")
        
        # Ícone da marca na barra de título
        StyleManager.set_app_icon(self)
        
        # Inicialização da UI (v1.1): Deve ocorrer ANTES do resize/show
        self._configurar_ui()
        
        self.resize(1100, 700)
        
        self.caminho_imagem_atual = None
        self.dados_identificacao_atual = {}
        self.lat_atual = None
        self.lon_atual = None
        
        # Flag de Persistência Atômica (v0.6.8)
        # Mantém o nome científico mesmo durante resets de interface
        self.especie_em_processamento = None 
        
        # Dados de Conservação (v1.6.5)
        self.last_iucn_data = {}
        self.last_conservation_data = {}
        
        # Flags de Estado
        self.caminho_imagem_atual = None
        self._aplicar_estilo()
        
        # Reforço de Title Bar Dark (v0.7.2)
        StyleManager.setup_window_theme(self)
        
        # Suporte a Menu de Contexto (v1.0): Carrega imagem inicial se houver
        if imagem_inicial and os.path.exists(imagem_inicial):
            # Usamos timer para garantir que a UI está pronta antes do processamento pesado
            QTimer.singleShot(500, lambda: self._carregar_imagem(imagem_inicial))

    def _abrir_configuracoes(self, aba_inicial=0):
        from ui.dialogs.api_settings_dialog import APISettingsDialog
        dlg = APISettingsDialog(self, aba_inicial=aba_inicial)
        dlg.exec()

    def _obter_caminho_asset(self, nome_arquivo):
        if getattr(sys, 'frozen', False):
            # No executável, os assets estão na subpasta 'assets' dentro de _MEIPASS
            base_path = Path(sys._MEIPASS) / 'assets'
        else:
            base_path = Path(__file__).parent.parent / 'assets'
        return str(base_path / nome_arquivo)

    def _ao_mudar_tema(self, _id_tema):
        """Troca de tema sem reiniciar: barra de título (o logo o Cabecalho troca sozinho)."""
        StyleManager.setup_window_theme(self)

    def _format_nome_ave(self, prefixo, valor, is_placeholder=False):
        """Formata o prefixo e o valor com o estilo exato do Nome científico ou Placeholder."""
        cor_valor = "var(--texto_suave)" if is_placeholder else "var(--texto)"
        span_prefixo = f"<span style=\"font-family: 'var(--fonte)'; font-weight: bold; color: var(--texto_secundario); font-size: 12px;\">{prefixo}</span>"
        span_valor = f"<span style=\"font-family: 'var(--fonte_titulo)'; font-weight: 500; color: {cor_valor}; font-size: 13px;\">{valor}</span>"
        return f"{span_prefixo}&nbsp;&nbsp;{span_valor}"

    def _set_placeholder_style(self, label, active=True):
        """Adiciona ou remove a classe de placeholder de uma label."""
        if not label: return
        
        classe_atual = label.property("class") or ""
        if active:
            if "lbl-placeholder" not in classe_atual:
                label.setProperty("class", f"{classe_atual} lbl-placeholder".strip())
        else:
            if "lbl-placeholder" in classe_atual:
                label.setProperty("class", classe_atual.replace("lbl-placeholder", "").strip())
        
        label.style().unpolish(label)
        label.style().polish(label)


    def _iniciar_busca_imagem(self, nome_cientifico):
        # Reset visual
        self.card_ref.set_placeholder(self.PLACEHOLDER_TEXT)
        self.card_ref.set_pixmap(None)
        self.card_ref.set_overlay_text(None)
        self.btn_fonte.setEnabled(False) 
        
        # Reset mapa e botão de location se for nova busca por texto (manual)
        # Se for por imagem, o _carregar_imagem lida com isso.
        # Mas aqui é _iniciar_busca_imagem(nome_cientifico), chamado após identificação ou busca manual de texto.
        # Não devemos resetar a localização aqui se ela veio da imagem carregada.
        
        self.txt_descricao.clear() # Reset descrição anterior
        self.txt_descricao.setPlaceholderText(self.CONSULTANDO_WIKIAVES)
        
        # A espécie já está definida: nome comum, etimologia e descrição dependem só do
        # WikiAves (chamado antes da resposta dele, que chega depois pelo Orchestrator)
        StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave(
            "Nome comum:", self.CONSULTANDO_WIKIAVES, is_placeholder=True))
        self.txt_etimologia.clear()
        self.txt_etimologia.setPlaceholderText(self.CONSULTANDO_WIKIAVES)
        self.lbl_titulo_etimologia.setVisible(True)
        self.txt_etimologia.setVisible(True)

        # Limpeza segura do worker anterior
        old_worker_ref = getattr(self, "worker_referencia", None)
        if old_worker_ref is not None:
            try:
                old_worker_ref.image_found.disconnect()
                old_worker_ref.search_failed.disconnect()
            except (RuntimeError, TypeError): pass  # já desconectado ou destruído
            
            # Sem wait(): ele bloqueava a interface até o download anterior terminar.
            # A busca antiga já está desconectada; fica guardada até a thread acabar.
            self._refs_orfaos = [w for w in getattr(self, "_refs_orfaos", []) if w.isRunning()]
            if old_worker_ref.isRunning():
                old_worker_ref.requestInterruption()
                self._refs_orfaos.append(old_worker_ref)
            else:
                old_worker_ref.deleteLater()

        self.worker_referencia = ReferenceImageWorker(nome_cientifico, parent=self)
        self.worker_referencia.image_found.connect(self._ao_encontrar_imagem_referencia)
        self.worker_referencia.search_failed.connect(lambda: self.card_ref.set_placeholder("Sem referência"))
        self.worker_referencia.start()

        
        # A busca de biologia via iNaturalist/WikiAves foi transferida para o Orchestrator
        
    def _ao_app_update_disponivel(self, info):
        """Nova versão do app: indicador na barra de status e diálogo com as novidades."""
        from core.config import APP_VERSION
        self._info_nova_versao = info
        texto = f"Nova versão disponível: {info['tag']}"
        btn = getattr(self, "_btn_app_update_ota", None)
        if btn is None:
            btn = QPushButton()
            btn.setObjectName("btn_status_novidade")  # estilo no QSS do tema
            btn.setCursor(Qt.PointingHandCursor)
            btn.setToolTip("Ver as novidades e baixar o instalador")
            btn.clicked.connect(lambda: self._mostrar_dialogo_nova_versao(self._info_nova_versao))
            self.statusBar().addPermanentWidget(btn)
            self._btn_app_update_ota = btn
        btn.setText(texto)
        btn.setVisible(True)
        logging.info(f"{texto} (atual: {APP_VERSION})")
        # Pequeno atraso: não abrir por cima da janela que ainda está sendo montada
        QTimer.singleShot(1500, lambda: self._mostrar_dialogo_nova_versao(info))

    def _mostrar_dialogo_nova_versao(self, info):
        if getattr(self, "_dialogo_versao_aberto", False) or not info:
            return
        from core.config import APP_VERSION
        from ui.dialogs.nova_versao_dialog import DialogoNovaVersao
        self._dialogo_versao_aberto = True
        try:
            dlg = DialogoNovaVersao(info, APP_VERSION, self)
            dlg.exec()
        finally:
            self._dialogo_versao_aberto = False
        if dlg.escolha == "ignorar":
            self.orchestrator.ignorar_versao_app(info["versao"])
            if getattr(self, "_btn_app_update_ota", None):
                self._btn_app_update_ota.setVisible(False)

    def _ao_verificar_versao(self, info, erro, manual):
        """Resultado da verificação; só a manual (menu de ajuda) mostra 'sem novidades' ou erro."""
        if not manual:
            return
        from core.config import APP_VERSION
        from core.verificacao_versao import e_mais_nova
        if erro:
            DialogoAviso("Verificar atualizações",
                         f"Não foi possível verificar se há nova versão: {erro}.\n\n"
                         "Confira a conexão com a internet e tente de novo.", self, tipo="erro").exec()
        elif not info or not e_mais_nova(info.get("versao"), APP_VERSION):
            DialogoAviso("Verificar atualizações",
                         f"Você já está usando a versão mais recente do iBirder ({APP_VERSION}).",
                         self, tipo="info").exec()
        # Se houver versão nova, o diálogo já foi aberto por _ao_app_update_disponivel

    def _ao_encontrar_imagem_referencia(self, path, creditos, url_fonte=""):
        # set_image_path carrega o pixmap e prepara para drag
        self.card_ref.set_image_path(path) 
        
        if creditos:
            self.card_ref.set_overlay_text(f"Foto: {creditos}")
        else:
            self.card_ref.set_overlay_text(None)
        
        if url_fonte:
            self.btn_fonte.setProperty("url_alvo", url_fonte)
            self.btn_fonte.setEnabled(True)
            self.btn_fonte.setText("Ver origem da foto")
        else:
            self.btn_fonte.setEnabled(False)


    def _ao_receber_info_especie(self, dados):
        logging.info(f"Dados biológicos recebidos via Orchestrator (WikiAves). Especial: {dados.get('nome_comum')}")
        
        # Mapeamento do BuscadorBlindado (Agora com chaves nativas corretas - v0.3.17)
        etimologia_texto = dados.get("etimologia", "")
        caracteristicas = dados.get("caracteristicas", "")
        
        # LOGGING DE SESSÃO: ETAPA 2 (v1.6.3 / v0.8.8)
        dados_etapa_2 = {
            "nome_cientifico": dados.get("original_scientific_name", self.dados_identificacao_atual.get("nome_cientifico", "")),
            "link_origem": dados.get("link_origem", ""),
            "link_ebird": dados.get("link_ebird", ""), 
            "descricao": caracteristicas,
            "nome_comum": dados.get("nome_comum", ""),
            "nome_ingles": dados.get("nome_ingles", ""),
            "etimologia": etimologia_texto,
            "ordem": dados.get("ordem", "Desconhecida"),
            "familia": dados.get("familia", "Desconhecida"),
            "latitude": self.lat_atual,
            "longitude": self.lon_atual
        }
        
        if hasattr(self, 'session_logger'):
            self.session_logger.atualizar_ultimo_registro(dados_etapa_2)

        # Persistência de Estado (v0.6.7)
        # Garante que dados retornados populem o dicionário de identificação atual
        # para que o gravador de EXIF encontre todas as informações no final do ciclo.
        sci_persist = dados.get("original_scientific_name", self.dados_identificacao_atual.get("nome_cientifico", ""))
        
        if not self.dados_identificacao_atual:
            self.dados_identificacao_atual = {}
            
        self.dados_identificacao_atual.update(dados_etapa_2)
        self.dados_identificacao_atual["nome_cientifico"] = sci_persist
        
        # UI Update: Nome Comum (v0.8.2). Acima de espécie, o táxon no lugar do nome popular
        nc = dados.get("nome_comum", "")
        if dados.get("rank", "especie") != "especie":
            from modules.step1_identity.hierarquia import NOMES_RANK
            StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave(
                "Nome comum:", f"{dados.get('rotulo_taxon', '')} (nível de {NOMES_RANK[dados['rank']]})"))
            StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", "-"))
        elif nc and nc.lower() not in ["nome comum não encontrado", "não encontrado"]:
            StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", nc))
        else:
            StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", "Não encontrado"))

        # UI Update: Nome em Inglês (v0.8.5 - Agora via WikiAves)
        ni = dados.get("nome_ingles", "")
        if ni and ni.lower() not in ["desconhecido", "unknown"]:
            StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", ni))
        elif nc and self.PLACEHOLDER_TEXT in self.lbl_nome_ingles.text():
            # Não sobrescreve o nome em inglês já preenchido pela taxonomia eBird
            StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", "Desconhecido"))

        # Atualiza Campo Etimologia
        # Atualiza Campo Etimologia
        if etimologia_texto and etimologia_texto != "Não encontrado":
            # Aplicação do padrão estético visual (line-height 150%) para o texto via HTML
            html_etimologia = f'<div style="line-height: 150%;">{etimologia_texto}</div>'
            self.txt_etimologia.setHtml(html_etimologia)
        else:
            self.txt_etimologia.setPlaceholderText("Etimologia não disponível.")
            self.txt_etimologia.clear()

        # Atualiza Campo Descrição (Rodapé)
        if caracteristicas and caracteristicas != "Não encontrado":
            self.txt_descricao.setPlainText(caracteristicas)
            self.txt_descricao.setVisible(True)
            self.lbl_titulo_etimologia.setVisible(True)
            self.txt_etimologia.setVisible(True)
        elif not self.txt_descricao.toPlainText().strip():
            # Sem descrição no WikiAves: não deixar "Consultando o WikiAves..." para sempre
            self.txt_descricao.setPlaceholderText("Descrição não disponível no WikiAves.")
            
        # 🔹 Atualização de Taxonomia (WikiAves v1.6.2)
        # Se o WikiAves retornar taxonomia, já populamos o card para evitar sensação de "vazio"
        ordem = dados.get("ordem")
        familia = dados.get("familia")
        if (ordem and ordem != "Desconhecida") or (familia and familia != "Desconhecida"):
            logging.debug(f"Taxonomia recebida do WikiAves: {ordem} / {familia}")
            self._atualizar_card_taxonomia(ordem=ordem, familia=familia)
            
        # Ativa o botão de gravação (v0.8.9)
        # Se chegamos aqui, temos dados biológicos mínimos para persistir.
        if hasattr(self, 'btn_gravar_exif'):
            self.btn_gravar_exif.setEnabled(True)
            self.btn_publicar_inat.setEnabled(True)
            self.btn_publicar_stamps.setEnabled(True)
            self.btn_gravar_exif.setVisible(True)
            
        self.frame_etimologia.setVisible(False)

        # --- ATUALIZAR MAPA COM GBIF (v0.3.8) ---
        # Se temos nome científico e o mapa está ativo, atualizamos a camada
        # IMPORTANTE: Usar o nome original, pois 'nome_cientifico' do WikiAves contém a etimologia.
        raw_sciname = dados.get("original_scientific_name") or dados.get("nome_cientifico", "")
        
        # Validação Robusta para evitar chamadas inúteis ao GBIF
        termos_invalidos = ["Não encontrado", "Inconclusiva", "Baixa confiança", "Erro", "Analisando..."]
        sciname_valido = raw_sciname and not any(termo in raw_sciname for termo in termos_invalidos)
        
        sciname = raw_sciname if sciname_valido else None
        
        if self.map_principal:
            # Atualização do Mapa com Camada GBIF (Desacoplado do GPS)
            # Usa coordenadas da classe (já extraídas no carregamento ou manual)
            lat = self.lat_atual
            lon = self.lon_atual
            add_marker = True
            zoom_level = 6

            # Fallback: Se não tem coords, usa Centro do Brasil apenas para mostrar a distribution
            if lat is None or lon is None:
                lat = -15.7801
                lon = -47.9292
                add_marker = False
                zoom_level = 4
                logging.debug("Sem GPS: Usando fallback (Centro BR) para exibir mapa de distribuição.")

            logging.debug(f"Atualizando Widget de Mapa... (GBIF: {sciname}) [Lat: {lat}, Lon: {lon}]")
            try:
                self.map_principal.update_map(lat, lon, zoom=zoom_level, add_marker=add_marker, scientific_name=sciname)
                logging.debug("Mapa renderizado com sucesso.")
                # GeoAnalyst: Removido disparo manual v0.8.9. 
                # A cascata 2 -> 3 agora é gerida exclusivamente pelo Orchestrator para evitar crash de threads.
                if add_marker:
                    # Apenas atualizamos a label visual na UI, se necessário
                    pass
                
                logging.debug("Mapa renderizado com sucesso.")
            except Exception as e:
                logging.error(f"ERRO CRÍTICO ao atualizar mapa: {e}")
           
            # REFORÇO V0.7.7: Reafirmar soberania após carga de componentes Chromium
            StyleManager.setup_window_theme(self)
            
            logging.info("--- PROCESSO DE IDENTIFICAÇÃO FINALIZADO ---")

        
    def _ao_erro_wiki(self):
        """WikiAves indisponível: libera os campos e a gravação com os dados das outras fontes."""
        logging.warning("WikiAves indisponível. Exibindo dados das demais fontes.")
        aviso = "Não disponível (WikiAves inacessível no momento)"
        if (self.PLACEHOLDER_TEXT in self.lbl_nome_comum.text()
                or self.CONSULTANDO_WIKIAVES in self.lbl_nome_comum.text()):
            ultimo = self.session_logger.buffer[-1] if self.session_logger.buffer else {}
            # Usa o nome popular do iNaturalist, se a taxonomia já o trouxe
            StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", ultimo.get("nome_comum") or "Não encontrado"))
        self.txt_etimologia.setPlaceholderText(aviso)
        self.txt_descricao.setPlaceholderText(aviso)
        self.status_bar.showMessage("WikiAves indisponível. Demais dados carregados normalmente.", 8000)
        # Taxonomia, geografia e conservação continuam graváveis na foto
        if hasattr(self, 'btn_gravar_exif') and self.session_logger.buffer:
            self.btn_gravar_exif.setEnabled(True)
            self.btn_publicar_inat.setEnabled(True)
            self.btn_publicar_stamps.setEnabled(True)
            self.btn_gravar_exif.setVisible(True)

    def _ao_erro_api(self, erro_msg):
        logging.error(f"Erro na API (Info Espécie): {erro_msg}")
        self.lbl_etimologia_texto.setText(f"Erro ao buscar informações: {erro_msg}")
        self.frame_etimologia.setVisible(True)

    def _ao_erro_identificacao(self, erro_msg):
        self.lbl_etimologia_texto.setText(f"Erro: {erro_msg}")
        self.frame_etimologia.setVisible(True)

    def _ajustar_altura_descricao(self):
        """A caixa da descrição já segue o texto e a própria largura (TextoAutoAltura)."""
        self.txt_descricao.ajustar_altura()

    def _ajustar_altura_etimologia(self):
        """A caixa da etimologia já segue o texto e a própria largura (TextoAutoAltura)."""
        self.txt_etimologia.ajustar_altura()

    def _configurar_ui(self):
        # 0. Fontes embarcadas: registradas pelo StyleManager ao aplicar o primeiro tema

        # --- CARREGAMENTO DO ÍCONE DA JANELA (Dinâmico v0.6.5) ---
        StyleManager.set_app_icon(self)

        # Os painéis são criados aqui; quem os arruma na tela é o layout escolhido
        # (ui/layouts/), montado no fim deste método por _aplicar_layout().

        # --- CABEÇALHO (marca, slogan e botões; ui/widgets/cabecalho.py) ---
        cabecalho = Cabecalho()
        self._cabecalho = cabecalho
        self.lbl_logo = cabecalho.lbl_logo
        self.lbl_slogan = cabecalho.lbl_slogan
        self.btn_inicio = cabecalho.btn_inicio
        self.btn_tema = cabecalho.btn_tema
        self.btn_indice = cabecalho.btn_indice
        self.btn_reload = cabecalho.btn_reload
        self.btn_ajuda = cabecalho.btn_ajuda
        self.btn_config = cabecalho.btn_config
        self._dialogo_indice = None
        self.btn_inicio.clicked.connect(self._ir_para_inicio)
        self.btn_tema.clicked.connect(self._alternar_tema_rapido)
        self.btn_indice.clicked.connect(self._abrir_indice_fotos)
        self.btn_reload.clicked.connect(self._ao_clicar_recomecar)
        self.btn_ajuda.clicked.connect(self._abrir_menu_ajuda)
        self.btn_config.clicked.connect(self._abrir_configuracoes)
        StyleManager.sinal_tema_alterado().connect(self._ao_mudar_tema)

        # --- CRIAÇÃO DOS WIDGETS ---
        
        # 1. Cards de Imagem
        self.card_user = ImageCardWidget()
        self.card_user.set_placeholder("Arraste e solte uma foto aqui\n\nou clique para selecionar")
        self.card_user.set_on_drop(self._ao_soltar_foto)
        self.card_user.set_on_click(self._abrir_seletor_arquivo)
        
        self.card_ref = ImageCardWidget()
        self.card_ref.set_placeholder(self.PLACEHOLDER_TEXT)

        # 2. Painéis de Informação (Construção Interna)
        
        # [A] CARD IDENTIFICAÇÃO
        grupo_resultados = QFrame()
        grupo_resultados.setProperty("class", "painel")
        StyleManager.apply_shadow(grupo_resultados)
        layout_res = QVBoxLayout(grupo_resultados)
        layout_res.setContentsMargins(12, 18, 12, 12)
        
        self.lbl_nome_comum = QLabel()
        StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", self.PLACEHOLDER_TEXT, is_placeholder=True))
        self.lbl_nome_comum.setObjectName("lbl_nome_comum")
        self.lbl_nome_comum.setWordWrap(True)
        self.lbl_nome_comum.setTextFormat(Qt.RichText)
        
        self.lbl_certeza = QLabel("")
        self.lbl_certeza.setObjectName("lbl_certeza")
        self.lbl_certeza.setWordWrap(True)
        self.lbl_certeza.setTextFormat(Qt.RichText)
        self.lbl_certeza.setVisible(False)
        
        self.lbl_candidatos = QLabel("")
        self.lbl_candidatos.setObjectName("lbl_candidatos")
        self.lbl_candidatos.setWordWrap(True)
        self.lbl_candidatos.setTextFormat(Qt.RichText)
        self.lbl_candidatos.setVisible(False)
        self.lbl_candidatos.setProperty("class", "container-borda-cinza-fill")
        # Cada sugestão é um link: clicar faz a busca manual daquela espécie
        self.lbl_candidatos.linkActivated.connect(self._buscar_candidato)

        # Sugestões como botões (v1.4): um clique faz a busca manual daquela espécie
        self.barra_candidatas = QWidget()
        # Quebra linha em colunas estreitas
        self.layout_candidatas = LayoutFluxo(self.barra_candidatas, espaco=StyleManager.SPACING_SM)
        self.barra_candidatas.setVisible(False)

        self.lbl_nome_ingles = QLabel()
        StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", self.PLACEHOLDER_TEXT, is_placeholder=True))
        self.lbl_nome_ingles.setWordWrap(True)
        self.lbl_nome_ingles.setTextFormat(Qt.RichText)
        
        lbl_titulo_nc = QLabel("Nome científico")
        lbl_titulo_nc.setProperty("class", "lbl-titulo-sessao")
        layout_res.addWidget(lbl_titulo_nc)

        container_busca = QHBoxLayout()
        container_busca.setSpacing(StyleManager.SPACING_SM)
        self.input_especie = QLineEdit()
        self.input_especie.setPlaceholderText("nome científico ou popular")
        self.input_especie.setProperty("class", "sci-name-input")
        # Enter busca pela BuscaEspecies (ela distingue Enter no texto de Enter numa sugestão)
        self.input_especie.setToolTip("Digite parte do nome científico, do nome popular ou do nome em inglês (Ctrl+K)")
        # Sugestões do catálogo embarcado enquanto digita; escolher uma já faz a busca
        self.busca_especies = BuscaEspecies(self.input_especie, self._realizar_busca_manual,
                                            avisar=lambda msg: self.status_bar.showMessage(msg, 8000))
        
        self.btn_search = QPushButton()
        self.btn_search.setCursor(Qt.PointingHandCursor)
        self.btn_search.setFixedSize(32, 32)
        self.btn_search.setStyleSheet("background-color: transparent; border: none;") 
        caminho_lupa = self._obter_caminho_asset("search_loupe.svg")
        if os.path.exists(caminho_lupa): StyleManager.definir_icone(self.btn_search, caminho_lupa)
        else: self.btn_search.setText("🔍")
        # A lupa resolve nome popular/inglês como o Enter (nome ambíguo abre a lista)
        self.btn_search.clicked.connect(self.busca_especies.buscar_texto)
        
        container_busca.addWidget(self.input_especie)
        container_busca.addWidget(self.btn_search)
        layout_res.addLayout(container_busca)
        layout_res.addWidget(self.lbl_certeza)
        layout_res.addWidget(self.lbl_candidatos)
        layout_res.addWidget(self.barra_candidatas)
        layout_res.addWidget(self.lbl_nome_comum)
        layout_res.addWidget(self.lbl_nome_ingles)

        # [B] CARD ETIMOLOGIA
        grupo_etimologia = QFrame()
        grupo_etimologia.setProperty("class", "painel")
        StyleManager.apply_shadow(grupo_etimologia)
        layout_eti = QVBoxLayout(grupo_etimologia)
        layout_eti.setContentsMargins(12, 18, 12, 12)
        
        self.lbl_titulo_etimologia = QLabel('Etimologia <i>(WikiAves)</i>')
        self.lbl_titulo_etimologia.setProperty("class", "lbl-titulo-sessao")
        layout_eti.addWidget(self.lbl_titulo_etimologia)

        # Altura segue o texto na largura atual, também quando o painel muda de largura
        self.txt_etimologia = TextoAutoAltura()
        self.txt_etimologia.setPlaceholderText(self.PLACEHOLDER_TEXT)
        self.txt_etimologia.setProperty("class", "container-borda-cinza")
        layout_eti.addWidget(self.txt_etimologia)
        
        self.frame_etimologia = QFrame()
        self.frame_etimologia.setObjectName("frame_etimologia")
        layout_etim_sub = QVBoxLayout(self.frame_etimologia)
        self.lbl_etimologia_texto = QLabel("Carregando...")
        self.lbl_etimologia_texto.setWordWrap(True)
        layout_etim_sub.addWidget(self.lbl_etimologia_texto)
        self.frame_etimologia.setVisible(False)
        layout_eti.addWidget(self.frame_etimologia)

        # [C] CARD TAXONOMIA
        grupo_taxonomia = QFrame()
        grupo_taxonomia.setProperty("class", "painel")
        StyleManager.apply_shadow(grupo_taxonomia)
        layout_tax = QVBoxLayout(grupo_taxonomia)
        layout_tax.setContentsMargins(12, 18, 12, 12)
        
        lbl_titulo_tax = QLabel("Taxonomia")
        lbl_titulo_tax.setProperty("class", "lbl-titulo-sessao")
        layout_tax.addWidget(lbl_titulo_tax)

        self.lbl_taxonomia_texto = QLabel(self.PLACEHOLDER_TEXT)
        self.lbl_taxonomia_texto.setWordWrap(True)
        self.lbl_taxonomia_texto.setTextFormat(Qt.RichText)
        self.lbl_taxonomia_texto.setProperty("class", "container-borda-cinza-fill lbl-placeholder")
        layout_tax.addWidget(self.lbl_taxonomia_texto)

        # [D] CARD CONSERVAÇÃO
        grupo_conservacao = QFrame()
        grupo_conservacao.setProperty("class", "painel")
        StyleManager.apply_shadow(grupo_conservacao)
        layout_cons = QVBoxLayout(grupo_conservacao)
        layout_cons.setContentsMargins(12, 18, 12, 12)
        
        lbl_titulo_cons = QLabel("Status de conservação")
        lbl_titulo_cons.setProperty("class", "lbl-titulo-sessao")
        layout_cons.addWidget(lbl_titulo_cons)
        
        self.lbl_conservacao_texto = QLabel(self.PLACEHOLDER_TEXT)
        self.lbl_conservacao_texto.setWordWrap(True)
        self.lbl_conservacao_texto.setTextFormat(Qt.RichText)
        self.lbl_conservacao_texto.setProperty("class", "container-borda-cinza-fill lbl-placeholder")
        layout_cons.addWidget(self.lbl_conservacao_texto)

        # [E] DESCRIÇÃO (WIKIAVES)
        self.painel_desc_container = QWidget()
        layout_desc_v = QVBoxLayout(self.painel_desc_container)
        layout_desc_v.setContentsMargins(0, 0, 0, 0)
        
        lbl_titulo_desc = QLabel('Descrição da Espécie <i>(WikiAves)</i>')
        lbl_titulo_desc.setProperty("class", "lbl-titulo-sessao")
        layout_desc_v.addWidget(lbl_titulo_desc)

        # Altura segue o texto na largura atual (TextoAutoAltura), como na etimologia: não estica
        self.txt_descricao = TextoAutoAltura()
        self.txt_descricao.setPlaceholderText(self.PLACEHOLDER_TEXT)
        self.txt_descricao.setProperty("class", "container-borda-cinza")
        layout_desc_v.addWidget(self.txt_descricao)

        # 3. Painéis de Ação (Botoes)
        
        # [FILA 1] 5 Botões
        self.btn_google_lens = QPushButton("Pesquisar com Google Lens")
        self.btn_google_lens.setCursor(Qt.PointingHandCursor)
        self.btn_google_lens.setEnabled(False)
        self.btn_google_lens.clicked.connect(self._abrir_google_lens)
        
        self.btn_fonte = QPushButton("Ver origem da foto")
        self.btn_fonte.setCursor(Qt.PointingHandCursor)
        self.btn_fonte.setEnabled(False)
        self.btn_fonte.clicked.connect(lambda: QDesktopServices.openUrl(self.btn_fonte.property("url_alvo")))
        
        barra_buscas = QWidget()
        layout_buscas = QHBoxLayout(barra_buscas)
        layout_buscas.setContentsMargins(0, 0, 0, 0)
        layout_buscas.setSpacing(10)
        self.btn_wiki = QPushButton("WikiAves"); self.btn_wiki.clicked.connect(self._buscar_wikiaves)
        self.btn_ebird = QPushButton("eBird"); self.btn_ebird.clicked.connect(self._buscar_ebird)
        self.btn_google = QPushButton("Google"); self.btn_google.clicked.connect(self._buscar_google)
        layout_buscas.addWidget(self.btn_wiki)
        layout_buscas.addWidget(self.btn_ebird)
        layout_buscas.addWidget(self.btn_google)

        # Sites externos com aparência de link e ícone de "abre fora" (revisão de estilos, item 10):
        # não competem com as ações do app (Gravar, Nova identificação)
        icone_externo = self._obter_caminho_asset("icon_externo.svg")
        for botao in (self.btn_wiki, self.btn_ebird, self.btn_google, self.btn_google_lens, self.btn_fonte):
            botao.setProperty("class", "btn-link")
            botao.setCursor(Qt.PointingHandCursor)
            StyleManager.definir_icone(botao, icone_externo)
        self.btn_google_lens.setToolTip("Abre a sua foto no Google Lens, no navegador. "
                                        "Fica disponível depois que uma foto é aberta.")
        self.btn_fonte.setToolTip("Abre a página de onde veio a foto de referência.")

        # [FILA 2] Ações Finais
        self.btn_nova = QPushButton("Nova identificação")
        self.btn_nova.setCursor(Qt.PointingHandCursor)
        self.btn_nova.clicked.connect(self._ao_clicar_nova_identificacao)
        self.btn_gravar_exif = QPushButton("Gravar na foto")
        self.btn_gravar_exif.setProperty("class", "primario")  # ação principal da tela
        self.btn_gravar_exif.setCursor(Qt.PointingHandCursor)
        self.btn_gravar_exif.setEnabled(False)
        self.btn_gravar_exif.clicked.connect(self._gravar_metadados_exif)
        self.btn_publicar_inat = QPushButton("Publicar no iNaturalist")
        self.btn_publicar_inat.setToolTip("Publica a foto como observação na sua conta do iNaturalist")
        self.btn_publicar_inat.setCursor(Qt.PointingHandCursor)
        self.btn_publicar_inat.setEnabled(False)
        self.btn_publicar_inat.setVisible(False)  # suprimido na v2.0 até registro do INAT_APP_ID
        self.btn_publicar_inat.clicked.connect(self._publicar_inaturalist)
        self.worker_publicacao = None
        self.btn_publicar_stamps = QPushButton("Publicar iBirder Stamps")
        self.btn_publicar_stamps.setToolTip("Publica a foto no seu álbum online iBirder Stamps")
        self.btn_publicar_stamps.setCursor(Qt.PointingHandCursor)
        self.btn_publicar_stamps.setEnabled(False)
        self.btn_publicar_stamps.clicked.connect(self._publicar_stamps)
        self.worker_stamps = None

        # 4. Blocos Geo e Audio (v1.6.25: Mapa em Card Padronizado)
        self.grupo_mapa_card = QFrame()
        self.grupo_mapa_card.setProperty("class", "painel")
        StyleManager.apply_shadow(self.grupo_mapa_card)
        layout_mapa_card = QVBoxLayout(self.grupo_mapa_card)
        layout_mapa_card.setContentsMargins(12, 18, 12, 12)

        lbl_titulo_geo = QLabel("Localização geográfica")
        lbl_titulo_geo.setProperty("class", "lbl-titulo-sessao")
        layout_mapa_card.addWidget(lbl_titulo_geo)
        
        self.map_principal = MapWidget()
        self.map_principal.setMinimumHeight(400) 
        # Mapa inicia centralizado no Brasil, sem exibir alerta (v1.6.26)
        self.map_principal.update_map(-14.2350, -51.9253, zoom=4, force_hide_alert=True)
        self.map_principal.marker_dragged.connect(self._ao_arrastar_pino)
        self.map_principal.audio_clicked.connect(self._ao_clicar_pin_audio)
        self.map_principal.alert_clicked.connect(self._abrir_dialogo_localizacao)
        layout_mapa_card.addWidget(self.map_principal)

        grupo_geo = QFrame(); grupo_geo.setProperty("class", "painel"); StyleManager.apply_shadow(grupo_geo)
        layout_geo_det = QVBoxLayout(grupo_geo); layout_geo_det.setContentsMargins(12, 18, 12, 12)
        lbl_titulo_geo_card = QLabel("Dados geográficos"); lbl_titulo_geo_card.setProperty("class", "lbl-titulo-sessao")
        layout_geo_det.addWidget(lbl_titulo_geo_card)
        self.lbl_geo_details = QLabel(self.PLACEHOLDER_TEXT); self.lbl_geo_details.setWordWrap(True)
        self.lbl_geo_details.setProperty("class", "container-borda-cinza-fill lbl-placeholder")
        layout_geo_det.addWidget(self.lbl_geo_details)

        grupo_audio = QFrame(); grupo_audio.setProperty("class", "painel"); StyleManager.apply_shadow(grupo_audio)
        layout_audio = QVBoxLayout(grupo_audio); layout_audio.setContentsMargins(12, 18, 12, 12)
        
        # Título restaurado para evitar AttributeError (v1.6.24)
        self.lbl_vocal_title = QLabel("Vocalizações")
        self.lbl_vocal_title.setProperty("class", "lbl-titulo-sessao")
        layout_audio.addWidget(self.lbl_vocal_title)
        self.vocal_details_container = QFrame()
        self.vocal_details_container.setProperty("class", "container-borda-cinza-fill")
        self.vocal_details_layout = QVBoxLayout(self.vocal_details_container)
        self.vocal_details_layout.setContentsMargins(0, 0, 0, 0)
        self.vocal_details_layout.setSpacing(0)
        
        # Placeholder movido para dentro do container cinza (v1.6.23)
        self.lbl_audio_placeholder = QLabel(self.PLACEHOLDER_TEXT)
        self.lbl_audio_placeholder.setProperty("class", "lbl-placeholder")
        self.lbl_audio_placeholder.setAlignment(Qt.AlignCenter)
        self.lbl_audio_placeholder.setMinimumHeight(60)
        self.vocal_details_layout.addWidget(self.lbl_audio_placeholder)
        
        layout_audio.addWidget(self.vocal_details_container)
        # Container inicia visível para manter simetria (v1.6.23)
        self.vocal_details_container.setVisible(True)

        # Fila de fotos de uma pasta (só os layouts com o painel extra "fila" mostram)
        self.painel_fila = PainelFila(self.estado)
        self.painel_fila.abrir_foto.connect(self._carregar_imagem)

        # Cartões das espécies candidatas (Cartões de escolha, Trilha): "É esta" confirma
        self.painel_cartoes = PainelCartoes(self.estado)
        self.painel_cartoes.escolhida.connect(self._escolher_candidata)

        # --- PAINÉIS PARA OS LAYOUTS (v1.4) ---
        self.paineis = Paineis(
            cabecalho=cabecalho,
            foto=self.card_user,
            referencia=self.card_ref,
            identificacao=grupo_resultados,
            etimologia=grupo_etimologia,
            taxonomia=grupo_taxonomia,
            conservacao=grupo_conservacao,
            descricao=self.painel_desc_container,
            btn_lens=self.btn_google_lens,
            btn_fonte=self.btn_fonte,
            buscas=barra_buscas,
            btn_nova=self.btn_nova,
            btn_gravar=self.btn_gravar_exif,
            btn_publicar=self.btn_publicar_inat,
            btn_stamps=self.btn_publicar_stamps,
            mapa=self.grupo_mapa_card,
            geo=grupo_geo,
            sons=grupo_audio,
            fila=self.painel_fila,
            cartoes=self.painel_cartoes,
        )
        self.layout_atual = None
        self._widget_identificacao = None
        self._pilha_raiz = QStackedWidget()
        self.tela_inicial = TelaInicial(self)
        self.tela_inicial.abrir_identificacao.connect(self._ir_para_identificacao)
        self.tela_inicial.arquivo_arrastado.connect(self._abrir_foto_da_tela_inicial)
        self.tela_inicial.abrir_indice.connect(self._abrir_indice_fotos)
        self.tela_inicial.abrir_publicar.connect(self._publicar_stamps_da_inicio)
        self.tela_inicial.abrir_ajuda.connect(self._abrir_manual)
        self.tela_inicial.abrir_config.connect(self._abrir_configuracoes)

        self._container_identificacao = QWidget()
        self._layout_container_id = QVBoxLayout(self._container_identificacao)
        self._layout_container_id.setContentsMargins(0, 0, 0, 0)
        self._layout_container_id.setSpacing(0)

        self._pilha_raiz.addWidget(self.tela_inicial)             # índice 0: Hub A2
        self._pilha_raiz.addWidget(self._container_identificacao)  # índice 1: Identificação
        self.setCentralWidget(self._pilha_raiz)

        config_inicial = carregar_config()
        definir_animacoes(config_inicial.get("animacoes", True))
        self._aplicar_layout(config_inicial.get("layout"))
        self._pilha_raiz.setCurrentIndex(0)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Pronto para uso (Local)")
        self.status_bar.setVisible(False)

        # Atalhos (valem em todos os layouts)
        QShortcut(QKeySequence.Open, self, activated=self._abrir_seletor_arquivo)
        QShortcut(QKeySequence.Save, self, activated=self._atalho_gravar)
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._atalho_buscar_especie)
        QShortcut(QKeySequence("Ctrl+Shift+O"), self, activated=self._atalho_abrir_pasta)
        QShortcut(QKeySequence("Ctrl+Shift+F"), self, activated=self._procurar_fotos_novas)
        QShortcut(QKeySequence("Ctrl+I"), self, activated=self._abrir_indice_fotos)

    def _abrir_indice_fotos(self):
        """Abre (ou traz à frente) o Índice de fotos processadas em paralelo à janela principal."""
        from ui.dialogs.indice_dialog import IndiceDialog
        if self._dialogo_indice is None or not shiboken6.isValid(self._dialogo_indice):
            self._dialogo_indice = IndiceDialog(parent=self)
            self._dialogo_indice.abrir_no_ibirder.connect(self._abrir_foto_do_indice)
        else:
            self._dialogo_indice.recarregar()
        self._dialogo_indice.show()
        self._dialogo_indice.raise_()
        self._dialogo_indice.activateWindow()

    def _abrir_foto_do_indice(self, caminho):
        """Abre na janela principal uma foto escolhida no Índice."""
        self.raise_()
        self.activateWindow()
        self._carregar_imagem(caminho)

    def _atalho_abrir_pasta(self):
        """Ctrl+Shift+O: abre uma pasta na fila (só nos layouts que têm a fila)."""
        if self.layout_atual is not None and "fila" in self.layout_atual.paineis_extras:
            self._mostrar_widget(self.painel_fila)  # na Trilha, a fila fica na 1ª etapa
            self.painel_fila.escolher_pasta()

    def _atalho_buscar_especie(self):
        """Ctrl+K: vai para o campo do nome científico, pronto para digitar."""
        self._mostrar_widget(self.input_especie)
        self.input_especie.setFocus(Qt.ShortcutFocusReason)
        self.input_especie.selectAll()

    def _atalho_gravar(self):
        """Ctrl+S: o mesmo que o botão Gravar, só quando ele está liberado."""
        if not self.btn_gravar_exif.isEnabled():
            return
        self._mostrar_widget(self.btn_gravar_exif)  # na Trilha, o botão fica na última etapa
        if self.btn_gravar_exif.isVisible():
            self._gravar_metadados_exif()

    def _ir_para_inicio(self):
        """Retorna à Tela Inicial (Hub A2)."""
        self._pilha_raiz.setCurrentWidget(self.tela_inicial)
        self.status_bar.setVisible(False)

    def _ir_para_identificacao(self):
        """Exibe o módulo de identificação (M1, M2 ou M3)."""
        self._pilha_raiz.setCurrentWidget(self._container_identificacao)
        self.status_bar.setVisible(True)

    def _abrir_foto_da_tela_inicial(self, caminho):
        """Abre uma foto arrastada sobre a Tela Inicial diretamente na identificação."""
        self._ir_para_identificacao()
        self._carregar_imagem(caminho)

    def _publicar_stamps_da_inicio(self):
        """Acesso direto à publicação iBirder Stamps a partir da Tela Inicial."""
        if self.caminho_imagem_atual and self.btn_publicar_stamps.isEnabled():
            self._ir_para_identificacao()
            self._publicar_stamps()
        else:
            self._abrir_configuracoes(aba_inicial=0)

    def _alternar_tema_rapido(self):
        """Alterna imediatamente entre modo escuro suavizado e claro suavizado."""
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        cfg = carregar_config()
        novo_modo = "claro" if StyleManager.tema_atual().escuro else "escuro"
        cfg["modo"] = novo_modo
        salvar_config(cfg)
        if app is not None:
            StyleManager.apply_theme(app, tema=cfg.get("tema", "clean"), modo=novo_modo)

    def _aplicar_layout(self, id_layout):
        """
        Arruma os painéis no layout pedido (ui/layouts/). Pode ser chamado com a janela
        aberta: os painéis passam para o novo widget central com o conteúdo intacto.
        """
        layout = obter_layout(id_layout)
        if self.layout_atual is layout:
            return
        self._desligar_controles(self._widget_identificacao)
        # Lugares de foto fora de layout (PortaFoto, ColunaFotos) tiram o mínimo dos cards;
        # o layout novo recebe os cards com o mínimo de sempre
        for card in (self.card_user, self.card_ref):
            card.setMinimumWidth(card.minimumSizeHint().width())
        # montar() reparenta os painéis; só depois o widget antigo (já vazio) é descartado
        central = layout.montar(self.paineis, self.estado)
        # Painel extra que o novo layout não usa: fica guardado (escondido) na janela,
        # senão iria embora junto com o widget central antigo
        for nome in PAINEIS_EXTRAS:
            painel = getattr(self.paineis, nome)
            if painel is not None and nome not in layout.paineis_extras:
                painel.setParent(self)
        antigo = self._widget_identificacao
        if antigo is not None:
            self._layout_container_id.removeWidget(antigo)
            antigo.deleteLater()
        self._layout_container_id.addWidget(central)
        self._widget_identificacao = central
        self.layout_atual = layout
        encadear_tab(self.paineis)
        if hasattr(self, "barra_candidatas"):
            self._refazer_candidatos()
        QTimer.singleShot(0, self._focar_inicio)
        logging.info(f"Layout da janela principal: {layout.nome}")

    def _focar_inicio(self):
        """
        Foco inicial fora do cabeçalho: no Qt ele caía no Recomeçar (Enter apagava o trabalho).
        Vai para o campo da espécie, se visível; senão, para o próprio layout (sem anel).
        """
        central = self.centralWidget()
        if central is None or self.layout_atual is None:
            return
        alvo = alvo_foco_inicial(self.layout_atual)
        campo = getattr(self, "input_especie", None)
        lista = getattr(getattr(self, "painel_fila", None), "lista", None)
        if alvo == "campo" and campo is not None and campo.isVisible():
            campo.setFocus(Qt.OtherFocusReason)
        elif alvo == "fila" and lista is not None and lista.isVisible():
            lista.setFocus(Qt.OtherFocusReason)
        else:
            central.setFocusPolicy(Qt.ClickFocus)
            central.setFocus(Qt.OtherFocusReason)

    @staticmethod
    def _desligar_controles(central):
        """
        Apaga já os controles do layout que sai (QObjects filhos da raiz que não são widgets).
        Eles ouvem o estado e a fila, que continuam vivos; se ficassem até o widget central ser
        descartado, um sinal emitido no meio da troca chegaria a sobreposições já apagadas.
        """
        if central is None:
            return
        for filho in central.children():
            if not isinstance(filho, QWidget) and shiboken6.isValid(filho) and \
                    type(filho).__name__.startswith("_Controle"):
                shiboken6.delete(filho)

    def _mostrar_widget(self, widget):
        """
        Deixa o widget à vista: abre a aba (ou a página da Trilha) que o contém e rola até
        ele, se o layout tiver.
        """
        filho, pai = widget, widget.parentWidget()
        rolagem = None
        while pai is not None:
            if isinstance(pai, SecaoRecolhivel) and not pai.esta_aberta():
                pai.abrir()  # seção fechada do inspetor (Mesa de luz)
            if isinstance(pai, Gaveta) and not pai.esta_aberta():
                pai.abrir()  # gaveta fechada (ficha do Foco)
            if isinstance(pai, QStackedWidget):
                if isinstance(pai.parentWidget(), QTabWidget):
                    pai.parentWidget().setCurrentWidget(filho)
                else:
                    pai.setCurrentWidget(filho)
            if rolagem is None and isinstance(pai, QScrollArea):
                rolagem = pai
            filho, pai = pai, pai.parentWidget()
        if rolagem is not None:
            rolagem.ensureWidgetVisible(widget)

    def _aplicar_estilo(self):
        """Configura o estilo visual da janela via Sovereign Style (v0.6.3 / v0.8.0)."""
        # Agora o estilo é 100% centralizado no StyleManager.py. 
        # Mantemos esta chamada apenas para retrocompatibilidade de fluxo.
        pass

    def changeEvent(self, event):
        """Blindagem Atômica de Cores (v0.6.8 / v0.6.9 - Anti-Recursion): 
        Rechaça mudanças de paleta impostas pelo Windows Dark Mode com trava de segurança."""
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.PaletteChange:
            if self._bloqueio_palette:
                return
                
            self._bloqueio_palette = True
            try:
                # Sincronia de Title Bar e Ícone: o corpo mantém o tema escolhido no iBirder
                # O corpo da janela ignora a mudança de paleta para evitar o bug de inversão.
                dark_mode = StyleManager.detect_dark_mode()
                
                app = QApplication.instance()
                logging.debug(f"Watchdog v0.6.6: reafirmando o tema do iBirder. DarkMode: {dark_mode}")

                app = QApplication.instance()
                if app:
                    # Reafirma o tema escolhido (sem efeito se já estiver aplicado)
                    StyleManager.apply_theme(app, tema=StyleManager.tema_atual().id)
                
                # Sincronia de Title Bar e Ícone
                StyleManager.setup_window_theme(self)
                StyleManager.set_app_icon(self, dark_mode=dark_mode)
                
            finally:
                self._bloqueio_palette = False
                
        super().changeEvent(event)

    def _abrir_manual(self, secao_inicial="inicio"):
        """Abre o Guia do Usuário v2.0 com atalhos de suporte."""
        dialog = ManualUsuarioDialog(
            self,
            secao_inicial=secao_inicial,
            on_verificar_atualizacoes=self._verificar_atualizacoes,
            on_copiar_diagnostico=self._copiar_diagnostico,
            on_abrir_logs=self._abrir_pasta_logs,
        )
        dialog.exec()

    def _abrir_menu_ajuda(self):
        """Menu do botão de ajuda: manual, atualizações, diagnóstico para suporte e pasta de logs."""
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self)
        menu.addAction("Manual do usuário", self._abrir_manual)
        menu.addAction("Verificar atualizações", self._verificar_atualizacoes)
        menu.addSeparator()
        menu.addAction("Procurar fotos novas em pastas...", self._procurar_fotos_novas)
        menu.addSeparator()
        menu.addAction("Copiar diagnóstico", self._copiar_diagnostico)
        menu.addAction("Abrir pasta de logs", self._abrir_pasta_logs)
        menu.exec(self.btn_ajuda.mapToGlobal(self.btn_ajuda.rect().bottomLeft()))

    def _procurar_fotos_novas(self):
        """Ctrl+Shift+F ou menu Ajuda: lista as subpastas com fotos ainda não processadas e abre uma na fila."""
        from ui.dialogs.varredura_dialog import DialogoVarredura
        tem_fila = self.layout_atual is not None and "fila" in self.layout_atual.paineis_extras
        dialogo = DialogoVarredura(self, permite_fila=tem_fila)
        if dialogo.exec() and dialogo.pasta_para_fila and tem_fila:
            self._mostrar_widget(self.painel_fila)  # na Trilha, a fila fica na 1ª etapa
            self.painel_fila.carregar_pasta(dialogo.pasta_para_fila)

    def _verificar_atualizacoes(self):
        """Verificação manual de nova versão (ignora o intervalo de 24 h e a versão ignorada)."""
        self.statusBar().showMessage("Verificando se há nova versão do iBirder...", 5000)
        self.orchestrator.verificar_atualizacao_app()

    def _copiar_diagnostico(self):
        """Copia versões, configuração (sem chaves) e o fim do log para enviar ao suporte."""
        from core.logger import gerar_diagnostico
        QApplication.clipboard().setText(gerar_diagnostico())
        DialogoAviso(
            "Diagnóstico copiado",
            "As informações de diagnóstico foram copiadas para a área de transferência.\n\n"
            "Cole (Ctrl+V) em um e-mail ou mensagem para o suporte. "
            "As chaves de API não são incluídas.",
            self, tipo="info").exec()

    def _abrir_pasta_logs(self):
        from core.paths import LOGS_DIR
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOGS_DIR)))

    def _obter_sciname_atual(self):
        return self.dados_identificacao_atual.get("nome_cientifico", "")

    def _buscar_wikiaves(self):
        """Abre WikiAves priorizando o link direto da espécie (v1.6.7)."""
        link_direto = self.dados_identificacao_atual.get("link_origem")
        if link_direto and "wikiaves.com.br" in link_direto:
            QDesktopServices.openUrl(QUrl(link_direto))
            return

        sciname = self._obter_sciname_atual()
        if sciname and "Inconclusiva" not in sciname:
            url = f"https://www.wikiaves.com.br/index.php?t=s&s={urllib.parse.quote(sciname)}"
            QDesktopServices.openUrl(QUrl(url))

    def _buscar_ebird(self):
        """Abre eBird priorizando o link direto da espécie (v1.6.7)."""
        link_direto = self.dados_identificacao_atual.get("link_ebird")
        if link_direto and "ebird.org" in link_direto:
            QDesktopServices.openUrl(QUrl(link_direto))
            return

        sciname = self._obter_sciname_atual()
        if sciname and "Inconclusiva" not in sciname:
            # Fallback limpo para a página de espécie no eBird (v1.6.7)
            url = f"https://ebird.org/species/{urllib.parse.quote(sciname).replace('%20', '')}"
            QDesktopServices.openUrl(QUrl(url))

    def _atualizar_mapa_com_gbif(self, sciname):
        """Atualiza o mapa com a camada GBIF se houver coordenadas definidas."""
        pass 

    # ... Metodos auxiliares ...

    def _buscar_google(self):
        sciname = self._obter_sciname_atual()
        if sciname and "Inconclusiva" not in sciname:
            url = f"https://www.google.com/search?q={urllib.parse.quote(sciname)}"
            QDesktopServices.openUrl(QUrl(url))

    def _escolher_candidata(self, nome_cientifico):
        """
        "É esta" num cartão: a espécie já aberta só é confirmada (nenhuma consulta nova);
        outra espécie faz a busca manual, o mesmo que digitar o nome, e fica confirmada.
        """
        atual = self.estado.nome_cientifico
        mesma = atual and " ".join(atual.split()[:2]).lower() == " ".join(nome_cientifico.split()[:2]).lower()
        if not mesma:
            self._buscar_candidato(nome_cientifico)
        self.estado.confirmar()

    def _buscar_candidato(self, nome_cientifico):
        """Clique em uma sugestão alternativa: busca manual da espécie."""
        self.input_especie.setText(nome_cientifico)
        self._realizar_busca_manual()

    def _mostrar_candidatos(self, titulo, candidatos, marcar_sem_registro=False, aviso_html=""):
        """
        Sugestões como botões (até 3): nome científico e confiança; um clique faz a busca
        manual. O rótulo acima mostra o aviso (se houver) e o título.
        """
        from modules.step3_geography import listas_conservacao as listas
        # Guardados para refazer na troca de layout (com ou sem cartões)
        self._ultimos_candidatos = (titulo, list(candidatos or []), marcar_sem_registro, aviso_html)
        # Com os cartões de candidatas na tela, os chips repetiriam a mesma lista (revisão de 09/12/2026)
        layout = getattr(self, "layout_atual", None)
        if layout is not None and "cartoes" in layout.paineis_extras:
            candidatos = []
        html = aviso_html
        if candidatos:
            html += f'<div style="font-size: 12px; color: var(--texto);">{titulo}</div>'
        StyleManager.definir_texto(self.lbl_candidatos, html)
        self.lbl_candidatos.setVisible(bool(html))

        self._limpar_candidatos()
        for cand in candidatos[:3]:
            nome = cand.get("nome_cientifico") or cand.get("label", "")
            if not nome:
                continue
            botao = QPushButton(f"{nome}  {cand.get('confianca', 0.0)*100:.0f}%")
            botao.setProperty("class", "chip")
            botao.setCursor(Qt.PointingHandCursor)
            dica = f"Pesquisar {nome}"
            if marcar_sem_registro and not listas.registrada_no_brasil(nome):
                botao.setText(botao.text() + "  ·  sem registro no Brasil")
                dica += " (sem registro de grau de pesquisa no Brasil no iNaturalist)"
            botao.setToolTip(dica)
            botao.clicked.connect(lambda _=False, n=nome: self._buscar_candidato(n))
            self.layout_candidatas.addWidget(botao)
        self.barra_candidatas.setVisible(self.layout_candidatas.count() > 0)

    def _refazer_candidatos(self):
        """Mostra de novo os últimos candidatos no formato do layout atual (chips ou só o aviso)."""
        ultimos = getattr(self, "_ultimos_candidatos", None)
        if ultimos:
            self._mostrar_candidatos(*ultimos)

    def _limpar_candidatos(self):
        while self.layout_candidatas.count():
            item = self.layout_candidatas.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.barra_candidatas.setVisible(False)

    def _realizar_busca_manual(self):
        texto = self.input_especie.text().strip()
        if not texto:
             return
        
        # 1. Resetar Interface PRIMEIRO (v0.6.6)
        # Preserva a foto do usuário e as coordenadas atuais antes da nova cascata
        self._resetar_interface(manter_imagem=True)
        
        self.status_bar.showMessage(f"Busca manual: {texto}")
        if self.dados_identificacao_atual is None:
             self.dados_identificacao_atual = {}
             
        # Formatação Taxonômica Rigorosa
        import re
        sci_clean = re.sub(r'[\(\[].*?[\)\]]', '', texto).strip()
        parts = sci_clean.split()
        if len(parts) >= 2 and parts[1].lower() in ("sp", "sp."):
            sci_formatted = parts[0].capitalize()  # "Sporophila sp." = o gênero
        elif len(parts) >= 2:
            sci_formatted = f"{parts[0].capitalize()} {parts[1].lower()}"
        else:
            sci_formatted = sci_clean.capitalize()
            
        # Atualiza Campo e Estilo
        self.input_especie.setText(sci_formatted)
        # Estilo Biológico Centralizado (v0.8.1/v0.6.6)
        self.input_especie.setProperty("class", "sci-name-input")
        self.input_especie.style().unpolish(self.input_especie)
        self.input_especie.style().polish(self.input_especie)

        self.dados_identificacao_atual["nome_cientifico"] = sci_formatted
        self.especie_em_processamento = sci_formatted # Persistência Atômica v0.6.8
        self.estado.especie_digitada(sci_formatted)
        StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", ""))
        self.lbl_nome_comum.setVisible(True)
        self.txt_descricao.setHtml("<i>Identificado pelo usuário.</i>")
        self.txt_descricao.setVisible(True)
        
        self.input_especie.setText(sci_formatted) # Garante o texto no widget
        
        self._iniciar_busca_imagem(sci_formatted)
        
        # Sincronizar localização atual com Orchestrator (v0.4.8)
        self.orchestrator.update_location(self.lat_atual, self.lon_atual)
        
        # O Orchestrator assume a cascata linear 1->2->3->4->5 a partir daqui (v0.4.6)
        self.orchestrator.start_cascade_from_step2(sci_formatted)
        
        self.btn_wiki.setVisible(True); self.btn_wiki.setEnabled(True)
        self.btn_google.setVisible(True); self.btn_google.setEnabled(True)
        self.btn_ebird.setVisible(True); self.btn_ebird.setEnabled(True)


    def _abrir_google_lens(self):
        if not self.caminho_imagem_atual:
             return
        
        clipboard = QApplication.clipboard()
        clipboard.setText(self.caminho_imagem_atual)
        QDesktopServices.openUrl("https://lens.google.com/upload")
        
        settings = QSettings("iBirder", "App")
        dont_show = settings.value("lens_dont_show_again", False, type=bool)
        
        if dont_show:
            return

        msg = QMessageBox(self)
        msg.setWindowTitle("iBirder - Pesquisa Visual")
        
        msg.setStyleSheet(StyleManager.render("""
            QMessageBox {
                background-color: var(--superficie_alt);
            }
            QLabel {
                color: var(--texto);
                font-size: 13px;
            }
            QPushButton {
                background-color: var(--destaque);
                color: var(--texto_destaque);
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: bold;
                border: 1px solid var(--destaque_hover);
            }
            QPushButton:hover {
                background-color: var(--destaque_hover);
            }
            QCheckBox {
                background-color: transparent;
                color: var(--texto_secundario);
                font-size: 12px;
                margin-top: 10px;
            }
        """))
        
        msg.setText("O Google Lens foi aberto no seu navegador.")
        msg.setInformativeText(StyleManager.render(
            "Agora, <b>arraste a foto do iBirder</b> ou copie e cole (Ctrl+V) a imagem na página para identificar.<br><br>"
            "<i>(O caminho da imagem foi copiado para sua área de transferência)</i>"
            "<br><br><span style='font-size: 12px; color: var(--texto_suave);'>Nota: A imagem foi otimizada para garantir a compatibilidade com o Google.</span>"
        ))
        msg.setIcon(QMessageBox.Information)
        msg.addButton("Entendi", QMessageBox.AcceptRole)
        
        chk_dont_show = QCheckBox("Não exibir esta mensagem novamente", msg)
        msg.setCheckBox(chk_dont_show)
        msg.exec()
        
        if chk_dont_show.isChecked():
            settings.setValue("lens_dont_show_again", True)

    def abrir_foto_externa(self, caminho: str):
        """Foto enviada por outra execução ("Abrir com" com o app já aberto): traz a janela à frente e abre."""
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        if caminho and os.path.exists(caminho):
            self._ao_soltar_foto(caminho)

    def _ao_soltar_foto(self, caminho):
        """Foto arrastada ou aberta de fora: pergunta antes de descartar uma conferência não gravada."""
        if self._confirmar_recomeco():
            self._carregar_imagem(caminho)

    def avisar_config_corrompido(self, copia):
        """O config.json estava ilegível: foi guardado como cópia e o app voltou ao padrão."""
        DialogoAviso("Configurações restauradas",
                     "O arquivo de configurações estava danificado e não pôde ser lido. "
                     f"Uma cópia foi guardada em:\n{copia}\n\n"
                     "O iBirder voltou às configurações padrão. Informe de novo as chaves de API "
                     "na engrenagem (⚙), se usar a identificação em nuvem.",
                     self, tipo="erro").exec()

    def _carregar_imagem(self, caminho: str):
        # Foto já processada pelo iBirder: mostra o que foi gravado e quando, e pergunta
        # (o caminho muda se o usuário desfizer a renomeação nesse aviso)
        caminho = self._confirmar_reprocessamento(caminho)
        if not caminho:
            return

        self._resetar_interface() # Limpa tudo primeiro

        self.caminho_imagem_atual = caminho
        # Carrega no card (e configura drag)
        self.card_user.set_image_path(caminho) 
        
        # --- Extração de Metadados (EXIF) v0.3.14 (Granular & Safe) ---
        autor_exif = "Autor desconhecido"
        data_exif = "Data não disponível"
        
        exif_raw = None
        try:
            with Image.open(caminho) as img:
                exif_raw = img._getexif()
        except Exception:
            pass
            
        if exif_raw:
            # Mapear Tags (Código -> Nome)
            try:
                exif = {ExifTags.TAGS.get(k, k): v for k, v in exif_raw.items()}
            except Exception:
                exif = {}

            # 1. Autor (Isolado)
            try:
                artist = exif.get("Artist")
                xp_author = exif.get("XPAuthor")
                
                if artist:
                     autor_exif = f"Autor: {str(artist).strip()}"
                elif xp_author:
                     # XP tags geralmente são bytes com null terminator
                     if isinstance(xp_author, bytes):
                        val = xp_author.decode("utf-16le").replace('\x00', '').strip()
                        if val: autor_exif = f"Autor: {val}"
            except Exception:
                pass # Mantém default "Autor desconhecido"
            
            # 2. Data (Isolado)
            try:
                date_str = exif.get("DateTimeOriginal")
                if date_str:
                     dt = datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S")
                     data_exif = dt.strftime("%d/%m/%Y - %H:%M")
            except Exception:
                pass # Mantém default "Data não disponível"

        self.card_user.set_overlay_details(autor_exif, data_exif)
        
        # Persistência
        folder = str(Path(caminho).parent)
        settings = QSettings("iBirder", "App")
        settings.setValue("last_folder", folder)
        
        self.status_bar.showMessage(f"Imagem: {Path(caminho).name}")
        self.btn_google_lens.setEnabled(True)
        
        # --- Geo (v0.3.1) ---
        coords = extract_lat_lon(caminho)
        if coords:
            lat, lon = coords
            self.lat_atual = lat
            self.lon_atual = lon
            logging.debug(f"Coordenadas encontradas na imagem: {lat}, {lon}")
            
            if self.map_principal:
                # Mapa atualiza apenas com coordenadas por enquanto. 
                self.map_principal.update_map(lat, lon, zoom=6, add_marker=True)
                
            # Atualiza card geo
            self.lbl_geo_details.setVisible(True)
            StyleManager.definir_texto(self.lbl_geo_details, f"Lat: {lat:.4f}, Lon: {lon:.4f} (Processando...)")
            self.lbl_geo_details.setProperty("class", "container-borda-cinza-fill")
            self.lbl_geo_details.style().unpolish(self.lbl_geo_details)
            self.lbl_geo_details.style().polish(self.lbl_geo_details)
            
            # GeoAnalyst (v0.3.11)
            self._atualizar_geo_info(lat, lon)
                
        else:
            # Se não tem na imagem, verifica se tem manual anterior para manter como atual
            if getattr(self, "ultima_localizacao_manual", None):
                 self.lat_atual, self.lon_atual = self.ultima_localizacao_manual
            
            logging.debug("Sem dados GPS na imagem.")
            
            if self.map_principal:
                 # Se for uma NOVA imagem carregada sem GPS, mantemos o mapa no Brasil e ativamos o alerta (v1.6.26)
                 self.map_principal.update_map(-14.2350, -51.9253, zoom=4, force_hide_alert=False)
                 self.lbl_geo_details.setVisible(True)
                 StyleManager.definir_texto(self.lbl_geo_details, "Localização não detectada na imagem.")
                 self.lbl_geo_details.setProperty("class", "container-borda-cinza-fill")
                 self.lbl_geo_details.style().unpolish(self.lbl_geo_details)
                 self.lbl_geo_details.style().polish(self.lbl_geo_details)
             
        self._identificar_ave()

    def _confirmar_reprocessamento(self, caminho):
        """
        Caminho da foto a processar, ou None se ela já tem registro do iBirder e o usuário ignorou.
        O caminho pode mudar se o usuário desfizer a renomeação no aviso.
        """
        from modules.step6_persistence.registro_ibirder import ler_registro
        registro = ler_registro(caminho)
        if not registro:
            return caminho
        logging.info(f"Foto já processada pelo iBirder: {Path(caminho).name} ({len(registro['tags'])} tags)")
        from ui.dialogs.registro_dialog import DialogoFotoProcessada
        dialogo = DialogoFotoProcessada(registro, Path(caminho).name, self, caminho=caminho)
        processar = dialogo.exec()
        caminho = str(dialogo.caminho)
        if processar:
            return caminho
        self.status_bar.showMessage(f"Foto ignorada (já processada): {Path(caminho).name}", 8000)
        return None

    def _ao_arrastar_pino(self, lat, lon):
        logging.info(f"Pino do mapa arrastado para: Lat {lat}, Lon {lon}")
        lat = round(lat, 6)
        lon = round(lon, 6)
        self.lat_atual = lat
        self.lon_atual = lon
        self.status_bar.showMessage(f"Coordenadas atualizadas via mapa (Lat {lat}, Lon {lon})")
        self._atualizar_geo_info(lat, lon)

    def _abrir_dialogo_localizacao(self):
        dialog = LocationDialog(self)
        if dialog.exec():
            lat, lon = dialog.get_coordinates()
            if lat is not None and lon is not None:
                self.lat_atual = lat
                self.lon_atual = lon
                # Atualizar mapa
                if self.map_principal:
                    # Se já temos espécie identificada, passamos o nome para o GBIF
                    sciname = self.dados_identificacao_atual.get("nome_cientifico")
                    self.map_principal.update_map(lat, lon, zoom=6, add_marker=True, scientific_name=sciname)
                
                # Atualizar card geográfico
                self.lbl_geo_details.setVisible(True)
                StyleManager.definir_texto(self.lbl_geo_details, f"Lat: {lat:.4f}, Lon: {lon:.4f} (Manual)")
                self.lbl_geo_details.setProperty("class", "container-borda-cinza-fill")
                self.lbl_geo_details.style().unpolish(self.lbl_geo_details)
                self.lbl_geo_details.style().polish(self.lbl_geo_details)
                
                self._atualizar_geo_info(lat, lon)
                
                # Salva a localização manual para ser usada ao recarregar imagem ou atualizar mapa
                self.ultima_localizacao_manual = (lat, lon)
                
                # ATUALIZAÇÃO INTELIGENTE (v0.6.8)
                sci_name = self.dados_identificacao_atual.get("nome_cientifico") or self.especie_em_processamento
                if sci_name and sci_name != "Identificação Inconclusiva" and "..." not in sci_name:
                    self.status_bar.showMessage("Localização atualizada. Refinando dados regionais...")
                else:
                    self._identificar_ave()

    def _identificar_ave(self):
        if not self.caminho_imagem_atual:
            return

        if self.ai_status == 'RESTART_REQUIRED':
             msg = QMessageBox()
             msg.setIcon(QMessageBox.Information)
             msg.setWindowTitle("Reinicialização Necessária")
             msg.setText("Os componentes de Inteligência Artificial foram instalados com sucesso!\n\nPor favor, feche e abra o iBirder novamente para ativar o novo sistema.")
             msg.addButton("Entendi, vou reiniciar", QMessageBox.AcceptRole)
             msg.exec()
             return

        StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", self.PLACEHOLDER_TEXT, is_placeholder=True))
        StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", self.PLACEHOLDER_TEXT, is_placeholder=True))
        
        self.txt_etimologia.clear()
        self.txt_etimologia.setPlaceholderText(self.PLACEHOLDER_TEXT)
        self.lbl_titulo_etimologia.setVisible(True)
        self.txt_etimologia.setVisible(True)
        
        if hasattr(self, 'lbl_taxonomia_texto'):
            StyleManager.definir_texto(self.lbl_taxonomia_texto, self.PLACEHOLDER_TEXT)
            self.lbl_taxonomia_texto.setProperty("class", "container-borda-cinza-fill lbl-placeholder")
            self.lbl_taxonomia_texto.setVisible(True)
        
        self.input_especie.clear() 
        self.input_especie.setProperty("class", "sci-name-input")
        self.input_especie.style().unpolish(self.input_especie)
        self.input_especie.style().polish(self.input_especie)
        
        StyleManager.definir_texto(self.lbl_geo_details, self.PLACEHOLDER_TEXT)
        self.lbl_geo_details.setProperty("class", "container-borda-cinza-fill lbl-placeholder")
        self.lbl_geo_details.setVisible(True)
        
        if hasattr(self, 'lbl_conservacao_texto'):
            StyleManager.definir_texto(self.lbl_conservacao_texto, self.PLACEHOLDER_TEXT)
            self.lbl_conservacao_texto.setProperty("class", "container-borda-cinza-fill lbl-placeholder")
            self.lbl_conservacao_texto.setVisible(True)
            
        self.txt_descricao.clear()
        self.txt_descricao.setPlaceholderText(self.PLACEHOLDER_TEXT)
        
        self.lbl_audio_placeholder.setText(self.PLACEHOLDER_TEXT)
        self.lbl_audio_placeholder.setProperty("class", "container-borda-tracejada lbl-placeholder")
        self.lbl_audio_placeholder.setVisible(True)
        
        self.card_ref.set_placeholder(self.PLACEHOLDER_TEXT)
        self.status_bar.showMessage("Iniciando IA Local...")
        
        self.card_user.setAcceptDrops(False) 
        self.estado.foto_aberta(self.caminho_imagem_atual)
        
        try:
            self.orchestrator.update_location(self.lat_atual, self.lon_atual)
            self.orchestrator.start_pipeline_identificacao(self.caminho_imagem_atual)
        except Exception as e:
            self._ao_erro_identificacao(f"Falha ao iniciar orchestrator: {e}")

    def _ao_progresso_identificacao(self, mensagem):
        self.status_bar.showMessage(mensagem)

    def _ao_concluir_identificacao(self, resultado):
        self.card_user.setAcceptDrops(True)
        self._atualizar_info_ave(resultado)

    def _atualizar_info_ave(self, dados: dict):
        self.dados_identificacao_atual = dados
        
        raw_sci = dados.get("nome_cientifico", "")
        
        import re
        sci_clean = re.sub(r"[(\[].*?[)\]]", "", raw_sci)
        parts = sci_clean.strip().split()
        if len(parts) >= 2:
            sci = f"{parts[0]} {parts[1]}"
        else:
            sci = sci_clean.strip()
            
        status_msg = dados.get("status_msg", "")
        top_candidates = dados.get("top3") or dados.get("top_candidates", [])
        
        # Certeza dita pela origem (revisão de estilos, item 6): o modelo fica no tooltip
        html_cert, dica_cert = html_certeza(dados)
        StyleManager.definir_texto(self.lbl_certeza, html_cert)
        self.lbl_certeza.setToolTip(dica_cert)
        self.lbl_certeza.setVisible(True)

        if "Inconclusiva" not in status_msg and "Baixa" not in status_msg and sci:
            # ... (formatação sci_formatted existente)
            sci_clean = re.sub(r"[(\[].*?[)\]]", "", sci).strip()
            parts = sci_clean.split()
            if len(parts) >= 2:
                sci_formatted = f"{parts[0].capitalize()} {parts[1].lower()}"
            else:
                sci_formatted = sci_clean.capitalize()

            self.input_especie.setText(sci_formatted)
            self.input_especie.style().unpolish(self.input_especie)
            self.input_especie.style().polish(self.input_especie)
            
            if self.dados_identificacao_atual:
                self.dados_identificacao_atual["nome_cientifico"] = sci_formatted
            
            aviso = dados.get("aviso_sugestao")
            rank = dados.get("rank", "especie")
            if aviso and rank != "especie":
                # Identificação ao menor táxon: gênero (família, ordem) seguro, espécie não
                from modules.step1_identity.hierarquia import NOMES_RANK
                html = (f'<div style="font-size: 12px; color: var(--alerta_texto); background: var(--alerta_fundo); padding: 6px;">'
                        f'⚠ {aviso}</div>')
                self._mostrar_candidatos(f"<b>Espécies possíveis</b> em {dados.get('rotulo_taxon', sci)} (clique para pesquisar):",
                                         top_candidates or [], aviso_html=html)
                self.status_bar.showMessage(f"Identificação no nível de {NOMES_RANK[rank]}: "
                                            f"{dados.get('rotulo_taxon', sci)}", 15000)
            elif aviso:
                # Sugestão só da IA local (sem nuvem para confirmar): mostra as outras candidatas
                alternativas = (top_candidates or [])[1:]
                html = (f'<div style="font-size: 12px; color: var(--alerta_texto); background: var(--alerta_fundo); padding: 6px;">'
                        f'⚠ {aviso}</div>')
                self._mostrar_candidatos("<b>Outras candidatas</b> (clique para pesquisar):",
                                         alternativas, aviso_html=html)
                self.status_bar.showMessage("Sugestão da IA local: confira a espécie.", 15000)
            else:
                self._mostrar_candidatos("", [])
        else:
             self.input_especie.clear()
             self.input_especie.setProperty("class", "container-borda-cinza")
             self.input_especie.style().unpolish(self.input_especie)
             self.input_especie.style().polish(self.input_especie)
             
             # Sugestões alternativas da IA local (clicáveis). Antes nunca apareciam:
             # a identificação não enviava os candidatos.
             from modules.step1_identity.id_worker import foto_no_brasil
             no_brasil = bool(foto_no_brasil(self.lat_atual, self.lon_atual))
             self._mostrar_candidatos("<b>Sugestões alternativas</b> (clique para pesquisar):",
                                      top_candidates or [], marcar_sem_registro=no_brasil)
        
        if status_msg == "Baixa confiança":
            self.status_bar.showMessage("Identificação inconclusiva.")
            # ... 
            self.btn_wiki.setEnabled(False)
            self.btn_google.setEnabled(False)
            self.btn_ebird.setEnabled(False)
            
            self.card_ref.set_placeholder("Busca visual suspensa")
            self.card_ref.set_pixmap(None)
            self.card_ref.set_overlay_text(None)
            
            StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", "Identificação Inconclusiva"))
            StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", "---"))
            self.btn_google_lens.setEnabled(True)

        else:
            if not dados.get("aviso_sugestao"):
                self.status_bar.showMessage("Identificação concluída.")
            
            self.btn_wiki.setEnabled(True)
            self.btn_google.setEnabled(True)
            self.btn_ebird.setEnabled(True)
            self.btn_gravar_exif.setEnabled(True)
            self.btn_publicar_inat.setEnabled(True)
            self.btn_publicar_stamps.setEnabled(True)
            self.btn_wiki.setVisible(True)
            self.btn_google.setVisible(True)
            self.btn_ebird.setVisible(True)
            
            if sci:
                self._iniciar_busca_imagem(sci)
        
    def _ao_erro_identificacao(self, erro_msg):
        self.status_bar.showMessage("Erro na identificação.")
        self.card_user.setAcceptDrops(True)
        StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", erro_msg))
        StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", erro_msg))
        self.lbl_etimologia_texto.setText("Ocorreu um erro durante a identificação local.")
        
    # --- Áudio Player (v0.4.0) ---

    def _ao_encontrar_audio(self, resultados):
        """Recebe lista de áudios e cria os players."""
        if not hasattr(self, 'vocal_details_container') or not self.vocal_details_container:
             return

        layout = self.vocal_details_container.layout()
        if not layout:
            return

        if resultados:
            self.lbl_audio_placeholder.setVisible(False) 
            self.vocal_details_container.setVisible(True)
            for i, audio in enumerate(resultados):
                card = VocalAuditCard(
                    audio_data=audio,
                    ranking_index=i+1, 
                    on_click=self._abrir_detalhes_vocal,
                    parent=self.vocal_details_container
                )
                layout.addWidget(card)
                
                if not hasattr(self, 'active_audio_players'):
                    self.active_audio_players = []
                self.active_audio_players.append(card)
            
    def _abrir_detalhes_vocal(self, audio_data):
        """Abre a janela de auditoria detalhada ao clicar no ícone vocal (v1.3.1)."""
        logging.debug(f"Abrindo Detalhes Vocal: ID {audio_data.get('id')}")
        dialog = VocalDetailDialog(audio_data, self)
        dialog.exec()
            
    def _plotar_pins_audio(self, resultados):
        """Extrai coordenadas das vocalizações e plota no mapa (v0.4.3)."""
        if not resultados or not self.map_principal:
            return
            
        audio_markers = []
        for i, audio in enumerate(resultados):
            if audio.get('lat') is not None and audio.get('lon') is not None:
                tipo = audio.get('tipo_canto')
                ranking = i + 1
                title = f"#{ranking} {tipo} - {audio.get('autor', 'Gravador')}" if tipo else f"#{ranking} Gravação de {audio.get('autor', 'Autor')}"
                audio_markers.append({
                     'lat': audio['lat'],
                     'lon': audio['lon'],
                     'title': title,
                     'id': audio.get('id', audio.get('url', '')),
                     'ranking': ranking,
                     'tipo_canto': tipo,
                     'autor': audio.get('autor'),
                     'distancia_km': audio.get('distancia_km')
                })
        
        if audio_markers:
            sci = self._obter_sciname_atual()
            lat = self.lat_atual
            lon = self.lon_atual
            add_main_marker = True
            
            if lat is None or lon is None:
                lat = -15.7801
                lon = -47.9292
                add_main_marker = False
                current_zoom = 4
            else:
                current_zoom = 6
                
            self.map_principal.update_map(lat, lon, zoom=current_zoom, add_marker=add_main_marker, scientific_name=sci, audio_markers=audio_markers)

    def _registrar_audio_session(self, audio):
        if not audio or not hasattr(self, 'session_logger'):
             return
             
        dados_etapa_4 = {
            "audio_url": audio.get('url', ''),
            "audio_id": audio.get('id', ''),
            "audio_autor": audio.get('autor', 'Desconhecido'),
            "audio_licenca": audio.get('licenca', 'CC BY-NC'),
            "audio_tipo": audio.get('tipo_canto', ''),
            "audio_qualidade": audio.get('q', ''),
            "audio_lat": audio.get('lat'),
            "audio_lon": audio.get('lon'),
            "audio_distancia_km": audio.get('distancia'),
            "audio_link_web": audio.get('link_web', ''),
            "audio_source": audio.get('fonte', 'iNaturalist'),
            "audio_data_gravacao": audio.get('data', 'Desconhecida'),
            "audio_comentarios": audio.get('comentarios', '')
        }
        self.session_logger.atualizar_ultimo_registro(dados_etapa_4)

    def _ao_erro_audio(self):
        self.lbl_audio_placeholder.setText("<i>Nenhuma gravação encontrada.</i>")
        self.lbl_audio_placeholder.setVisible(True)

    def _atualizar_geo_info(self, lat, lon):
        """Notifica o Orchestrator para iniciar worker de detalhes geo."""
        if not hasattr(self, 'lbl_geo_details'):
             return

        StyleManager.definir_texto(self.lbl_geo_details, "🔄 Analisando local e bioma...")
        self.lbl_geo_details.setVisible(True)
        
        self._limpar_painel_audio()

        if self.orchestrator:
             self.orchestrator.reprocessar_localizacao(lat, lon)

    def _ao_clicar_pin_audio(self, audio_id):
        """Lida com o clique no pin de áudio do mapa (v1.2.5)."""
        if not hasattr(self, 'active_audio_players'):
            return
            
        for player in self.active_audio_players:
            if hasattr(player, 'audio_data'):
                p_id = str(player.audio_data.get('id', '')).strip()
                t_id = str(audio_id).strip()
                
                if p_id == t_id:
                    if hasattr(player, 'on_click_callback') and player.on_click_callback:
                        if hasattr(player, 'btn_icon'):
                            player.btn_icon.animateClick()
                    
                    if hasattr(player, 'highlight'):
                        player.highlight()
                    self._mostrar_widget(player)
                    break
        
    def _ao_concluir_geo_analise(self, details):
        self.last_geo_data = details
        self.lat_atual = details.get('lat')
        self.lon_atual = details.get('lon')
        
        self._atualizar_card_geografico()
        self._registrar_dados_geo_iucn()
        
    def _ao_concluir_iucn(self, results):
        self.last_iucn_data = results
        self._registrar_dados_geo_iucn()
        self._atualizar_card_conservacao()

    def _ao_concluir_conservacao_nacional(self, results):
        self.last_conservation_data = results
        self._registrar_dados_geo_iucn()
        self._atualizar_card_conservacao()
        self._atualizar_card_geografico()

    def _atualizar_card_geografico(self):
        """Formata o lbl_geo_details com endereço, bioma e endemismo (v1.6.19)."""
        if not hasattr(self, 'lbl_geo_details'): return
        
        details = getattr(self, 'last_geo_data', {})
        cons_data = getattr(self, 'last_conservation_data', {})
        
        lat = details.get('lat')
        lon = details.get('lon')
        lat_str = f"{lat:.5f}" if isinstance(lat, (float, int)) else "?"
        lon_str = f"{lon:.5f}" if isinstance(lon, (float, int)) else "?"
        
        endemismo = cons_data.get("endemismo")
        if endemismo is None:
            endemismo_str = '<span style="color: var(--texto_suave);">Consultando...</span>'
        else:
            ocorrencia = cons_data.get("ocorrencia_brasil")
            # Ex.: "Não (Nativa)", "Não (Introduzida)"; "Sim" já significa endêmica
            endemismo_str = f"{endemismo} ({ocorrencia})" if endemismo == "Não" and ocorrencia else f"{endemismo}"

        texto_html = f"""
        <div style="line-height: 150%;">
        <b>Coordenadas:</b> Lat {lat_str}, Long {lon_str}<br>
        <b>País:</b> {details.get('pais', '-')}<br>
        <b>Estado:</b> {details.get('estado', '-')}<br>
        <b>Município:</b> {details.get('municipio', '-')}<br>
        <b>Bioma:</b> {details.get('bioma', '-')}<br>
        <b>Endêmica do Brasil:</b> {endemismo_str}
        </div>
        """
        
        StyleManager.definir_texto(self.lbl_geo_details, texto_html)
        self.lbl_geo_details.setVisible(True)
        self._set_placeholder_style(self.lbl_geo_details, active=False)
        self.lbl_geo_details.setTextInteractionFlags(Qt.TextSelectableByMouse)

    def _atualizar_card_conservacao(self):
        """Formata o lbl_conservacao_texto com IUCN, ICMBio e CITES (v1.6.5)."""
        if not hasattr(self, 'lbl_conservacao_texto'): return

        from modules.step3_geography.conservation_worker import NationalConservationWorker

        iucn_data = getattr(self, 'last_iucn_data', {})
        cons_data = getattr(self, 'last_conservation_data', {})

        iucn_raw = iucn_data.get("iucn_status", "Não Avaliado")
        iucn_ext = NationalConservationWorker.traduzir_iucn(iucn_raw)
        
        icmbio = cons_data.get("status_icmbio", "Consultando...")
        cites = cons_data.get("status_cites", "Consultando...")

        # Outras avaliações do iNaturalist (listas estaduais e de outros países)
        outras = cons_data.get("outras_avaliacoes") or []
        linhas_outras = ""
        for item in outras[:5]:
            lugar = item["lugar"]
            if item.get("url", "").startswith("http"):
                lugar = f'<a href="{item["url"]}" style="color: var(--link); text-decoration:none;">{lugar}</a>'
            destaque = " ★" if item.get("estado_da_foto") else ""
            linhas_outras += f"&nbsp;&nbsp;• {lugar}{destaque}: {item['categoria']}<br>"
        if len(outras) > 5:
            linhas_outras += f"&nbsp;&nbsp;<i>e mais {len(outras) - 5} lista(s)</i><br>"
        bloco_outras = (f"<b>Outras avaliações (iNaturalist):</b><br>{linhas_outras}" if outras else "")

        texto_html = f"""
        <div style="line-height: 140%;">
        <b>IUCN (Global):</b> {iucn_ext}<br>
        <b>Brasil (ICMBio/MMA 148/2022):</b> {icmbio}<br>
        <b>CITES:</b> {cites}<br>
        {bloco_outras}
        </div>
        """
        StyleManager.definir_texto(self.lbl_conservacao_texto, texto_html)
        self.lbl_conservacao_texto.setWordWrap(True)
        self.lbl_conservacao_texto.setOpenExternalLinks(True)
        self._set_placeholder_style(self.lbl_conservacao_texto, active=False)
        self.lbl_conservacao_texto.setVisible(True)

    def _ao_concluir_ebird(self, results):
        if hasattr(self, 'session_logger'):
            ordem_atual = self.dados_identificacao_atual.get("ordem")
            familia_atual = self.dados_identificacao_atual.get("familia")
            
            ordem_final = results.get("ordem") if (results.get("ordem") and results.get("ordem") != "Desconhecida") else ordem_atual
            familia_final = results.get("familia") if (results.get("familia") and results.get("familia") != "Desconhecida") else familia_atual

            link_ebird_final = results.get("link_ebird")
            if not link_ebird_final or "ebird.org" not in link_ebird_final:
                 link_ebird_final = self.dados_identificacao_atual.get("link_ebird", "")

            nome_en_atual = self.dados_identificacao_atual.get("nome_ingles", "")
            nome_en_final = results.get("nome_ingles") if results.get("nome_ingles") else nome_en_atual

            self.session_logger.atualizar_ultimo_registro({
                "nome_ingles": nome_en_final,
                "classe": results.get("classe", "Aves"),
                "ordem": ordem_final or "Desconhecida",
                "familia": familia_final or "Desconhecida",
                "ebird_code": results.get("ebird_code", ""),
                "raridade_regional": results.get("raridade_regional", ""),
                "link_ebird": link_ebird_final
            })
            
            if not self.dados_identificacao_atual:
                self.dados_identificacao_atual = {}
            self.dados_identificacao_atual["link_ebird"] = link_ebird_final

        # Nome popular do iNaturalist, caso o WikiAves já tenha falhado
        nc = results.get("nome_comum")
        if nc and "Não encontrado" in self.lbl_nome_comum.text():
            StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", nc))

        # Nome em inglês da taxonomia eBird, caso o WikiAves ainda não tenha preenchido
        ni = results.get("nome_ingles")
        if ni and ni != "Desconhecido" and self.PLACEHOLDER_TEXT in self.lbl_nome_ingles.text():
            StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", ni))

        if hasattr(self, 'lbl_taxonomia_texto'):
            ordem_vis = results.get('ordem') if (results.get('ordem') and results.get('ordem') != "Desconhecida") else self.dados_identificacao_atual.get("ordem")
            familia_vis = results.get('familia') if (results.get('familia') and results.get('familia') != "Desconhecida") else self.dados_identificacao_atual.get("familia")

            self._atualizar_card_taxonomia(
                classe=results.get('classe', 'Aves'),
                ordem=ordem_vis,
                familia=familia_vis
            )
            
    def _atualizar_card_taxonomia(self, classe="Aves", ordem=None, familia=None):
        """Helper para centralizar a atualização visual do card de taxonomia."""
        if not hasattr(self, 'lbl_taxonomia_texto'): return
        
        from modules.step1_identity.hierarquia import rank_por_nome
        nome_ci = self.dados_identificacao_atual.get("nome_cientifico", "")
        rank = rank_por_nome(nome_ci) if nome_ci else "especie"
        if nome_ci and rank == "especie":
            genero = nome_ci.split(" ")[0]
        elif nome_ci and rank == "genero":
            genero = f"{nome_ci} (espécie indeterminada)"
        else:
            genero = "-"
        
        texto_tax = f"""
        <div style="line-height: 150%;">
        <b>Classe:</b> {classe}<br>
        <b>Ordem:</b> {ordem or '-'}<br>
        <b>Família:</b> {familia or '-'}<br>
        <b>Gênero:</b> {genero}
        </div>
        """
        StyleManager.definir_texto(self.lbl_taxonomia_texto, texto_tax)
        self._set_placeholder_style(self.lbl_taxonomia_texto, active=False)
        self.lbl_taxonomia_texto.setVisible(True)
        self.lbl_taxonomia_texto.setTextInteractionFlags(Qt.TextSelectableByMouse)

    def _registrar_dados_geo_iucn(self):
        """Consolida e registra metadados de geografia e conservação na sessão atual (v0.8.8)."""
        geo = getattr(self, 'last_geo_data', {})
        iucn = getattr(self, 'last_iucn_data', {})
        cons = getattr(self, 'last_conservation_data', {})
        
        # Só os valores que as etapas já trouxeram. Antes, valores padrão ("Brasil", "-",
        # "Não Avaliado"...) sobrescreviam dados reais quando uma etapa terminava antes da outra,
        # e o endemismo era lido de um campo inexistente (sempre "Não").
        dados_consolidados = {
            "latitude": self.lat_atual,
            "longitude": self.lon_atual,
            "pais": geo.get("pais"),
            "estado": geo.get("estado"),
            "municipio": geo.get("municipio"),
            "bioma": geo.get("bioma"),
            "endemismo": cons.get("endemismo"),
            "ocorrencia_brasil": cons.get("ocorrencia_brasil"),
            "iucn_status": iucn.get("iucn_status"),
            "status_icmbio": cons.get("status_icmbio"),
            "categoria_icmbio": cons.get("categoria_icmbio"),
            "status_cites": cons.get("status_cites"),
            "classe": "Aves"
        }
        dados_consolidados = {k: v for k, v in dados_consolidados.items() if v is not None}
        
        if hasattr(self, 'session_logger'):
             self.session_logger.atualizar_ultimo_registro(dados_consolidados)

    def _confirmar_recomeco(self):
        """Pergunta antes de descartar uma identificação não gravada (revisão de 09/12/2026)."""
        if not self.estado.tem_trabalho_nao_gravado():
            return True
        dialogo = DialogoAviso("Recomeçar?",
                               "A identificação desta foto ainda não foi gravada e será descartada. "
                               "Recomeçar mesmo assim?", self, tipo="pergunta")
        return dialogo.exec() == QDialog.Accepted

    def _ao_clicar_recomecar(self):
        if self._confirmar_recomeco():
            self._resetar_interface(manter_imagem=False)

    def _ao_clicar_nova_identificacao(self):
        """Dispara um reset completo antes de abrir o seletor (v0.8.10)."""
        if not self._confirmar_recomeco():
            return
        self._resetar_interface(manter_imagem=False)
        self._abrir_seletor_arquivo()

    def _abrir_seletor_arquivo(self):
        if not self._confirmar_recomeco():
            return
        self.activateWindow()
        self.raise_()
        
        settings = QSettings("iBirder", "App")
        last_folder = settings.value("last_folder", "")
        
        path, _ = QFileDialog.getOpenFileName(
            self, "Nova identificação", last_folder, "Imagens (*.png *.jpg *.jpeg)"
        )
        if path:
            self._carregar_imagem(path)

    def _limpar_painel_audio(self):
        """Para e remove todos os players de áudio da interface (v0.5.1)."""
        if hasattr(self, 'active_audio_players'):
            for player in self.active_audio_players:
                try:
                    if hasattr(player, 'stop'): player.stop()
                    player.setParent(None)
                    player.deleteLater()
                except RuntimeError: pass  # objeto C++ já destruído
            self.active_audio_players = []
        
        if hasattr(self, 'lbl_audio_placeholder'):
            layout = self.lbl_audio_placeholder.parentWidget().layout()
            if layout:
                for i in reversed(range(layout.count())):
                    item = layout.itemAt(i)
                    widget = item.widget()
                    if widget and widget not in [self.lbl_audio_placeholder, self.lbl_vocal_title, getattr(self, 'vocal_details_container', None)]:
                        widget.setParent(None)
                        widget.deleteLater()

            self.lbl_audio_placeholder.setText(self.PLACEHOLDER_TEXT)
            self.lbl_audio_placeholder.setProperty("class", "lbl-placeholder")
            self.lbl_audio_placeholder.setVisible(True)
        
        if hasattr(self, 'vocal_details_container'):
            self.vocal_details_container.setVisible(True)

    def _resetar_interface(self, manter_imagem=False):
        if hasattr(self, 'orchestrator'):
            self.orchestrator.reset()

        if hasattr(self, 'session_logger'):
            self.session_logger.reset()

        self.estado.limpar(manter_foto=manter_imagem)
        self._limpar_painel_audio()
        
        if not manter_imagem:
            self.caminho_imagem_atual = None
            self.lat_atual = None
            self.lon_atual = None
            self.card_user.set_image_path(None)
            self.card_user.set_placeholder("Arraste e solte uma foto aqui\n\nou clique para selecionar")

        self.dados_identificacao_atual = {}
        self.last_iucn_data = {}
        self.last_conservation_data = {}
        self.especie_em_processamento = None # Adicionado v0.9.6 - Blindagem de Reset
        
        self.card_ref.set_image_path(None)
        self.card_ref.set_placeholder("Aguardando identificação....")
        self.card_ref.set_overlay_text(None)
        
        self.btn_fonte.setEnabled(False)
        self.btn_wiki.setEnabled(False)
        self.btn_google.setEnabled(False)
        self.btn_ebird.setEnabled(False)
        self.btn_gravar_exif.setEnabled(False)
        self.btn_publicar_inat.setEnabled(False)
        self.btn_publicar_stamps.setEnabled(False)
        self.btn_wiki.setVisible(True)
        self.btn_google.setVisible(True)
        self.btn_ebird.setVisible(True)
        
        self.input_especie.clear()
        self.input_especie.setProperty("class", "container-borda-cinza")
        self.input_especie.style().unpolish(self.input_especie)
        self.input_especie.style().polish(self.input_especie)
        
        StyleManager.definir_texto(self.lbl_nome_comum, self._format_nome_ave("Nome comum:", "Aguardando identificação....", is_placeholder=True))
        StyleManager.definir_texto(self.lbl_nome_ingles, self._format_nome_ave("Nome em inglês:", "Aguardando identificação....", is_placeholder=True))
        
        # Reset de Confiança e Candidatos (v0.8.7)
        StyleManager.definir_texto(self.lbl_certeza, "")
        self.lbl_certeza.setVisible(False)
        StyleManager.definir_texto(self.lbl_candidatos, "")
        self.lbl_candidatos.setVisible(False)
        self._limpar_candidatos()
        
        self.txt_etimologia.clear()
        self.txt_etimologia.setPlaceholderText(self.PLACEHOLDER_TEXT)
        self.lbl_titulo_etimologia.setVisible(True)
        self.txt_etimologia.setVisible(True)
        
        if hasattr(self, 'frame_etimologia'):
            self.frame_etimologia.setVisible(False)
            self.lbl_etimologia_texto.setText("Carregando...")

        if hasattr(self, 'lbl_taxonomia_texto'):
            StyleManager.definir_texto(self.lbl_taxonomia_texto, self.PLACEHOLDER_TEXT)
            self._set_placeholder_style(self.lbl_taxonomia_texto, active=True)
            self.lbl_taxonomia_texto.setVisible(True)
        
        StyleManager.definir_texto(self.lbl_geo_details, self.PLACEHOLDER_TEXT)
        self._set_placeholder_style(self.lbl_geo_details, active=True)
        self.lbl_geo_details.setVisible(True)
        
        if hasattr(self, 'lbl_conservacao_texto'):
            StyleManager.definir_texto(self.lbl_conservacao_texto, self.PLACEHOLDER_TEXT)
            self._set_placeholder_style(self.lbl_conservacao_texto, active=True)
            self.lbl_conservacao_texto.setVisible(True)
            
        self.txt_descricao.clear()
        self.txt_descricao.setPlaceholderText(self.PLACEHOLDER_TEXT)
        
        if self.map_principal:
             self.map_principal.clear_audio_cache()
             self.map_principal.update_map(-14.2350, -51.9253, zoom=4, force_hide_alert=True)
             
        self.status_bar.showMessage("Pronto para nova identificação")

    def _gravar_metadados_exif(self):
        """Grava os dados consolidados da identificação atual na imagem (v1.8.1)."""
        if not hasattr(self, 'caminho_imagem_atual') or not self.caminho_imagem_atual:
            return
            
        if not hasattr(self, 'session_logger') or not self.session_logger.buffer:
            DialogoAviso("Sem Dados", "Nenhum dado disponível para gravação.", self, tipo="info").exec()
            return

        dados = self.session_logger.buffer[-1]
        
        # Detectar se há GPS original para proteger campos (v0.8.5)
        tem_gps = False
        if self.caminho_imagem_atual:
            from modules.step3_geography.geo_utils import extract_lat_lon
            if extract_lat_lon(self.caminho_imagem_atual):
                tem_gps = True

        # 🔹 Restauração do Diálogo de Configuração (v0.8.4)
        config_dialog = ExifConfigDialog(self, dados, tem_gps_nativo=tem_gps,
                                         caminho_imagem=self.caminho_imagem_atual)
        if config_dialog.exec():
            selecionados = config_dialog.get_selected_fields()
            renomeacao = config_dialog.get_renomeacao()
            
            try:
                # Forçamos o processamento de eventos para garantir estabilidade da UI
                QApplication.processEvents()
                # Fila de fotos: a próxima foto da fila abre sozinha depois de gravar
                avancar_fila = self.painel_fila.avanca_ao_gravar()
                
                manager = EXIFManager()
                foto_identificada = self.caminho_imagem_atual
                if manager.escrever_metadados_completos(self.caminho_imagem_atual, dados, selecionados):
                    mensagem, titulo = "Dados gravados com sucesso na fotografia.", "Sucesso"
                    if renomeacao:
                        texto_nome, ok = self._renomear_foto(renomeacao)
                        mensagem += "\n\n" + texto_nome
                        if not ok:
                            titulo = "Dados gravados (atenção ao nome)"
                    self._guardar_na_memoria_ia(foto_identificada, dados)
                    self._registrar_no_indice(self.caminho_imagem_atual, caminho_anterior=foto_identificada)
                    nome_gravado = Path(self.caminho_imagem_atual).name
                    self.estado.gravada(self.caminho_imagem_atual)
                    if avancar_fila and titulo == "Sucesso":
                        # Sem aviso a cada foto: o painel da fila mostra a foto como gravada
                        logging.info(f"Fila de fotos: {nome_gravado} gravada; abrindo a próxima")
                        return

                    def show_success():
                        DialogoAviso(titulo, mensagem, self).exec()
                    QTimer.singleShot(100, show_success)
            except Exception as e:
                DialogoAviso("Erro", f"Falha na gravação: {e}", self, tipo="erro").exec()

    def _guardar_na_memoria_ia(self, foto_identificada, dados):
        """Foto gravada = espécie confirmada: o embedding vai para a memória da IA (core/memoria_ia.py)."""
        try:
            from core import memoria_ia
            memoria_ia.registrar_gravacao(foto_identificada, self.caminho_imagem_atual, dados)
        except Exception as e:
            # A gravação já deu certo: a memória nunca atrapalha
            logging.error(f"Memória da IA: falha ao guardar a foto gravada: {e}", exc_info=True)

    def _registrar_no_indice(self, caminho, caminho_anterior=None):
        """Registra ou atualiza a foto no índice SQLite local sem interromper o fluxo principal."""
        try:
            from core.indice_fotos import registrar_foto_no_indice
            registrar_foto_no_indice(caminho, caminho_anterior=caminho_anterior)
            if self._dialogo_indice is not None and shiboken6.isValid(self._dialogo_indice) and self._dialogo_indice.isVisible():
                self._dialogo_indice.recarregar()
        except Exception as e:
            logging.error(f"Índice de fotos: falha ao registrar {caminho}: {e}", exc_info=True)

    def _publicar_inaturalist(self):
        """Publica a foto como observação no iNaturalist, depois da conferência do usuário (issue #9)."""
        from core import inat_oauth
        from modules.step6_persistence.registro_ibirder import ler_registro
        from modules.step7_publicacao import inat_publicador
        from ui.dialogs.publicar_inat_dialog import DialogoPublicarInat

        if not self.caminho_imagem_atual or not self.session_logger.buffer:
            DialogoAviso("Sem Dados", "Identifique a ave antes de publicar.", self, tipo="info").exec()
            return
        if self.worker_publicacao and self.worker_publicacao.isRunning():
            self.status_bar.showMessage("Publicação em andamento...", 5000)
            return
        config = carregar_config()
        if not inat_oauth.obter_app_id(config):
            DialogoAviso("Publicação indisponível",
                         "O aplicativo iBirder ainda não foi registrado no iNaturalist, então a publicação "
                         "não está ativa nesta versão. Veja o guia do usuário.", self, tipo="info").exec()
            return
        try:
            inat_publicador.verificar_foto(self.caminho_imagem_atual)
        except inat_publicador.ErroPublicacao as e:
            DialogoAviso("Não é possível publicar", str(e), self, tipo="erro").exec()
            return

        id_anterior = inat_publicador.ler_publicacao(ler_registro(self.caminho_imagem_atual))
        if id_anterior:
            pergunta = DialogoAviso("Foto já publicada",
                                    f"Esta foto já foi publicada no iNaturalist (observação {id_anterior}). "
                                    "Publicar de novo cria uma observação duplicada. Continuar?",
                                    self, tipo="pergunta")
            if not pergunta.exec():
                return

        dados = self.session_logger.buffer[-1]
        nome = dados.get("nome_cientifico") or self.especie_em_processamento
        try:
            taxon_id = inat_publicador.obter_taxon_id(nome)
        except Exception as e:
            logging.error(f"[Publicação] Falha ao consultar o táxon {nome}: {e}")
            taxon_id = None
        if not taxon_id:
            DialogoAviso("Não é possível publicar",
                         f"Não foi possível confirmar {nome} no iNaturalist (sem conexão ou nome diferente).",
                         self, tipo="erro").exec()
            return

        geo_sugerida, motivo = inat_publicador.sugerir_geoprivacidade(nome, taxon_id)
        local = ", ".join(v for v in (dados.get("municipio"), dados.get("estado")) if v)
        resumo = {
            "nome_cientifico": nome,
            "nome_comum": dados.get("nome_comum"),
            "data": inat_publicador.ler_data_foto(self.caminho_imagem_atual),
            "latitude": self.lat_atual,
            "longitude": self.lon_atual,
            "local": local,
            "arquivo": Path(self.caminho_imagem_atual).name,
        }
        dialogo = DialogoPublicarInat(resumo, geo_sugerida, motivo,
                                      config.get("inat_licenca_observacao") or inat_publicador.LICENCA_PADRAO, self)
        if not dialogo.exec():
            return
        try:
            corpo = inat_publicador.montar_observacao(
                taxon_id, nome, resumo["data"], self.lat_atual, self.lon_atual,
                geoprivacidade=dialogo.geoprivacidade(), licenca=dialogo.licenca(), descricao=dialogo.descricao())
        except inat_publicador.ErroPublicacao as e:
            DialogoAviso("Não é possível publicar", str(e), self, tipo="erro").exec()
            return

        from modules.step7_publicacao.publicacao_worker import PublicacaoInatWorker
        self.btn_publicar_inat.setEnabled(False)
        self.worker_publicacao = PublicacaoInatWorker(corpo, self.caminho_imagem_atual, self)
        caminho = self.caminho_imagem_atual
        self.worker_publicacao.progresso.connect(lambda texto: self.status_bar.showMessage(texto))
        self.worker_publicacao.concluido.connect(lambda r: self._ao_publicar_inaturalist(r, caminho))
        self.worker_publicacao.falhou.connect(self._ao_falhar_publicacao)
        self.worker_publicacao.start()

    def _ao_publicar_inaturalist(self, resultado, caminho):
        self.btn_publicar_inat.setEnabled(True)
        registrado = EXIFManager().gravar_publicacao(caminho, "iNaturalist", resultado["id"])
        self._registrar_no_indice(caminho)
        self.status_bar.showMessage(f"Publicado no iNaturalist: observação {resultado['id']}", 10000)
        mensagem = f"Observação {resultado['id']} criada no iNaturalist."
        if not resultado.get("foto_ok"):
            mensagem += " A foto não foi enviada: anexe-a pela página da observação."
        if not registrado:
            mensagem += " O número da observação não pôde ser gravado na foto."
        DialogoAviso("Publicado", mensagem, self, botoes=[
            {"texto": "Fechar"},
            {"texto": "Abrir no site", "destaque": True,
             "funcao": lambda: QDesktopServices.openUrl(QUrl(resultado["url"]))},
        ]).exec()

    def _ao_falhar_publicacao(self, mensagem):
        self.btn_publicar_inat.setEnabled(True)
        self.status_bar.showMessage("Publicação no iNaturalist não concluída.", 8000)
        DialogoAviso("Publicação não concluída", mensagem, self, tipo="erro").exec()

    def _publicar_stamps(self):
        """Publica a foto como figurinha WebP no álbum online iBirder Stamps (proteção inteligente de GPS)."""
        from modules.step7_publicacao import inat_publicador
        from modules.step8_stamps import cloudflare_client as cf
        from modules.step8_stamps import stamps_album
        from modules.step8_stamps.stamps_worker import PublicarStampsWorker
        from ui.dialogs.publicar_stamps_dialog import DialogoConfigurarStamps, DialogoPublicarStamps

        def _stamps_configurado(cfg):
            return bool(
                (cfg.get("cloudflare_api_token") or "").strip()
                and (cfg.get("cloudflare_account_id") or "").strip()
                and (cfg.get("cloudflare_subdomain") or "").strip()
                and (cfg.get("stamps_nome_album") or "").strip()
            )

        if not self.caminho_imagem_atual:
            DialogoAviso("Sem Dados", "Identifique a ave antes de publicar.", self, tipo="info").exec()
            return
        dados_exif = stamps_album.dados_do_registro_exif(self.caminho_imagem_atual)
        dados_sessao = self.session_logger.buffer[-1] if self.session_logger.buffer else {}
        if not dados_sessao and not dados_exif.get("nome_cientifico"):
            DialogoAviso("Sem Dados", "Identifique a ave antes de publicar.", self, tipo="info").exec()
            return
        if self.worker_stamps and self.worker_stamps.isRunning():
            self.status_bar.showMessage("Publicação no iBirder Stamps em andamento...", 5000)
            return
        try:
            inat_publicador.verificar_foto(self.caminho_imagem_atual)
        except inat_publicador.ErroPublicacao as e:
            DialogoAviso("Não é possível publicar", str(e), self, tipo="erro").exec()
            return

        config = carregar_config()
        if not _stamps_configurado(config):
            DialogoConfigurarStamps(self, config=config).exec()
            config = carregar_config()
            if not _stamps_configurado(config):
                return

        dados = dict(dados_exif)
        for chave, valor in dados_sessao.items():
            if valor is not None and valor != "":
                dados[chave] = valor
        lat_atual = getattr(self, "lat_atual", None)
        lon_atual = getattr(self, "lon_atual", None)
        if lat_atual is not None and lon_atual is not None:
            dados.setdefault("latitude", lat_atual)
            dados.setdefault("longitude", lon_atual)

        nome = dados.get("nome_cientifico") or self.especie_em_processamento
        geo_sugerida, motivo = inat_publicador.sugerir_geoprivacidade(nome)
        data_foto = inat_publicador.ler_data_foto(self.caminho_imagem_atual) or dados_exif.get("data_foto")
        resumo = {
            "nome_cientifico": nome,
            "nome_comum": dados.get("nome_comum"),
            "data": data_foto,
            "municipio": dados.get("municipio") or "",
            "estado": dados.get("estado") or "",
            "bioma": dados.get("bioma") or "",
            "arquivo": Path(self.caminho_imagem_atual).name,
        }

        while True:
            ocultar_sugerido = bool(config.get("stamps_ocultar_municipio_ameacadas", True)) and (
                geo_sugerida == "obscured"
            )
            url_album = cf.url_album(
                config.get("stamps_nome_album") or "ibirder-stamps",
                config.get("cloudflare_subdomain") or "",
            )
            dialogo = DialogoPublicarStamps(
                resumo,
                url_album=url_album,
                ocultar_sugerido=ocultar_sugerido,
                motivo_sugestao=motivo,
                parent=self,
            )
            if dialogo.exec():
                break
            if dialogo.pediu_configurar():
                DialogoConfigurarStamps(self, config=config).exec()
                config = carregar_config()
                if not _stamps_configurado(config):
                    return
                continue
            return

        caminho = self.caminho_imagem_atual
        self.btn_publicar_stamps.setEnabled(False)
        self.worker_stamps = PublicarStampsWorker(
            caminho,
            dados,
            nota=dialogo.nota(),
            ocultar_municipio=dialogo.ocultar_municipio(),
            data_foto=resumo["data"],
            usar_como_capa=getattr(dialogo, "usar_como_capa", lambda: False)(),
            favorita=getattr(dialogo, "favorita", lambda: False)(),
            parent=self,
        )
        self.worker_stamps.progresso.connect(lambda texto: self.status_bar.showMessage(texto))
        self.worker_stamps.concluido.connect(lambda r: self._ao_publicar_stamps(r, caminho))
        self.worker_stamps.falhou.connect(self._ao_falhar_stamps)
        self.worker_stamps.start()

    def _ao_publicar_stamps(self, resultado, caminho):
        self.btn_publicar_stamps.setEnabled(True)
        registrado = EXIFManager().gravar_publicacao(caminho, "iBirderStamps", resultado["foto_id"])
        numero = int(resultado.get("numero") or 0)
        self.status_bar.showMessage(f"Publicado no iBirder Stamps: figurinha #{numero:03d}", 10000)
        mensagem = f"Figurinha #{numero:03d} publicada no seu álbum iBirder Stamps."
        if not registrado:
            mensagem += " O registro da publicação não pôde ser gravado na foto."
        DialogoAviso("Publicado no iBirder Stamps", mensagem, self, botoes=[
            {"texto": "Fechar"},
            {"texto": "Abrir álbum", "destaque": True,
             "funcao": lambda: QDesktopServices.openUrl(QUrl(resultado["url"]))},
        ]).exec()

    def _ao_falhar_stamps(self, mensagem):
        self.btn_publicar_stamps.setEnabled(True)
        self.status_bar.showMessage("Publicação no iBirder Stamps não concluída.", 8000)
        DialogoAviso("Publicação não concluída", mensagem, self, tipo="erro").exec()

    def _renomear_foto(self, renomeacao):
        """
        Renomeia a foto depois da gravação (os dados já estão salvos mesmo se falhar).
        Retorna (mensagem, sucesso).
        """
        from core import nome_arquivo
        from modules.step6_persistence.registro_ibirder import ler_registro
        antigo = Path(self.caminho_imagem_atual)

        # Só renomeia se o nome original estiver confirmado na foto (lido de volta do arquivo)
        registro = ler_registro(antigo)
        if not registro or not registro.get("nome_original"):
            logging.error(f"Nome original não confirmado em {antigo.name}; renomeação cancelada")
            return ("O arquivo não foi renomeado: não foi possível confirmar o nome original "
                    "gravado na foto. Os dados foram gravados normalmente."), False

        # RAW renomeado junto: o nome original vai para o .xmp que o acompanha (criado se preciso)
        irmaos = list(renomeacao["irmaos"])
        manager = EXIFManager()
        for raw in [f for f in irmaos if f.suffix.lower() in nome_arquivo.EXTENSOES_RAW]:
            resultado = manager.gravar_nome_original_sidecar(raw)
            if resultado is None:
                return (f"O arquivo não foi renomeado: não foi possível gravar o nome original de "
                        f"{raw.name} no arquivo .xmp. Os dados da foto foram gravados normalmente."), False
            sidecar, _ = resultado
            if sidecar not in irmaos:
                irmaos.append(sidecar)

        try:
            novo, feitos, falhas = nome_arquivo.renomear(antigo, renomeacao["base"], irmaos)
        except OSError as e:
            logging.error(f"Falha ao renomear {antigo.name}: {e}")
            return (f"Não foi possível renomear o arquivo ({e.strerror or e}). Os dados foram gravados; "
                    "feche a foto em outros programas e tente de novo."), False
        if not feitos:
            return f"O arquivo já se chama {novo.name}.", True

        self.caminho_imagem_atual = str(novo)
        self.card_user.image_path = str(novo)
        self.status_bar.showMessage(f"Arquivo renomeado: {antigo.name} → {novo.name}", 10000)
        texto = f"Arquivo renomeado para {novo.name}."
        if len(feitos) > 1:
            texto += " Também renomeados: " + ", ".join(n.name for _, n in feitos[1:]) + "."
        if falhas:
            texto += " Não foi possível renomear: " + "; ".join(falhas) + "."
        return texto, not falhas


    def closeEvent(self, event):
        # Aguarda (com limite) as threads em execução para não fechar com a thread ativa
        if hasattr(self, 'orchestrator'):
            self.orchestrator.encerrar()
        if hasattr(self, 'painel_fila'):
            self.painel_fila.encerrar()
        if hasattr(self, 'painel_cartoes'):
            self.painel_cartoes.encerrar()
        if getattr(self, "worker_publicacao", None) and self.worker_publicacao.isRunning():
            self.worker_publicacao.wait(3000)  # envio em andamento: espera um pouco antes de fechar
        if getattr(self, "worker_stamps", None) and self.worker_stamps.isRunning():
            self.worker_stamps.wait(3000)
        if hasattr(self, 'session_logger'):
            self.session_logger.flush()
            self.session_logger.limpar_sessao()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = JanelaPrincipal()
    window.show()
    sys.exit(app.exec())
