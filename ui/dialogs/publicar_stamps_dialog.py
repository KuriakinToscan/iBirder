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

"""Diálogos de configuração do servidor e confirmação de publicação no iBirder Stamps."""

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
)

from core.config import carregar_config
from core.style_manager import StyleManager
from modules.step8_stamps.stamps_album import limpar_campo
from ui.base.base_dialog import BaseDialog
from ui.widgets.painel_conta_stamps import PainelContaStamps


class DialogoConfigurarStamps(BaseDialog):
    """Configuração direta da conta Cloudflare e criação do espaço do iBirder Stamps."""

    def __init__(self, parent=None, config=None):
        super().__init__("Configurar iBirder Stamps", parent)
        self.resize(680, 620)
        self.config_criada = False

        titulo = QLabel("Configurar servidor do iBirder Stamps")
        StyleManager.estilizar(
            titulo,
            "font-family: 'var(--fonte_titulo)'; font-size: 16px; font-weight: bold; color: var(--texto);",
        )
        self.main_layout.addWidget(titulo)

        rolagem = QScrollArea()
        rolagem.setObjectName("area_rolagem")
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        self.painel_stamps = PainelContaStamps(self, destaque_primario=True)
        self.painel_stamps.carregar_de_config(config if config is not None else carregar_config())
        self.painel_stamps.conta_configurada.connect(self._ao_configurar)
        rolagem.setWidget(self.painel_stamps)
        self.main_layout.addWidget(rolagem, 1)

        botoes = QHBoxLayout()
        botoes.addStretch()
        self.btn_fechar = QPushButton("Fechar")
        self.btn_fechar.setCursor(Qt.PointingHandCursor)
        self.btn_fechar.setMinimumHeight(34)
        self.btn_fechar.clicked.connect(self.accept)
        botoes.addWidget(self.btn_fechar)
        self.main_layout.addLayout(botoes)

    def _ao_configurar(self, _resultado):
        self.config_criada = True

    def reject(self):
        self.painel_stamps.aguardar_workers()
        super().reject()

    def closeEvent(self, event):
        self.painel_stamps.aguardar_workers()
        super().closeEvent(event)


