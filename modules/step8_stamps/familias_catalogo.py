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
Carregador offline do catálogo taxonômico e dos ícones de famílias de aves
para a página de Taxonomia do iBirder Stamps (``assets/stamps_familias/``).

Sem Qt: funções puras testáveis offline.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from core.paths import APP_DIR

SUBPASTA_FAMILIAS = "stamps_familias"
ARQUIVO_CATALOGO = "catalogo.json"
_EXTENSOES_ICONES = {".webp", ".svg", ".png"}


def _pasta_familias(assets_dir=None) -> Path:
    raiz = Path(assets_dir) if assets_dir is not None else (APP_DIR / "assets")
    return raiz / SUBPASTA_FAMILIAS


def carregar_catalogo_familias(assets_dir=None) -> dict:
    """Lê ``assets/stamps_familias/catalogo.json`` ou devolve ``{}`` se ausente."""
    caminho = _pasta_familias(assets_dir) / ARQUIVO_CATALOGO
    if not caminho.is_file():
        return {}
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def carregar_assets_familias(assets_dir=None) -> Dict[str, bytes]:
    """
    Devolve o dicionário ``{"/assets/familias_catalogo.json": ..., "/assets/familias/<arq>": ...}``
    pronto para o bundle do Cloudflare Workers Static Assets.
    Retorna ``{}`` quando a subpasta não existir sob um ``assets_dir`` customizado.
    """
    pasta = _pasta_familias(assets_dir)
    if not pasta.is_dir():
        return {}

    arquivos: Dict[str, bytes] = {}
    caminho_cat = pasta / ARQUIVO_CATALOGO
    if caminho_cat.is_file():
        arquivos["/assets/familias_catalogo.json"] = caminho_cat.read_bytes()

    for item in sorted(pasta.iterdir()):
        if not item.is_file():
            continue
        if item.suffix.lower() not in _EXTENSOES_ICONES:
            continue
        arquivos[f"/assets/familias/{item.name}"] = item.read_bytes()
    return arquivos
