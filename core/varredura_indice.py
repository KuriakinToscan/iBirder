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

"""
Varredura incremental de pastas para descobrir fotos processadas pelo iBirder
e atualizar o índice SQLite local.

- 100% local (apenas leitura de metadados via Pillow; zero requisições de rede).
- Ignora pastas ocultas/de sistema e não segue links simbólicos/junções (evita ciclos).
- Incremental por padrão: arquivos com mesmo tamanho e mtime já indexados não são relidos.
- Suporta cancelamento gracioso via threading.Event.
"""

from dataclasses import dataclass, field
import logging
import os
from pathlib import Path
import stat

from core.indice_fotos import normalizar_caminho
from core.leitor_exif import ler_metadados_completos

EXTENSOES_INDICE = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp")
_PASTAS_SISTEMA = {"$recycle.bin", "system volume information", "recycler", "__pycache__"}
_TAMANHO_LOTE = 40

# Atributos de arquivo do Windows (oculto / sistema)
_ATTR_HIDDEN = getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 0x2)
_ATTR_SYSTEM = getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 0x4)
_ATTR_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


@dataclass
class ResultadoVarredura:
    pastas_varridas: int = 0
    arquivos_avaliados: int = 0
    processadas_encontradas: int = 0
    novas_ou_atualizadas: int = 0
    movidas_atualizadas: int = 0
    sem_alteracao: int = 0
    nao_processadas: int = 0
    marcadas_ausentes: int = 0
    erros_leitura: int = 0
    pastas_inacessiveis: list = field(default_factory=list)
    cancelada: bool = False


def _pasta_ignorada(entry):
    nome = entry.name
    if nome.startswith(".") or nome.lower() in _PASTAS_SISTEMA:
        return True
    try:
        if entry.is_symlink():
            return True
        st = entry.stat(follow_symlinks=False)
        attrs = getattr(st, "st_file_attributes", 0)
        if attrs & (_ATTR_HIDDEN | _ATTR_SYSTEM | _ATTR_REPARSE):
            return True
    except OSError:
        return True
    return False


def _listar_arquivos_pasta(pasta, incluir_subpastas, inacessiveis, cancelar=None):
    """Gera (Path, stat_result) dos arquivos de imagem na pasta, sem seguir symlinks."""
    pilha = [Path(pasta)]
    while pilha:
        if cancelar is not None and cancelar.is_set():
            return
        atual = pilha.pop()
        try:
            with os.scandir(atual) as it:
                entradas = sorted(it, key=lambda e: e.name.lower())
        except OSError as e:
            logging.warning(f"Varredura do índice: pasta inacessível {atual}: {e}")
            inacessiveis.append((str(atual), str(e)))
            continue

        subpastas = []
        for entry in entradas:
            if cancelar is not None and cancelar.is_set():
                return
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if incluir_subpastas and not _pasta_ignorada(entry):
                        subpastas.append(Path(entry.path))
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
                if Path(entry.name).suffix.lower() not in EXTENSOES_INDICE:
                    continue
                st = entry.stat(follow_symlinks=False)
                yield Path(entry.path), st
            except OSError:
                continue

        # Empilha em ordem reversa para manter ordem alfabética natural
        for sub in reversed(subpastas):
            pilha.append(sub)


def varrer_pastas(
    indice,
    pastas,
    incluir_subpastas=True,
    forcar_releitura=False,
    ao_progresso=None,
    cancelar=None,
):
    """
    Varre uma ou mais pastas, detecta fotos processadas pelo iBirder e atualiza o índice.

    `pastas` pode conter caminhos (str/Path) ou dicts {"caminho": ..., "incluir_subpastas": bool}.
    `ao_progresso(resultado, caminho_atual)` é chamado periodicamente para feedback na UI.
    """
    indice.inicializar()
    resultado = ResultadoVarredura()

    alvos = []
    for item in pastas:
        if isinstance(item, dict):
            alvos.append((Path(item["caminho"]), bool(item.get("incluir_subpastas", incluir_subpastas))))
        else:
            alvos.append((Path(item), bool(incluir_subpastas)))

    def _gravar_lote(lote):
        if not lote:
            return
        resumo = indice.upsert_lote(lote)
        resultado.novas_ou_atualizadas += resumo["novas"] + resumo["atualizadas"]
        resultado.movidas_atualizadas += resumo["movidas"]
        lote.clear()

    pastas_concluidas = []

    for pasta_raiz, recursivo in alvos:
        if cancelar is not None and cancelar.is_set():
            resultado.cancelada = True
            break

        if not pasta_raiz.exists() or not pasta_raiz.is_dir():
            resultado.pastas_inacessiveis.append((str(pasta_raiz), "Pasta não encontrada"))
            continue

        pasta_norm = normalizar_caminho(pasta_raiz)
        assinaturas = indice.obter_assinaturas_pasta(pasta_norm, incluir_subpastas=recursivo)
        caminhos_presentes = set()
        reativar_presentes = []
        lote = []
        processadas_na_pasta = 0
        cancelou_nesta_pasta = False

        for arquivo, st in _listar_arquivos_pasta(pasta_raiz, recursivo, resultado.pastas_inacessiveis, cancelar):
            if cancelar is not None and cancelar.is_set():
                resultado.cancelada = True
                cancelou_nesta_pasta = True
                break

            resultado.arquivos_avaliados += 1
            caminho_norm = normalizar_caminho(arquivo)

            assinatura = assinaturas.get(caminho_norm)
            if not forcar_releitura and assinatura is not None:
                tam_ant, mtime_ant, estava_ausente = assinatura
                if tam_ant == st.st_size and mtime_ant == st.st_mtime_ns:
                    caminhos_presentes.add(caminho_norm)
                    if estava_ausente:
                        reativar_presentes.append(caminho_norm)
                    resultado.sem_alteracao += 1
                    resultado.processadas_encontradas += 1
                    processadas_na_pasta += 1
                    if ao_progresso and resultado.arquivos_avaliados % 10 == 0:
                        ao_progresso(resultado, caminho_norm)
                    continue

            meta = ler_metadados_completos(arquivo, apenas_processadas=True)
            if meta is None:
                # Pode ser foto ainda não processada ou arquivo ilegível
                resultado.nao_processadas += 1
            else:
                caminhos_presentes.add(meta["caminho"])
                lote.append(meta)
                resultado.processadas_encontradas += 1
                processadas_na_pasta += 1

            if len(lote) >= _TAMANHO_LOTE:
                _gravar_lote(lote)

            if ao_progresso and (resultado.arquivos_avaliados % 5 == 0 or meta is not None):
                ao_progresso(resultado, caminho_norm)

        _gravar_lote(lote)
        if reativar_presentes:
            indice.marcar_presentes(reativar_presentes)

        if not cancelou_nesta_pasta:
            resultado.pastas_varridas += 1
            pastas_concluidas.append((pasta_norm, recursivo, caminhos_presentes, processadas_na_pasta))

        if ao_progresso:
            ao_progresso(resultado, pasta_norm)

    # Reconciliação de ausentes só depois que todas as pastas foram varridas: fotos movidas
    # entre pastas do mesmo lote já tiveram o caminho atualizado no banco e não contam como ausentes.
    for pasta_norm, recursivo, caminhos_presentes, processadas_na_pasta in pastas_concluidas:
        ausentes = indice.marcar_ausentes_na_pasta(pasta_norm, caminhos_presentes, incluir_subpastas=recursivo)
        resultado.marcadas_ausentes += ausentes
        indice.atualizar_pasta_varredura(pasta_norm, processadas_na_pasta)

    return resultado
