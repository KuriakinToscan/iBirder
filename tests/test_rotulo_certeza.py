"""Certeza da identificação dita pela origem (revisão de estilos, item 6; D9a, 09/12/2026)."""
from core.rotulo_certeza import formatar_percentual, rotulo_certeza


def test_local_acima_do_limiar_e_sugestao_a_conferir():
    assert rotulo_certeza(0.943, "local") == ("Sugestão a conferir", "94%")


def test_nuvem_confirma():
    assert rotulo_certeza(0.943, "nuvem") == ("Confirmada pela nuvem", "94%")


def test_abaixo_do_limiar_e_inconclusiva():
    assert rotulo_certeza(0.12, "local") == ("Inconclusiva", "12%")


def test_nuvem_com_pouca_certeza_nao_confirma():
    assert rotulo_certeza(0.12, "nuvem") == ("Sugestão da nuvem a conferir", "12%")


def test_taxon_acima_de_especie_diz_o_nivel():
    assert rotulo_certeza(0.81, "local", nivel="gênero") == ("Só até o nível de gênero", "81%")


def test_percentual_sem_casa_decimal_nem_ponto():
    assert formatar_percentual(0.9449) == "94%"
    assert "." not in formatar_percentual(0.123) and "," not in formatar_percentual(0.123)
    assert formatar_percentual(None) == "0%"


def test_origem_pelo_modelo():
    from core.rotulo_certeza import origem_do_modelo
    assert origem_do_modelo("iNaturalist API (Nuvem)") == "nuvem"
    assert origem_do_modelo("Google Vision API (Nuvem)") == "nuvem"
    assert origem_do_modelo("BioCLIP (Local)") == "local"
    assert origem_do_modelo(None) == "local"


def test_html_da_certeza_pela_origem_com_modelo_no_tooltip():
    from core.rotulo_certeza import html_certeza
    html, dica = html_certeza({"confianca": 0.943, "modelo_ia": "BioCLIP (Local)"})
    assert "Sugestão a conferir" in html and "94%" in html
    assert "BioCLIP" not in html and "94.3" not in html
    assert "BioCLIP (Local)" in dica


def test_html_da_certeza_no_nivel_de_genero_e_inconclusiva():
    from core.rotulo_certeza import html_certeza
    html, _ = html_certeza({"confianca": 0.8, "rank": "genero", "modelo_ia": "BioCLIP (Local)"})
    assert "Só até o nível de gênero" in html
    html, _ = html_certeza({"confianca": 0.1, "status_msg": "Baixa confiança"})
    assert "Inconclusiva" in html
