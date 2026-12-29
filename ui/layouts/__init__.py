#  iBirder -  IA para Birdwatching
#  Copyright (C) 2026  Kuriakin Humberto Toscan
#  Licença GNU GPL v3 (veja main.py)

"""
Layouts da janela principal (v2.0): os 6 layouts legados foram substituídos por
3 experiências modernas em harmonia com a Tela Inicial A2:
- Estúdio Fotográfico (M1, padrão)
- Trilha Fluida (M2)
- Mesa de Luz Unificada (M3)

Tema (cores), modo (escuro/claro) e layout são escolhas independentes salvas em
config.json ("tema", "modo", "layout").
"""

from core.config import LAYOUTS_RENOMEADOS
from ui.layouts.base import PAINEIS_EXTRAS, Layout, Paineis
from ui.layouts.estudio import LayoutEstudio
from ui.layouts.mesa_luz_unificada import LayoutMesaLuzUnificada
from ui.layouts.trilha_fluida import LayoutTrilhaFluida

# Padrão da v2.0 (M1 — Estúdio Fotográfico)
LAYOUT_PADRAO = "estudio"

# Ordem exibida nas Configurações
LAYOUTS = {
    layout.id: layout
    for layout in (LayoutEstudio(), LayoutTrilhaFluida(), LayoutMesaLuzUnificada())
}


def obter_layout(id_layout):
    """
    Layout pelo identificador. Os ids legados (guiado, trilha, cartoes, foco,
    completo, compacto, ficha, mesa, quadro, mesa_luz) levam ao sucessor;
    desconhecido ou vazio cai no padrão (estudio).
    """
    id_layout = LAYOUTS_RENOMEADOS.get(id_layout, id_layout)
    return LAYOUTS.get(id_layout or LAYOUT_PADRAO, LAYOUTS[LAYOUT_PADRAO])


__all__ = ["Layout", "Paineis", "PAINEIS_EXTRAS", "LAYOUTS", "LAYOUT_PADRAO", "obter_layout"]
