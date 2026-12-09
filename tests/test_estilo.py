"""
Revisão de estilos de 08/12/2026 (itens 3 e 12): nenhum texto abaixo de 12 px e itálico só no
nome científico. Varre o código de core/ e ui/ (QSS e HTML escritos como texto); sem Qt.
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RE_TAMANHO = re.compile(r"font-size:\s*(\d+)px")
RE_ITALICO = re.compile(r"font-style:\s*italic")
# Seletores em que o itálico marca nome científico (convenção da nomenclatura binomial)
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
    """Seletor da regra QSS que contém a posição (texto entre o '}' anterior e o '{')."""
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
    assert not fora, "Itálico fora de nome científico:\n" + "\n".join(fora)
