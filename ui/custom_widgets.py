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

from PySide6.QtWidgets import QWidget, QSizePolicy, QApplication, QPushButton, QHBoxLayout, QLabel
from PySide6.QtCore import Qt, QSize, QRectF, QMimeData, QUrl, QPoint, Signal
from PySide6.QtGui import (
    QPainter, QPixmap, QColor, QFont, QPen, QPainterPath, 
    QFontMetrics, QDrag, QDragEnterEvent, QDropEvent, QIcon, QCursor
)
import logging
import os
import sys
from pathlib import Path
import tempfile
from ui.dialogs.expanded_image_dialog import ExpandedImageDialog
from core.style_manager import StyleManager

# Lado maior da foto mantida em memória no card (e no lightbox). Fotos maiores são lidas já
# reduzidas: o Qt 6 recusa imagens acima de 256 MB (~67 megapixels em RGB32), e uma foto
# editada/ampliada passava disso e deixava o card vazio, com a identificação rodando.
LADO_MAXIMO_PIXMAP = 4096


def carregar_pixmap(caminho, lado_maximo=LADO_MAXIMO_PIXMAP):
    """
    QPixmap da foto, reduzido para caber em lado_maximo x lado_maximo (proporção mantida).
    Lê com QImageReader em tamanho reduzido (o JPEG decodifica já pequeno); se o Qt falhar,
    tenta pelo Pillow. Devolve um QPixmap nulo só se nenhum dos dois conseguir.
    """
    from PySide6.QtGui import QImageReader
    leitor = QImageReader(str(caminho))
    tamanho = leitor.size()
    if tamanho.isValid() and max(tamanho.width(), tamanho.height()) > lado_maximo:
        leitor.setScaledSize(tamanho.scaled(lado_maximo, lado_maximo, Qt.KeepAspectRatio))
    imagem = leitor.read()
    if not imagem.isNull():
        return QPixmap.fromImage(imagem)
    logging.warning(f"Qt não abriu {Path(caminho).name} ({leitor.errorString()}); tentando pelo Pillow")
    try:
        from PIL import Image, ImageOps
        from PIL.ImageQt import ImageQt
        with Image.open(caminho) as foto:
            foto.draft("RGB", (lado_maximo, lado_maximo))
            foto = ImageOps.exif_transpose(foto) if leitor.autoTransform() else foto
            foto = foto.convert("RGB")
            foto.thumbnail((lado_maximo, lado_maximo))
            return QPixmap.fromImage(ImageQt(foto).copy())
    except Exception as e:
        logging.error(f"Não foi possível abrir {Path(caminho).name} para exibir: {e}")
        return QPixmap()


