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

"""Janela de Ajuda (Guia do usuário) no visual v2.0."""

from __future__ import annotations

import html
import re
import unicodedata
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.config import APP_VERSION
from core.paths import APP_DIR
from core.style_manager import StyleManager

URL_REPOSITORIO = "https://github.com/KuriakinToscan/iBirder"

SECOES_MANUAL = (
    ("inicio", "Início rápido", "Documentação"),
    ("identificacao", "Identificação e layouts", "Documentação"),
    ("ficha", "Ficha, mapa e sons", "Documentação"),
    ("gravar", "Gravar e índice de fotos", "Documentação"),
    ("stamps", "iBirder Stamps", "Documentação"),
    ("nuvem", "Nuvem (chaves)", "Referência"),
    ("atalhos", "Atalhos de teclado", "Referência"),
    ("privacidade", "Privacidade e problemas", "Referência"),
)

_MAPA_TITULO_SECAO = {
    "início rápido": "inicio",
    "identificação e layouts": "identificacao",
    "ficha, mapa e sons": "ficha",
    "gravar e índice de fotos": "gravar",
    "ibirder stamps": "stamps",
    "nuvem (chaves)": "nuvem",
    "atalhos de teclado": "atalhos",
    "privacidade e problemas": "privacidade",
}

QSS_MANUAL = """
    QDialog#dialogo_manual {
        background-color: var(--fundo);
    }
    QFrame#manual_topo {
        background-color: var(--superficie);
        border-bottom: 1px solid var(--borda);
    }
    QLabel#manual_badge_versao {
        font-size: 12px;
        font-weight: 600;
        color: var(--texto_secundario);
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda);
        border-radius: 10px;
        padding: 2px 8px;
    }
    QLabel#manual_titulo_topo {
        font-size: 15px;
        font-weight: 700;
        color: var(--texto);
        border: none;
    }
    QFrame#manual_divisor_topo {
        background-color: var(--borda);
        border: none;
    }
    QLineEdit#manual_busca {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_controle);
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 13px;
        color: var(--texto);
    }
    QLineEdit#manual_busca:focus {
        border: 1px solid var(--foco);
        background-color: var(--fundo);
    }
    QFrame#manual_sidebar {
        background-color: var(--superficie);
        border-right: 1px solid var(--borda);
    }
    QLabel#manual_nav_rotulo {
        font-size: 12px;
        font-weight: 700;
        color: var(--texto_suave);
        padding: 6px 10px 2px 10px;
        border: none;
    }
    QPushButton#manual_nav_item {
        background-color: transparent;
        border: none;
        border-left: 3px solid transparent;
        border-radius: 8px;
        color: var(--texto_secundario);
        font-size: 13px;
        font-weight: 500;
        padding: 8px 12px;
        text-align: left;
    }
    QPushButton#manual_nav_item:hover {
        background-color: var(--superficie_alt);
        color: var(--texto);
    }
    QPushButton#manual_nav_item[ativo="true"] {
        background-color: var(--selecao);
        border-left: 3px solid var(--destaque);
        color: var(--texto);
        font-weight: 600;
    }
    QFrame#manual_nav_sep {
        background-color: var(--borda_suave);
        border: none;
    }
    QFrame#manual_nota_offline {
        background-color: var(--superficie_alt);
        border: 1px solid var(--borda_suave);
        border-radius: 10px;
    }
    QLabel#manual_nota_offline_titulo {
        font-size: 12px;
        font-weight: 700;
        color: var(--texto);
        border: none;
    }
    QLabel#manual_nota_offline_texto {
        font-size: 12px;
        color: var(--texto_secundario);
        border: none;
    }
    QFrame#manual_barra_busca {
        background-color: var(--selecao);
        border: 1px solid var(--destaque);
        border-radius: 8px;
    }
    QLabel#manual_texto_busca {
        font-size: 13px;
        color: var(--texto);
        border: none;
    }
    QTextBrowser#manual_browser {
        background-color: var(--fundo);
        border: none;
        padding: 18px 28px;
        font-size: 14px;
        color: var(--texto_secundario);
    }
    QFrame#manual_rodape {
        background-color: var(--superficie);
        border-top: 1px solid var(--borda);
    }
    QPushButton#manual_btn_ghost {
        background-color: transparent;
        border: 1px solid var(--borda_controle);
        border-radius: 8px;
        color: var(--texto);
        font-size: 12px;
        font-weight: 500;
        padding: 6px 11px;
    }
    QPushButton#manual_btn_ghost:hover {
        background-color: var(--superficie_alt);
    }
    QLabel#manual_creditos {
        font-size: 12px;
        color: var(--texto_suave);
        border: none;
    }
"""


