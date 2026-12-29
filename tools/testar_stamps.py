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
Teste real do iBirder Stamps contra uma conta da Cloudflare (sem abrir a interface).

Por padrão executa apenas leitura (valida o token, descobre a conta e consulta o subdomínio
``*.workers.dev``). Com ``--publicar``, cria ou atualiza um álbum de teste usando uma pasta
temporária (sem alterar o álbum real do usuário), publica uma figurinha sintética WebP sem GPS
e faz GET real para confirmar HTTP 200 e ausência de coordenadas.

Uso (na pasta do iBirder):
    python tools/testar_stamps.py
    python tools/testar_stamps.py --publicar --subdominio meu-sub --album ibirder-stamps-teste

A chave é lida de ``CLOUDFLARE_API_TOKEN`` ou do ``config.json`` local.
Todos os segredos são mascarados com ``core.logger.mascarar_segredos`` antes de exibir
ou gravar em ``tools/relatorio_stamps.txt``.
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from core import http  # noqa: E402
from core.config import carregar_config  # noqa: E402
from core.logger import atualizar_segredos, mascarar_segredos  # noqa: E402
from modules.step8_stamps import cloudflare_client as cf  # noqa: E402
from modules.step8_stamps import stamps_album  # noqa: E402

RELATORIO = RAIZ / "tools" / "relatorio_stamps.txt"
_linhas = []


def out(msg=""):
    limpa = mascarar_segredos(str(msg))
    print(limpa)
    _linhas.append(limpa)


def _salvar_relatorio():
    RELATORIO.write_text("\n".join(_linhas) + "\n", encoding="utf-8")


def _criar_foto_teste(destino: Path) -> Path:
    img = Image.new("RGB", (640, 480), color=(15, 118, 110))
    exif = Image.Exif()
    gps = exif.get_ifd(0x8825)
    gps[1] = "S"
    gps[2] = (23.0, 33.0, 1.0)
    gps[3] = "W"
    gps[4] = (46.0, 38.0, 2.0)
    img.save(destino, format="JPEG", quality=88, exif=exif)
    return destino


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Valida a integração real do iBirder Stamps com a Cloudflare."
    )
    parser.add_argument(
        "--publicar",
        action="store_true",
        help="Cria/atualiza um álbum temporário, envia 1 figurinha sintética e verifica HTTP 200.",
    )
    parser.add_argument(
        "--subdominio",
        default="",
        help="Subdomínio *.workers.dev desejado caso a conta ainda não tenha um.",
    )
    parser.add_argument(
        "--album",
        default="ibirder-stamps-teste",
        help="Nome (slug) do Worker/álbum de teste (padrão: ibirder-stamps-teste).",
    )
    args = parser.parse_args(argv)

    cfg = carregar_config()
    token = (os.environ.get("CLOUDFLARE_API_TOKEN") or cfg.get("cloudflare_api_token") or "").strip()
    atualizar_segredos({**cfg, "cloudflare_api_token": token})

    if not token:
        out("Nenhuma chave encontrada. Defina CLOUDFLARE_API_TOKEN ou configure no iBirder.")
        _salvar_relatorio()
        return 1

    try:
        out("=== Diagnóstico iBirder Stamps (Cloudflare) ===")
        info = cf.verificar_token_e_conta(token)
        out(f"Token ativo | Conta: {info['account_name']} ({info['account_id']})")
        sub = info["subdominio"] or "(ainda não criado)"
        out(f"Subdomínio *.workers.dev: {sub}")

        if not args.publicar:
            out("Modo somente leitura concluído. Use --publicar para testar envio completo.")
            _salvar_relatorio()
            return 0

        sub_alvo = args.subdominio or info["subdominio"] or cfg.get("cloudflare_subdomain") or ""
        if not sub_alvo:
            out("Informe --subdominio para criar o subdomínio *.workers.dev nesta conta.")
            _salvar_relatorio()
            return 1

        sub_real = cf.garantir_subdominio(token, info["account_id"], sub_alvo)
        album_slug = cf.normalizar_slug(args.album, padrao="ibirder-stamps-teste")

        with tempfile.TemporaryDirectory(prefix="ibirder_stamps_teste_") as tmp:
            pasta = Path(tmp)
            foto = _criar_foto_teste(pasta / "teste_gps.jpg")
            pasta_album = pasta / "stamps"
            item = stamps_album.adicionar_figurinha(
                pasta_album,
                foto,
                {
                    "nome_cientifico": "Turdus rufiventris",
                    "nome_comum": "Sabiá-laranjeira",
                    "municipio": "Curitiba",
                    "estado": "PR",
                    "bioma": "Mata Atlântica",
                },
                nota="Publicação de diagnóstico sem GPS.",
            )
            arquivos = stamps_album.gerar_arquivos_album(
                pasta_album,
                titulo="Diagnóstico iBirder Stamps",
                autor="Teste",
                noindex=True,
            )
            res = cf.publicar_ativos_estaticos(
                token,
                info["account_id"],
                album_slug,
                arquivos,
                progresso=out,
            )

        url = cf.url_album(album_slug, sub_real)
        out(f"Publicado: {url} ({res['arquivos_enviados']}/{res['arquivos_total']} arquivo(s) enviados)")

        sess = http.get_session()
        r_html = sess.get(url, timeout=20)
        out(f"GET {url} -> HTTP {r_html.status_code}")
        r_json = sess.get(f"{url}dados/album.json", timeout=20)
        out(f"GET {url}dados/album.json -> HTTP {r_json.status_code}")
        texto_json = r_json.text if r_json.status_code == 200 else ""
        sem_gps = "latitude" not in texto_json and "longitude" not in texto_json
        out(f"Figurinha #{item['numero']:03d} ({item['id']}) | Sem GPS no album.json: {sem_gps}")

        ok = r_html.status_code == 200 and r_json.status_code == 200 and sem_gps
        out(f"Resultado: {'SUCESSO' if ok else 'FALHA'}")
        _salvar_relatorio()
        return 0 if ok else 1

    except cf.ErroCloudflare as e:
        out(f"ERRO Cloudflare: {e}")
    except Exception as e:
        out(f"ERRO inesperado: {e}")
    _salvar_relatorio()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