class ImageCardWidget(QWidget):
    """
    Widget de Alta Performance para Exibição de Aves.
    
    Características:
    - Proporção 1:1 rigorosa: Ajusta-se dinamicamente ao layout.
    - Motor de Drag-and-Drop: Permite exportar a imagem carregada para pastas locais.
    - Luz de fundo dinâmica: Adapta-se ao tema (Dark/Light) do iBirder.
    - Lightbox Integrado: Clique no ícone de expansão para ver detalhes da plumagem.
    """
    # A imagem mudou (set_pixmap / set_image_path): o palco do layout Foco mostra a mesma foto
    imagem_alterada = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Estado
        self.pixmap = None
        self.image_path = None # Caminho do arquivo atual (para drag out)
        self.text_placeholder = "..."
        self.text_overlay = None # Tooltip only now basically
        self.text_overlay_left = None
        self.text_overlay_right = None
        self.on_drop_callback = None # Função (path) quando arquivo é solto
        self.on_click_callback = None # Função () quando clicado (se vazio)
        
        # Drag State
        self.drag_start_pos = None
        
        # Configuração de Estilo: fundo, borda e texto vêm do tema ativo (ver propriedades abaixo)
        self.overlay_bg_color = QColor(31, 41, 55, 180) # Cinza escuro semi-transparente
        self.overlay_text_color = QColor(Qt.white)  # sobre a faixa escura da foto, em qualquer tema
        
        # Layout & Simetria (Proporção 1:1 rigorosa)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.setMinimumSize(250, 250)
        
        # Habilitar Drop
        self.setAcceptDrops(True)

        # --- Botão Expandir (Lightbox) ---
        self.btn_expand = QPushButton(self)
        self.btn_expand.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_expand.setFixedSize(32, 32)
        self.btn_expand.setAccessibleName("Ampliar a foto")
        self.btn_expand.setToolTip("Ampliar a foto")
        self.btn_expand.hide() # Inicialmente oculto
        
        icon_path = self._get_asset_path("icon_expandejanela.svg")
        if icon_path:
            self.btn_expand.setIcon(QIcon(icon_path))
            self.btn_expand.setIconSize(QSize(20, 20))
        else:
            self.btn_expand.setText("⤢")
            
        self.btn_expand.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 0.7);
                border: none;
                border-radius: 6px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.9);
            }
        """)
        self.btn_expand.clicked.connect(self._open_expanded_view)

    # Cores lidas a cada pintura: a troca de tema vale sem recriar o card
    @property
    def bg_color(self):
        return StyleManager.qcor("superficie")

    @property
    def border_color(self):
        return StyleManager.qcor("borda")

    @property
    def text_color(self):
        return StyleManager.qcor("texto_secundario")

    def _get_asset_path(self, filename):
        if getattr(sys, 'frozen', False):
             base_path = Path(sys._MEIPASS) / 'assets'
        else:
             # iBirder/ui/custom_widgets.py -> iBirder/assets
             base_path = Path(__file__).parent.parent / 'assets'
        
        full_path = base_path / filename
        return str(full_path) if full_path.exists() else None

    def _open_expanded_view(self):
        if self.pixmap and not self.pixmap.isNull():
            dialog = ExpandedImageDialog(self.pixmap, self.window()) # Parent = Main Window para modal correto
            dialog.exec()

    def resizeEvent(self, event):
        """Posiciona o botão de expandir no canto superior direito e tranca proporção 1:1."""
        super().resizeEvent(event)
        
        # Hard constraint: Força o widget a ser um quadrado exato dinamicamente
        self.setFixedHeight(self.width())
        
        margin = 8
        x = self.width() - self.btn_expand.width() - margin
        y = margin
        self.btn_expand.move(x, y)
        self.btn_expand.raise_()

    def _update_expand_button(self):
        """Mostra o botão apenas se houver imagem válida."""
        has_image = self.pixmap is not None and not self.pixmap.isNull()
        self.btn_expand.setVisible(has_image)
    def sizeHint(self):
        """Retorna uma sugestão base quadrada."""
        return QSize(250, 250)

    def minimumSizeHint(self):
        return QSize(250, 250)
        
    def hasHeightForWidth(self):
        """Sinaliza ao Qt Layout Manager que a altura depende da largura."""
        return True

    def heightForWidth(self, width):
        """Força Proporção Áurea 1:1 (Quadrado)."""
        return width

    # --- API Pública ---

    def set_pixmap(self, pixmap, path=None):
        """Define a imagem e opcionalmente o caminho do arquivo."""
        self.pixmap = pixmap
        if path:
            self.image_path = path
        self.update()
        self._update_expand_button()
        self.imagem_alterada.emit()

    def set_image_path(self, path):
        """Carrega imagem do caminho e define como atual."""
        if path and os.path.exists(path):
            self.image_path = path
            self.pixmap = carregar_pixmap(path)
            self.update()
        else:
            self.image_path = None
            self.pixmap = None
            self.update()
        self._update_expand_button()
        self.imagem_alterada.emit()

    def set_placeholder(self, text):
        self.text_placeholder = text
        self.update()

    def set_overlay_text(self, text):
        # Mantido para compatibilidade, define como tooltip
        self.text_overlay = text
        if text:
            self.setToolTip(text)
        else:
            self.setToolTip("")
        self.update()
        
    def set_overlay_details(self, left_text, right_text):
        """Define textos para a barra inferior (EXIF)."""
        self.text_overlay_left = left_text
        self.text_overlay_right = right_text
        self.update()
        
    def set_on_drop(self, callback):
        """Define função callback(path) para quando um arquivo for solto no widget."""
        self.on_drop_callback = callback

    def set_on_click(self, callback):
        """Define função callback() para quando o widget for clicado (estando vazio)."""
        self.on_click_callback = callback

    # --- Eventos de Mouse & Drag (Arrastar PARA FORA) ---

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.image_path:
                self.drag_start_pos = event.position().toPoint()
            else:
                self.drag_start_pos = None
                if self.on_click_callback:
                    self.on_click_callback()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.LeftButton):
            return
        if not self.image_path or not self.drag_start_pos:
            return
            
        if (event.position().toPoint() - self.drag_start_pos).manhattanLength() < QApplication.startDragDistance():
            return
            
        # Iniciar Drag
        drag = QDrag(self)
        mime_data = QMimeData()
        
        # Otimização (< 20MB)
        caminho_final = self.image_path
        try:
            tamanho_mb = os.path.getsize(self.image_path) / (1024 * 1024)
            if tamanho_mb > 15:
                temp_dir = tempfile.gettempdir()
                nome_temp = f"ibirder_lens_optimized_{os.path.basename(self.image_path)}"
                caminho_temp = os.path.join(temp_dir, nome_temp)
                
                if self.pixmap and not self.pixmap.isNull():
                    self.pixmap.save(caminho_temp, "JPG", 85)
                    caminho_final = caminho_temp
        except Exception:
            pass
            
        mime_data.setUrls([QUrl.fromLocalFile(caminho_final)])
        drag.setMimeData(mime_data)
        if self.pixmap:
             drag.setPixmap(self.pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
             drag.setHotSpot(QPoint(32, 32))
        
        drag.exec(Qt.CopyAction)

    # --- Eventos de Drop (Receber Arquivo) ---

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if self.on_drop_callback:
                self.on_drop_callback(path)

    # --- Rendering ---

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 1. Fundo e Borda
        rect = self.rect().adjusted(1, 1, -1, -1)
        path = QPainterPath()
        raio = StyleManager.cor("raio")
        path.addRoundedRect(QRectF(rect), raio, raio)
        
        painter.fillPath(path, self.bg_color)
        
        pen = QPen(self.border_color)
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawPath(path)
        
        # 2. Imagem
        if self.pixmap and not self.pixmap.isNull():
            scaled = self.pixmap.scaled(
                self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            
            painter.setClipPath(path)
            painter.drawPixmap(x, y, scaled)
            
            # 3. Overlay (Barra Inferior)
            # Mostra se houver overlay_text (tooltip legacy) OU se tiver detalhes (EXIF)
            if self.text_overlay or (self.text_overlay_left or self.text_overlay_right):
                h_overlay = 28
                r_overlay = QRectF(0, self.height() - h_overlay, self.width(), h_overlay)
                
                painter.fillRect(r_overlay, self.overlay_bg_color)
                
                painter.setPen(self.overlay_text_color)
                painter.setFont(QFont(StyleManager.cor("fonte"), 9)) # Fonte um pouco maior para leitura
                
                metrics = QFontMetrics(painter.font())
                margin_x = 10
                
                # MODO 1: Detalhes Duplos (EXIF - Esquerda e Direita)
                if self.text_overlay_left or self.text_overlay_right:
                    # Texto Esquerda (Autor)
                    if self.text_overlay_left:
                        r_left = r_overlay.adjusted(margin_x, 0, -self.width()/2, 0)
                        str_left = metrics.elidedText(self.text_overlay_left, Qt.ElideRight, int(r_left.width()))
                        painter.drawText(r_left, Qt.AlignLeft | Qt.AlignVCenter, str_left)
                    
                    # Texto Direita (Data)
                    if self.text_overlay_right:
                        r_right = r_overlay.adjusted(self.width()/2, 0, -margin_x, 0)
                        str_right = metrics.elidedText(self.text_overlay_right, Qt.ElideLeft, int(r_right.width()))
                        painter.drawText(r_right, Qt.AlignRight | Qt.AlignVCenter, str_right)
                
                # MODO 2: Texto Simples (Referência/Créditos)
                # Alinhado à esquerda com elisão à direita
                elif self.text_overlay:
                    r_text = r_overlay.adjusted(margin_x, 0, -margin_x, 0)
                    str_elided = metrics.elidedText(self.text_overlay, Qt.ElideRight, int(r_text.width()))
                    painter.drawText(r_text, Qt.AlignLeft | Qt.AlignVCenter, str_elided)
        
        else:
            # Placeholder
            painter.setPen(self.text_color)
            font_placeholder = QFont(StyleManager.cor("fonte"), 12)
            font_placeholder.setItalic(True)
            painter.setFont(font_placeholder)
            painter.drawText(rect, Qt.AlignCenter, self.text_placeholder)

class VocalAuditCard(QWidget):
    """
    Widget de Auditoria Vocal (v0.7.1).
    Exibe o pino da marca (o mesmo do mapa) e a distância do registro.
    Ao clicar no ícone, dispara um callback para abrir detalhes.
    """
    def __init__(self, audio_data, ranking_index=None, on_click=None, parent=None):
        super().__init__(parent)
        self.audio_data = audio_data
        self.ranking_index = ranking_index
        self.on_click_callback = on_click
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10) # v1.6.21: Espaçamento vertical aumentado (4->10)
        layout.setSpacing(12) # Espaçamento lateral aumentado (8->12)
        
        # 0. Número de Ordem (v0.7.3)
        if self.ranking_index:
            self.lbl_ranking = QLabel(f"{self.ranking_index}.")
            StyleManager.estilizar(self.lbl_ranking, "color: var(--texto_suave); font-size: 12px; font-weight: bold; min-width: 15px;")
            layout.addWidget(self.lbl_ranking)
        
        # 1. Ícone Responsivo (Botão Flat v0.7.3)
        self.btn_icon = QPushButton()
        self.btn_icon.setCursor(Qt.PointingHandCursor)
        self.btn_icon.setFixedSize(56, 56) # v1.6.21: Reduzido (72->56) p/ evitar cortes
        
        # Buscar ícone nos assets
        icon_path = self._get_asset_path("marca/ibirder_pino_mapa.svg")
        if icon_path and os.path.exists(icon_path):
            self.btn_icon.setIcon(QIcon(icon_path))
            self.btn_icon.setIconSize(QSize(44, 44)) # v1.6.21: Tamanho fixo seguro
        else:
            self.btn_icon.setText("📻")
            
        StyleManager.estilizar(self.btn_icon, """
            QPushButton {
                background-color: transparent;
                border: none;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: var(--hover);
                border-radius: 8px;
            }
        """)
        
        if self.on_click_callback:
            self.btn_icon.clicked.connect(lambda: self.on_click_callback(self.audio_data))
            
        layout.addWidget(self.btn_icon)
        
        # 2. Texto de Distância
        dist = self.audio_data.get('distancia_km')
        import math
        
        if dist is None or dist == float('inf') or (isinstance(dist, float) and math.isinf(dist)):
            # Fallback para quando o GPS da foto está ausente
            localidade = self.audio_data.get('audit_geo', 'Local desconhecido')
            texto_distancia = f"Registrado em {localidade} (GPS fotográfico indisponível)."
        else:
            # Formatação amigável para distâncias válidas
            dist_str = f"{dist:.0f}" if dist >= 1 else f"{dist:.1f}"
            texto_distancia = f"Registrado a {dist_str} km do local da fotografia."
        
        self.lbl_distancia = QLabel(texto_distancia)
        StyleManager.estilizar(self.lbl_distancia, "color: var(--texto_secundario); font-size: 12px; font-weight: 500;")
        self.lbl_distancia.setWordWrap(True)
        
        layout.addWidget(self.lbl_distancia, stretch=1)
        
        # Estilo do Card (v1.6.21: Transparência e Simetria)
        self.setObjectName("vocal_audit_card")
        StyleManager.estilizar(self, """
            QWidget#vocal_audit_card {
                background-color: transparent; 
                border-bottom: 1px solid var(--borda_suave);
            }
        """)

    def _get_asset_path(self, filename):
        # Reuso do método auxiliar existente no ImageCardWidget
        if getattr(sys, 'frozen', False):
             base_path = Path(sys._MEIPASS) / 'assets'
        else:
             base_path = Path(__file__).parent.parent / 'assets'
        
        full_path = base_path / filename
        return str(full_path) if full_path.exists() else None