def _normalizar_busca(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(c) != "Mn"
    )
    return sem_acento


def _extrair_secoes_markdown(md: str) -> list[tuple[str, str, str]]:
    """Separa o markdown do guia em [(id_secao, titulo, corpo_md), ...]."""
    secoes: list[tuple[str, str, str]] = []
    atual_id = ""
    atual_titulo = ""
    linhas_atual: list[str] = []

    def _fechar():
        if atual_titulo:
            secoes.append((atual_id, atual_titulo, "\n".join(linhas_atual).strip()))

    for linha in md.splitlines():
        if linha.startswith("## "):
            _fechar()
            atual_titulo = linha[3:].strip()
            chave = atual_titulo.lower()
            atual_id = _MAPA_TITULO_SECAO.get(chave, re.sub(r"[^a-z0-9]+", "_", _normalizar_busca(chave)).strip("_"))
            linhas_atual = []
        elif atual_titulo:
            linhas_atual.append(linha)
    _fechar()
    return secoes


def _processar_inline(texto: str) -> str:
    seguro = html.escape(texto)
    seguro = re.sub(
        r"`([^`]+)`",
        r"<span style='font-family: Consolas, monospace; font-size: 12px; background-color: var(--superficie_alt); color: var(--texto);'>&nbsp;\1&nbsp;</span>",
        seguro,
    )
    seguro = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r"<a href='\2' style='color: var(--link); text-decoration: underline;'>\1</a>",
        seguro,
    )
    seguro = re.sub(r"\*\*(.+?)\*\*", r"<b style='color: var(--texto);'>\1</b>", seguro)
    seguro = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", seguro)
    return seguro


def _markdown_para_html_bloco(corpo: str) -> str:
    """Converte markdown simples em HTML compatível com QTextBrowser usando tokens."""
    linhas = corpo.splitlines()
    partes: list[str] = []
    i = 0
    item_re = re.compile(r"^(- |\d+\. )")

    while i < len(linhas):
        bruta = linhas[i]
        linha = bruta.strip()
        if not linha or linha == "---":
            i += 1
            continue
        if linha.startswith("### "):
            partes.append(f"<h2>{_processar_inline(linha[4:].strip())}</h2>")
            i += 1
            continue
        if linha.startswith("> "):
            bloco = []
            while i < len(linhas) and linhas[i].strip().startswith(">"):
                bloco.append(linhas[i].strip().lstrip(">").strip())
                i += 1
            texto_aviso = _processar_inline(" ".join(bloco))
            partes.append(
                "<table width='100%' cellspacing='0' cellpadding='10' class='callout'><tr>"
                f"<td>{texto_aviso}</td></tr></table>"
            )
            continue
        if item_re.match(linha):
            numerada = not linha.startswith("- ")
            tag = "ol" if numerada else "ul"
            itens = []
            while i < len(linhas) and item_re.match(linhas[i].strip()):
                conteudo = item_re.sub("", linhas[i].strip(), count=1)
                itens.append(f"<li>{_processar_inline(conteudo)}</li>")
                i += 1
            partes.append(f"<{tag}>{''.join(itens)}</{tag}>")
            continue
        if linha.startswith("|"):
            linhas_tab = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                linhas_tab.append(linhas[i].strip())
                i += 1
            partes.append(_tabela_markdown_para_html(linhas_tab))
            continue

        paragrafo = []
        while (
            i < len(linhas)
            and linhas[i].strip()
            and not linhas[i].strip().startswith(("#", ">", "|"))
            and linhas[i].strip() != "---"
            and not item_re.match(linhas[i].strip())
        ):
            paragrafo.append(linhas[i].strip())
            i += 1
        partes.append(f"<p>{_processar_inline(' '.join(paragrafo))}</p>")

    return "\n".join(partes)


