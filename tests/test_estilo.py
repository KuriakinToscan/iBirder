"""
RevisÃ£o de estilos de 08/12/2026 (itens 3 e 12): nenhum texto abaixo de 12 px e itÃ¡lico sÃ³ no
nome cientÃ­fico. Varre o cÃ³digo de core/ e ui/ (QSS e HTML escritos como texto); sem Qt.
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RE_TAMANHO = re.compile(r"font-size:\s*(\d+)px")
RE_ITALICO = re.compile(r"font-style:\s*italic")
# Seletores em que o itÃ¡lico marca nome cientÃ­fico (convenÃ§Ã£o da nomenclatura binomial)
SELETORES_NOME_CIENTIFICO = ("sci-name-input", "QPushButton.chip")


def _arquivos():
    for pasta in ("core", "ui"):
        yield from sorted((RAIZ / pasta).rglob("*.py"))


def test_sem_fonte_menor_que_12():
    pequenas = []
    for arq in _arquivos():
        for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
            for m in RE_TAMANHO.finditer(linha):
                if int(m.group(1)) < 12:
                    pequenas.append(f"{arq.relative_to(RAIZ)}:{n} ({m.group(1)} px)")
    assert not pequenas, "Texto abaixo de 12 px:\n" + "\n".join(pequenas)


def _seletor_antes(texto, pos):
    """Seletor da regra QSS que contÃ©m a posiÃ§Ã£o (texto entre o '}' anterior e o '{')."""
    abre = texto.rfind("{", 0, pos)
    fecha = texto.rfind("}", 0, abre)
    return texto[fecha + 1:abre] if abre >= 0 else ""


def test_italico_so_em_nome_cientifico():
    fora = []
    for arq in _arquivos():
        texto = arq.read_text(encoding="utf-8")
        for m in RE_ITALICO.finditer(texto):
            seletor = _seletor_antes(texto, m.start())
            if not any(s in seletor for s in SELETORES_NOME_CIENTIFICO):
                linha = texto.count("\n", 0, m.start()) + 1
                fora.append(f"{arq.relative_to(RAIZ)}:{linha}")
    assert not fora, "ItÃ¡lico fora de nome cientÃ­fico:\n" + "\n".join(fora)


# Item 9 e 12: rÃ³tulos em linguagem comum, maiÃºscula sÃ³ na primeira palavra (e em nome prÃ³prio)
RE_TEXTO_WIDGET = re.compile(r"""(?:QPushButton|QLabel|QCheckBox|QRadioButton|QGroupBox|setText|_titulo|_format_nome_ave)\(\s*f?"([^"{}]+)\"""")
NOMES_PROPRIOS = {"WikiAves", "eBird", "Google", "Lens", "iNaturalist", "iBirder", "Ctrl", "IUCN", "CITES", "IA",

                  "OpenStreetMap", "IBGE", "Brasil", "Windows", "Explorer", "Explorador", "EXIF", "XMP", "GPS", "API", "OK",
                  "MMA", "Darwin", "Core", "BioCLIP", "Vision", "Token", "ICMBio", "GitHub", "Lightroom", "IPTC", "Foco", "Trilha"}

                  "OpenStreetMap", "IBGE", "Brasil", "Windows", "Explorer", "EXIF", "XMP", "GPS", "API", "OK",
                  "MMA", "Darwin", "Core", "BioCLIP", "Vision", "Token", "ICMBio", "GitHub", "Lightroom", "IPTC",
                  "Foco", "Trilha", "Stamps", "Cloudflare", "Workers"}

ROTULOS_ANTIGOS = ("Imagem Pesquisada", "Imagem ReferÃªncia", "Resultados da AnÃ¡lise", "Abrir Fonte",
                   "Gravar Dados na Fotografia", "SEU TRABALHO", "SUA FOTO")


def _textos_de_widget():
    for arq in _arquivos():
        if arq.parts[-2] != "ui" and "ui" not in arq.parts:
            continue
        for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
            for m in RE_TEXTO_WIDGET.finditer(linha):
                yield f"{arq.relative_to(RAIZ)}:{n}", m.group(1)


def test_rotulos_antigos_sairam():
    restantes = [f"{onde}: {t}" for onde, t in _textos_de_widget() if any(a in t for a in ROTULOS_ANTIGOS)]
    assert not restantes, "\n".join(restantes)
    fonte = (RAIZ / "ui" / "janela_principal.py").read_text(encoding="utf-8")
    assert 'QPushButton("Gravar na foto")' in fonte
    assert 'QPushButton("Ver origem da foto")' in fonte


def test_sem_title_case_nem_caixa_alta():
    errados = []
    for onde, texto in _textos_de_widget():
        palavras = re.findall(r"[A-Za-zÃ€-Ã¿]+", re.sub(r"<[^>]+>", "", texto))
        # SÃ³ rÃ³tulos (atÃ© 6 palavras, sem frase seguida de outra): frase longa tem maiÃºscula legÃ­tima
        if len(palavras) < 2 or len(palavras) > 6 or re.search(r"[.?!]\s", texto):
            continue
        maiusculas = [p for p in palavras[1:] if p[0].isupper() and p not in NOMES_PROPRIOS]
        caixa_alta = [p for p in palavras if len(p) > 3 and p.isupper() and p not in NOMES_PROPRIOS]
        if maiusculas or caixa_alta:
            errados.append(f"{onde}: {texto}")
    assert not errados, "MaiÃºscula fora do inÃ­cio ou de nome prÃ³prio:\n" + "\n".join(errados)


# Item 10: links para sites externos com aparÃªncia de link (Ã­cone de "abre fora"), separados das aÃ§Ãµes
BOTOES_EXTERNOS = ("btn_wiki", "btn_ebird", "btn_google", "btn_google_lens", "btn_fonte")


def test_links_externos_sao_discretos():
    fonte = (RAIZ / "ui" / "janela_principal.py").read_text(encoding="utf-8")
    for nome in BOTOES_EXTERNOS:
        assert re.search(rf"self\.{nome}\.setProperty\(\"class\", \"btn-link\"\)", fonte) or \
            re.search(rf"for \w+ in \([^)]*self\.{nome}\b[^)]*\):\s*\n\s*\w+\.setProperty\(\"class\", \"btn-link\"\)", fonte), \
            f"{nome} sem a classe btn-link"
    assert "self._obter_caminho_asset(\"icon_externo.svg\")" in fonte
    assert (RAIZ / "assets" / "icon_externo.svg").exists()


def test_link_desabilitado_fica_transparente():
    from core.style_manager import QSS_GLOBAL
    assert "QPushButton.btn-link:disabled" in QSS_GLOBAL


def test_lens_desabilitado_explica_o_motivo():
    fonte = (RAIZ / "ui" / "janela_principal.py").read_text(encoding="utf-8")
    assert "self.btn_google_lens.setToolTip(" in fonte


