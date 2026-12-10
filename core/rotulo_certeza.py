"""
Certeza da identificação em palavras, pela origem (revisão de estilos de 08/12/2026, item 6;
opção D9a aprovada em 09/12/2026).

A confiança da IA local não discrimina acerto (medido em 14/11/2026), então o rótulo diz de onde
veio a identificação, e o percentual vai pequeno ao lado, sem casa decimal. Sem Qt.
"""

LIMIAR_SUGESTAO = 0.30  # o mesmo de modules/step1_identity/id_worker.py
# Abaixo disto o próprio worker trata a espécie do iNaturalist como incerta (LIMIAR_INAT_ESPECIE).
LIMIAR_CONFIRMA_NUVEM = 0.70


def formatar_percentual(confianca):
    """0.943 -> "94%" (inteiro, sem ponto nem vírgula)."""
    return f"{int((confianca or 0.0) * 100 + 0.5)}%"


def origem_do_modelo(modelo_ia):
    """"nuvem" se o resultado veio do iNaturalist ou do Google Vision; senão "local"."""
    return "nuvem" if "nuvem" in (modelo_ia or "").lower() else "local"


def rotulo_certeza(confianca, origem, nivel=None):
    """
    (rótulo, percentual) da identificação.
    origem: "local" ou "nuvem"; nivel: nome do rank quando a identificação parou acima de
    espécie ("gênero", "família", "ordem").
    """
    numero = formatar_percentual(confianca)
    if nivel:
        return f"Só até o nível de {nivel}", numero
    if origem == "nuvem":
        if (confianca or 0.0) >= LIMIAR_CONFIRMA_NUVEM:
            return "Confirmada pela nuvem", numero
        return "Sugestão da nuvem a conferir", numero
    if (confianca or 0.0) < LIMIAR_SUGESTAO:
        return "Inconclusiva", numero
    return "Sugestão a conferir", numero


_NOMES_RANK = {"genero": "gênero", "familia": "família", "ordem": "ordem"}


def html_certeza(dados):
    """
    (html, tooltip) da linha de certeza da etapa 1, a partir do resultado do worker: rótulo pela
    origem em destaque e o percentual pequeno; o nome do modelo fica só no tooltip.
    """
    dados = dados or {}
    modelo = dados.get("modelo_ia") or ""
    rotulo, numero = rotulo_certeza(dados.get("confianca", 0.0), origem_do_modelo(modelo),
                                    _NOMES_RANK.get(dados.get("rank")))
    if "google" in modelo.lower():
        # O Google Vision não dá nota por espécie (o worker usa uma constante): sem percentual.
        rotulo = "Sugestão da nuvem a conferir"
        html = f'<span style="color: var(--texto); font-weight: 600; font-size: 13px;">{rotulo}</span>'
        return html, f"Sugestão de {modelo}, sem nota de certeza."
    html = (f'<span style="color: var(--texto); font-weight: 600; font-size: 13px;">{rotulo}</span>'
            f'&nbsp;&nbsp;<span style="color: var(--texto_secundario); font-size: 12px;">{numero}</span>')
    dica = f"Certeza de {numero} segundo {modelo}." if modelo else f"Certeza de {numero}."
    return html, dica