def _tabela_markdown_para_html(linhas_tab: list[str]) -> str:
    linhas_limpas = [ln for ln in linhas_tab if not re.match(r"^\|[\s:\-|]+\|$", ln)]
    if not linhas_limpas:
        return ""
    out = ["<table width='100%' cellspacing='0' cellpadding='8' class='dados'>"]
    for idx, ln in enumerate(linhas_limpas):
        celulas = [c.strip() for c in ln.strip("|").split("|")]
        tag = "th" if idx == 0 else "td"
        out.append("<tr>" + "".join(f"<{tag}>{_processar_inline(c)}</{tag}>" for c in celulas) + "</tr>")
    out.append("</table>")
    return "".join(out)


class ManualUsuarioDialog(QDialog):
    """Guia do usuário do iBirder v2.0 com navegação lateral, busca e ações de suporte."""

    def __init__(
        self,
        parent=None,
        secao_inicial: str = "inicio",
        on_verificar_atualizacoes=None,
        on_copiar_diagnostico=None,
        on_abrir_logs=None,
    ):
        super().__init__(parent)
        self.setObjectName("dialogo_manual")
        self.setWindowTitle("Guia do usuário - iBirder")
        self.resize(1100, 690)
        self.setMinimumSize(900, 580)

        self._on_verificar_atualizacoes = on_verificar_atualizacoes
        self._on_copiar_diagnostico = on_copiar_diagnostico
        self._on_abrir_logs = on_abrir_logs
        self._botoes_secao: dict[str, QPushButton] = {}
        self._secoes_conteudo: list[tuple[str, str, str]] = self._carregar_secoes()
        self._secao_ativa = secao_inicial if any(s[0] == secao_inicial for s in self._secoes_conteudo) else "inicio"
        self._termo_busca = ""

        self._configurar_ui()
        StyleManager.estilizar(self, QSS_MANUAL)
        StyleManager.setup_window_theme(self)
        StyleManager.sinal_tema_alterado().connect(self._ao_mudar_tema)
        self.destroyed.connect(self._desconectar_tema)
        self.abrir_secao(self._secao_ativa)

    def _desconectar_tema(self):
        try:
            StyleManager.sinal_tema_alterado().disconnect(self._ao_mudar_tema)
        except (RuntimeError, TypeError):
            pass

    def _carregar_secoes(self) -> list[tuple[str, str, str]]:
        guia_path = APP_DIR / "guia_do_usuario.md"
        if not guia_path.exists():
            return [("inicio", "Início rápido", "Arquivo `guia_do_usuario.md` não encontrado.")]
        texto_guia = guia_path.read_text(encoding="utf-8")
        secoes = _extrair_secoes_markdown(texto_guia)
        return secoes or [("inicio", "Início rápido", texto_guia)]

    def _configurar_ui(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        # Cabeçalho
        topo = QFrame()
        topo.setObjectName("manual_topo")
        topo.setFixedHeight(60)
        lay_topo = QHBoxLayout(topo)
        lay_topo.setContentsMargins(20, 0, 20, 0)
        lay_topo.setSpacing(12)

        self.lbl_logo = QLabel()
        self._atualizar_logo()
        lay_topo.addWidget(self.lbl_logo)

        lbl_ver = QLabel(f"v{APP_VERSION}")
        lbl_ver.setObjectName("manual_badge_versao")
        lay_topo.addWidget(lbl_ver)

        divisor = QFrame()
        divisor.setObjectName("manual_divisor_topo")
        divisor.setFixedSize(1, 24)
        lay_topo.addWidget(divisor)

        lbl_titulo = QLabel("Guia do usuário")
        lbl_titulo.setObjectName("manual_titulo_topo")
        lay_topo.addWidget(lbl_titulo)

        lay_topo.addStretch(1)

        self.input_busca = QLineEdit()
        self.input_busca.setObjectName("manual_busca")
        self.input_busca.setPlaceholderText("Buscar no guia (ex.: atalhos, Cloudflare, GPS)...")
        self.input_busca.setClearButtonEnabled(True)
        self.input_busca.setFixedWidth(360)
        self.input_busca.textChanged.connect(self._ao_buscar)
        lay_topo.addWidget(self.input_busca)

        self.btn_tema = QPushButton()
        self.btn_tema.setObjectName("manual_btn_ghost")
        self.btn_tema.setCursor(Qt.PointingHandCursor)
        self.btn_tema.clicked.connect(self._alternar_tema)
        self._atualizar_texto_botao_tema()
        lay_topo.addWidget(self.btn_tema)
        raiz.addWidget(topo)

        # Corpo: sidebar + leitura
        corpo = QWidget()
        lay_corpo = QHBoxLayout(corpo)
        lay_corpo.setContentsMargins(0, 0, 0, 0)
        lay_corpo.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("manual_sidebar")
        sidebar.setFixedWidth(236)
        lay_side = QVBoxLayout(sidebar)
        lay_side.setContentsMargins(12, 14, 12, 14)
        lay_side.setSpacing(4)

        grupo_anterior = None
        for id_sec, rotulo, grupo in SECOES_MANUAL:
            if grupo != grupo_anterior:
                if grupo_anterior is not None:
                    sep = QFrame()
                    sep.setObjectName("manual_nav_sep")
                    sep.setFixedHeight(1)
                    lay_side.addSpacing(6)
                    lay_side.addWidget(sep)
                    lay_side.addSpacing(6)
                lbl_grupo = QLabel(grupo)
                lbl_grupo.setObjectName("manual_nav_rotulo")
                lay_side.addWidget(lbl_grupo)
                grupo_anterior = grupo
            btn = QPushButton(rotulo)
            btn.setObjectName("manual_nav_item")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, sid=id_sec: self.abrir_secao(sid))
            self._botoes_secao[id_sec] = btn
            lay_side.addWidget(btn)

        lay_side.addStretch(1)

        nota = QFrame()
        nota.setObjectName("manual_nota_offline")
        lay_nota = QVBoxLayout(nota)
        lay_nota.setContentsMargins(12, 10, 12, 10)
        lay_nota.setSpacing(3)
        lbl_nota_t = QLabel("Offline primeiro")
        lbl_nota_t.setObjectName("manual_nota_offline_titulo")
        lbl_nota_c = QLabel("A identificação local, a gravação na foto e o índice funcionam mesmo sem internet.")
        lbl_nota_c.setObjectName("manual_nota_offline_texto")
        lbl_nota_c.setWordWrap(True)
        lay_nota.addWidget(lbl_nota_t)
        lay_nota.addWidget(lbl_nota_c)
        lay_side.addWidget(nota)
        lay_corpo.addWidget(sidebar)

        # Coluna direita
        area_direita = QWidget()
        lay_dir = QVBoxLayout(area_direita)
        lay_dir.setContentsMargins(0, 0, 0, 0)
        lay_dir.setSpacing(0)

        self.barra_busca = QFrame()
        self.barra_busca.setObjectName("manual_barra_busca")
        lay_bb = QHBoxLayout(self.barra_busca)
        lay_bb.setContentsMargins(14, 8, 10, 8)
        self.lbl_resultado_busca = QLabel()
        self.lbl_resultado_busca.setObjectName("manual_texto_busca")
        lay_bb.addWidget(self.lbl_resultado_busca, 1)
        btn_limpar = QPushButton("Limpar busca")
        btn_limpar.setObjectName("manual_btn_ghost")
        btn_limpar.setCursor(Qt.PointingHandCursor)
        btn_limpar.clicked.connect(self._limpar_busca)
        lay_bb.addWidget(btn_limpar)
        self.barra_busca.setVisible(False)
        wrap_bb = QWidget()
        lay_wrap = QVBoxLayout(wrap_bb)
        lay_wrap.setContentsMargins(28, 14, 28, 0)
        lay_wrap.addWidget(self.barra_busca)
        lay_dir.addWidget(wrap_bb)

        self.browser = QTextBrowser()
        self.browser.setObjectName("manual_browser")
        self.browser.setOpenExternalLinks(True)
        self.browser.setFrameShape(QFrame.NoFrame)
        lay_dir.addWidget(self.browser, 1)
        lay_corpo.addWidget(area_direita, 1)
        raiz.addWidget(corpo, 1)

        # Rodapé em grade 3 colunas para centralização real dos créditos
        rodape = QFrame()
        rodape.setObjectName("manual_rodape")
        rodape.setMinimumHeight(76)
        grid_rod = QGridLayout(rodape)
        grid_rod.setContentsMargins(20, 10, 20, 10)
        grid_rod.setColumnStretch(0, 1)
        grid_rod.setColumnStretch(1, 0)
        grid_rod.setColumnStretch(2, 1)

        box_suporte = QWidget()
        lay_sup = QHBoxLayout(box_suporte)
        lay_sup.setContentsMargins(0, 0, 0, 0)
        lay_sup.setSpacing(8)
        self.btn_atualizacoes = QPushButton("Verificar atualizações")
        self.btn_diagnostico = QPushButton("Copiar diagnóstico")
        self.btn_logs = QPushButton("Abrir pasta de logs")
        for btn, cb in (
            (self.btn_atualizacoes, self._executar_atualizacoes),
            (self.btn_diagnostico, self._executar_diagnostico),
            (self.btn_logs, self._executar_logs),
        ):
            btn.setObjectName("manual_btn_ghost")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(cb)
            lay_sup.addWidget(btn)
        grid_rod.addWidget(box_suporte, 0, 0, Qt.AlignLeft | Qt.AlignVCenter)

        self.lbl_creditos = QLabel()
        self.lbl_creditos.setObjectName("manual_creditos")
        self.lbl_creditos.setAlignment(Qt.AlignCenter)
        self.lbl_creditos.setOpenExternalLinks(True)
        StyleManager.definir_texto(
            self.lbl_creditos,
            f"<div style='text-align:center; line-height:135%;'>"
            f"<a href='{URL_REPOSITORIO}' style='color:var(--texto_secundario); text-decoration:none;'>"
            f"GitHub · Repositório</a><br>"
            f"Kuriakin H. Toscan - 2026<br>"
            f"Licença GNU GPL v3"
            f"</div>",
        )
        grid_rod.addWidget(self.lbl_creditos, 0, 1, Qt.AlignCenter)

        self.btn_fechar = QPushButton("Entendido")
        self.btn_fechar.setProperty("class", "primario")
        self.btn_fechar.setCursor(Qt.PointingHandCursor)
        self.btn_fechar.setMinimumWidth(120)
        self.btn_fechar.clicked.connect(self.accept)
        grid_rod.addWidget(self.btn_fechar, 0, 2, Qt.AlignRight | Qt.AlignVCenter)

        raiz.addWidget(rodape)

        QShortcut(QKeySequence("/"), self, activated=self.input_busca.setFocus)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self._ao_pressionar_esc)

    def _ao_pressionar_esc(self):
        if self.input_busca.text():
            self._limpar_busca()
        else:
            self.reject()

    def _atualizar_logo(self):
        caminho = Path(StyleManager.caminho_logo("horizontal"))
        if caminho.exists():
            pix = QPixmap(str(caminho))
            if not pix.isNull():
                self.lbl_logo.setPixmap(pix.scaledToHeight(28, Qt.SmoothTransformation))
                return
        self.lbl_logo.setText("iBirder")

    def _atualizar_texto_botao_tema(self):
        self.btn_tema.setText("Claro" if StyleManager.modo_escuro() else "Escuro")

    def _alternar_tema(self):
        novo_modo = "claro" if StyleManager.modo_escuro() else "escuro"
        StyleManager.apply_theme(
            QApplication.instance(),
            tema=StyleManager.tema_atual().id,
            modo=novo_modo,
        )

    def _ao_mudar_tema(self, _id_tema: str):
        self._atualizar_logo()
        self._atualizar_texto_botao_tema()
        self._renderizar_conteudo()

    def _executar_atualizacoes(self):
        if self._on_verificar_atualizacoes:
            self._on_verificar_atualizacoes()
        else:
            QDesktopServices.openUrl(QUrl(f"{URL_REPOSITORIO}/releases"))

    def _executar_diagnostico(self):
        if self._on_copiar_diagnostico:
            self._on_copiar_diagnostico()
        else:
            from core.logger import gerar_diagnostico
            QApplication.clipboard().setText(gerar_diagnostico())

    def _executar_logs(self):
        if self._on_abrir_logs:
            self._on_abrir_logs()
        else:
            from core.paths import LOGS_DIR
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOGS_DIR)))

    def _limpar_busca(self):
        self.input_busca.clear()
        self.input_busca.setFocus()

    def _ao_buscar(self, texto: str):
        self._termo_busca = texto.strip()
        self._renderizar_conteudo()

    def abrir_secao(self, id_secao: str):
        if not any(s[0] == id_secao for s in self._secoes_conteudo):
            id_secao = self._secoes_conteudo[0][0]
        self._secao_ativa = id_secao
        if self._termo_busca:
            self.input_busca.blockSignals(True)
            self.input_busca.clear()
            self.input_busca.blockSignals(False)
            self._termo_busca = ""
        for sid, btn in self._botoes_secao.items():
            btn.setProperty("ativo", "true" if sid == id_secao else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self._renderizar_conteudo()
        self.browser.verticalScrollBar().setValue(0)

    def _renderizar_conteudo(self):
        q = _normalizar_busca(self._termo_busca)
        if q:
            filtradas = [
                sec for sec in self._secoes_conteudo
                if q in _normalizar_busca(sec[1] + " " + sec[2])
            ]
            self.barra_busca.setVisible(True)
            if not filtradas:
                self.lbl_resultado_busca.setText(f'Nenhum trecho encontrado para "{self._termo_busca}".')
            else:
                palavra = "seção encontrada" if len(filtradas) == 1 else "seções encontradas"
                self.lbl_resultado_busca.setText(f'{len(filtradas)} {palavra} para "{self._termo_busca}".')
            exibir = filtradas
        else:
            self.barra_busca.setVisible(False)
            exibir = [sec for sec in self._secoes_conteudo if sec[0] == self._secao_ativa]
            if not exibir and self._secoes_conteudo:
                exibir = [self._secoes_conteudo[0]]

        css = """
        <style>
            body {
                font-family: 'var(--fonte)', 'Segoe UI', Arial, sans-serif;
                font-size: 14px;
                color: var(--texto_secundario);
                background-color: var(--fundo);
                margin: 0;
            }
            h1 {
                font-size: 24px;
                font-weight: 700;
                color: var(--texto);
                margin: 4px 0 12px 0;
            }
            h2 {
                font-size: 16px;
                font-weight: 700;
                color: var(--texto);
                margin: 22px 0 8px 0;
                padding-left: 8px;
                border-left: 3px solid var(--destaque);
            }
            p {
                margin: 0 0 12px 0;
                line-height: 155%;
                color: var(--texto_secundario);
            }
            ul, ol {
                margin: 4px 0 14px 20px;
                color: var(--texto_secundario);
            }
            li {
                margin-bottom: 6px;
                line-height: 150%;
            }
            a {
                color: var(--link);
            }
            table.callout {
                background-color: var(--selecao);
                border: 1px solid var(--destaque);
                margin: 14px 0;
                color: var(--texto);
                font-size: 13px;
            }
            table.dados {
                border: 1px solid var(--borda);
                background-color: var(--superficie);
                margin: 12px 0 16px 0;
                font-size: 13px;
            }
            table.dados th {
                background-color: var(--superficie_alt);
                color: var(--titulo_sessao);
                text-align: left;
                font-weight: 700;
                border-bottom: 1px solid var(--borda);
            }
            table.dados td {
                color: var(--texto_secundario);
                border-bottom: 1px solid var(--borda_suave);
            }
            hr {
                border: none;
                border-top: 1px solid var(--borda);
                margin: 24px 0;
            }
        </style>
        """

        blocos = []
        for idx, (_sid, titulo, corpo) in enumerate(exibir):
            if idx > 0:
                blocos.append("<hr>")
            blocos.append(f"<h1>{html.escape(titulo)}</h1>")
            blocos.append(_markdown_para_html_bloco(corpo))

        if not blocos:
            blocos.append("<p>Tente buscar por outro termo ou limpar o filtro.</p>")

        html_final = f"<html><head>{css}</head><body>{''.join(blocos)}</body></html>"
        self.browser.setHtml(StyleManager.render(html_final))