class DialogoPublicarStamps(BaseDialog):
    """Pré-visualização e confirmação antes de colar uma figurinha no iBirder Stamps."""

    def __init__(self, resumo, url_album="", ocultar_sugerido=False, motivo_sugestao="", parent=None):
        super().__init__("Publicar no iBirder Stamps", parent)
        self.setMinimumWidth(560)
        self._resumo = dict(resumo or {})
        self._pediu_configurar = False

        titulo = QLabel("Conferir antes de publicar")
        StyleManager.estilizar(
            titulo,
            "font-family: 'var(--fonte_titulo)'; font-size: 16px; font-weight: bold; color: var(--texto);",
        )
        self.main_layout.addWidget(titulo)

        aviso = QLabel(
            "A foto será otimizada em WebP e publicada no seu álbum iBirder Stamps. "
            "Quando a proteção de localização estiver marcada, o município e o GPS exato são ocultados."
        )
        aviso.setWordWrap(True)
        StyleManager.estilizar(aviso, "color: var(--texto_secundario);")
        self.main_layout.addWidget(aviso)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)

        from modules.step1_identity.hierarquia import NOMES_RANK, rank_por_nome, rotulo_taxon

        nome = self._resumo.get("nome_cientifico") or ""
        rank = rank_por_nome(nome) if nome else "especie"
        nome_comum = self._resumo.get("nome_comum") or ""
        especie = f"<i>{html.escape(rotulo_taxon(nome, rank) if nome else '')}</i>"
        if nome_comum:
            especie = f"{html.escape(nome_comum)} ({especie})"
        if rank != "especie":
            especie += f" (nível de {NOMES_RANK[rank]})"
        form.addRow("Espécie:" if rank == "especie" else "Táxon:", self._valor(especie))

        data = self._resumo.get("data")
        form.addRow("Data:", self._valor(self._formatar_data(data) if data else "Não informada na foto"))

        self.lbl_local = self._valor("")
        form.addRow("Local:", self.lbl_local)
        form.addRow("Arquivo:", self._valor(html.escape(self._resumo.get("arquivo") or "")))

        if url_album:
            url_esc = html.escape(url_album)
            lbl_album = QLabel()
            lbl_album.setWordWrap(True)
            lbl_album.setOpenExternalLinks(True)
            StyleManager.definir_texto(
                lbl_album,
                f'<a href="{url_esc}" style="color: var(--link);">{url_esc}</a>',
            )
            form.addRow("Álbum:", lbl_album)

        self.chk_ocultar_municipio = QCheckBox("Proteger localização (ocultar município e GPS exato)")
        self.chk_ocultar_municipio.setChecked(bool(ocultar_sugerido))
        self.chk_ocultar_municipio.toggled.connect(self._atualizar_local)
        form.addRow("", self.chk_ocultar_municipio)

        if motivo_sugestao:
            texto = (
                f"Sugerido ocultar: {html.escape(motivo_sugestao)}."
                if motivo_sugestao.startswith("o ")
                else f"Sugerido ocultar: espécie ameaçada ({html.escape(motivo_sugestao)})."
            )
            sugestao = QLabel(texto)
            sugestao.setWordWrap(True)
            StyleManager.estilizar(sugestao, "color: var(--texto_secundario); font-size: 12px;")
            form.addRow("", sugestao)

        self.chk_favorita = QCheckBox("Destacar como figurinha favorita")
        self.chk_favorita.setChecked(False)
        self.chk_favorita.setToolTip(
            "Inclui esta foto no grupo de favoritas em Figurinhas premiadas."
        )
        form.addRow("", self.chk_favorita)

        self.chk_usar_como_capa = QCheckBox("Usar esta foto como capa do álbum")
        self.chk_usar_como_capa.setChecked(False)
        self.chk_usar_como_capa.setToolTip(
            "Define esta foto como imagem de destaque na capa do álbum após publicar."
        )
        form.addRow("", self.chk_usar_como_capa)

        self.txt_nota = QPlainTextEdit()
        self.txt_nota.setPlaceholderText("Nota opcional sobre o registro")
        self.txt_nota.setFixedHeight(70)
        self.txt_nota.textChanged.connect(self._verificar_nota_privacidade)
        form.addRow("Observação:", self.txt_nota)

        self.lbl_aviso_nota = QLabel("")
        self.lbl_aviso_nota.setWordWrap(True)
        self.lbl_aviso_nota.setVisible(False)
        StyleManager.estilizar(self.lbl_aviso_nota, "color: var(--alerta_texto); font-size: 12px;")
        form.addRow("", self.lbl_aviso_nota)
        self.main_layout.addLayout(form)

        self._atualizar_local()

        botoes = QHBoxLayout()
        self.btn_configurar = QPushButton("Configurar servidor...")
        self.btn_configurar.setCursor(Qt.PointingHandCursor)
        self.btn_configurar.setMinimumHeight(34)
        self.btn_configurar.clicked.connect(self._ao_pedir_configurar)
        botoes.addWidget(self.btn_configurar)
        botoes.addStretch()

        self.btn_cancelar = QPushButton("Cancelar")
        self.btn_publicar = QPushButton("Publicar")
        self.btn_publicar.setProperty("class", "primario")
        for b in (self.btn_cancelar, self.btn_publicar):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(34)
            botoes.addWidget(b)
        self.main_layout.addLayout(botoes)

        self.btn_cancelar.clicked.connect(self.reject)
        self.btn_publicar.clicked.connect(self.accept)

    @staticmethod
    def _normalizar_busca(texto):
        import unicodedata

        return "".join(
            ch for ch in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(ch) != "Mn"
        ).lower().strip()

    @staticmethod
    def _valor(texto_html):
        rotulo = QLabel(texto_html)
        rotulo.setWordWrap(True)
        rotulo.setTextInteractionFlags(Qt.TextSelectableByMouse)
        return rotulo

    @staticmethod
    def _formatar_data(data):
        partes = str(data).split(" ")
        dia = partes[0]
        if "-" not in dia:
            return html.escape(str(data))
        a, m, d = dia.split("-")
        if len(partes) > 1 and len(partes[1]) >= 5:
            return f"{d}/{m}/{a} às {partes[1][:5]}"
        return f"{d}/{m}/{a}"

    def _atualizar_local(self):
        municipio = limpar_campo(self._resumo.get("municipio"))
        estado = limpar_campo(self._resumo.get("estado"))
        bioma = limpar_campo(self._resumo.get("bioma"))
        ocultar = self.chk_ocultar_municipio.isChecked()
        partes = []
        if municipio and not ocultar:
            partes.append(municipio)
        if estado:
            partes.append(estado)
        if bioma:
            partes.append(bioma)
        texto = " · ".join(partes)
        if ocultar and municipio:
            texto = f"{texto} (município ocultado)" if texto else "Município ocultado"
        elif not texto:
            texto = "Sem localização pública informada."
        self.lbl_local.setText(texto)
        self._verificar_nota_privacidade()

    def _verificar_nota_privacidade(self):
        municipio = limpar_campo(self._resumo.get("municipio"))
        ocultar = self.chk_ocultar_municipio.isChecked()
        nota_norm = self._normalizar_busca(self.txt_nota.toPlainText())
        mun_norm = self._normalizar_busca(municipio)
        if ocultar and mun_norm and len(mun_norm) >= 3 and mun_norm in nota_norm:
            self.lbl_aviso_nota.setText(
                f"Atenção: sua observação cita “{municipio}”, que está ocultado pela proteção de localização."
            )
            self.lbl_aviso_nota.setVisible(True)
        else:
            self.lbl_aviso_nota.setVisible(False)

    def _ao_pedir_configurar(self):
        self._pediu_configurar = True
        self.reject()

    def ocultar_municipio(self) -> bool:
        return self.chk_ocultar_municipio.isChecked()

    def favorita(self) -> bool:
        return self.chk_favorita.isChecked()

    def usar_como_capa(self) -> bool:
        return self.chk_usar_como_capa.isChecked()

    def nota(self) -> str:
        return self.txt_nota.toPlainText().strip()

    def pediu_configurar(self) -> bool:
        return self._pediu_configurar
