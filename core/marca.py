"""
Arquivos da marca iBirder (rebranding de 08/12/2026; kit em assets/marca/). Sem Qt.

O logo segue o modo (claro/escuro), não a paleta; no Alto contraste usa a versão de uma cor.
Mínimos do kit: logo horizontal com 160 px de largura, vertical com 120 px; abaixo, só o símbolo.
"""

PASTA = "marca"
ICONE_ICO = f"{PASTA}/ibirder.ico"
ICONE_SVG = f"{PASTA}/ibirder_icone_app.svg"
PINO_MAPA = f"{PASTA}/ibirder_pino_mapa.svg"
LARGURA_MINIMA = {"horizontal": 160, "vertical": 120}
# Proporção (largura / altura) do lockup horizontal sem slogan (viewBox 554.657 x 150)
PROPORCAO_HORIZONTAL = 554.657 / 150


def arquivo_logo(tema, variante="horizontal"):
    """
    Caminho relativo a assets/ do logo para o tema (core.temas.Tema).
    variante: "horizontal" (cabeçalho, manual), "vertical" (Sobre, boas-vindas) ou "simbolo".
    """
    contraste = tema.id == "contraste"
    if variante == "simbolo":
        if contraste and not tema.escuro:
            return f"{PASTA}/ibirder_simbolo_1cor_preto.svg"
        return f"{PASTA}/ibirder_simbolo{'_escuro' if tema.escuro else ''}.svg"
    if variante not in ("horizontal", "vertical"):
        raise ValueError(f"variante de logo desconhecida: {variante}")
    if contraste:
        return f"{PASTA}/ibirder_lockup_{variante}_1cor_{'branco' if tema.escuro else 'preto'}.svg"
    return f"{PASTA}/ibirder_lockup_{variante}_sem_slogan_{'escuro' if tema.escuro else 'claro'}.svg"


def altura_para_largura_minima(variante="horizontal"):
    """Menor altura (px inteiros) em que o lockup horizontal atinge a largura mínima do kit."""
    import math
    return math.ceil(LARGURA_MINIMA[variante] / PROPORCAO_HORIZONTAL)
