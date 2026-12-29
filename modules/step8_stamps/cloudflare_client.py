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
Cliente REST da Cloudflare Workers Static Assets para o iBirder Stamps.

Permite que o próprio usuário crie e atualize o álbum online na conta gratuita da Cloudflare
(sem cartão, até 20.000 arquivos e tráfego ilimitado para arquivos estáticos), sem instalar
Node.js, Wrangler ou Git.

Fluxo de publicação (Direct Upload REST API):
  1. GET  /user/tokens/verify e GET /accounts (valida token e descobre account_id)
  2. GET/PUT /accounts/{id}/workers/subdomain (garante subdomínio *.workers.dev)
  3. POST /accounts/{id}/workers/scripts/{nome}/assets-upload-session (manifesto incremental)
  4. POST /accounts/{id}/workers/assets/upload?base64=true (envia só arquivos faltantes)
  5. PUT  /accounts/{id}/workers/scripts/{nome} (publica Worker estático atomicamente)
  6. POST /accounts/{id}/workers/scripts/{nome}/subdomain (ativa URL HTTPS pública)

Sem Qt: funções puras e chamadas HTTP facilmente testáveis offline.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import mimetypes
import re
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Callable, Dict, Optional

from core import http

CF_API_BASE = "https://api.cloudflare.com/client/v4"
URL_CADASTRO_CLOUDFLARE = "https://dash.cloudflare.com/sign-up"
URL_TOKENS_CLOUDFLARE = "https://dash.cloudflare.com/profile/api-tokens"
PERMISSOES_TOKEN = [{"key": "workers_scripts", "type": "edit"}]

LIMITE_ARQUIVOS_FREE = 20_000
LIMITE_ARQUIVO_BYTES = 25 * 1024 * 1024
TIMEOUT_PADRAO = 30

_RE_SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])$")

_MIMES_EXPLICITOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
    ".ttf": "font/ttf",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}


class ErroCloudflare(Exception):
    """Falha na comunicação com a Cloudflare; mensagem pronta para o usuário (sem expor tokens)."""


def url_criar_token(nome_token: str = "iBirder Stamps") -> str:
    """
    Monta a URL oficial de modelo (Template URL) da Cloudflare já com a permissão mínima
    (Workers Scripts: Edit) e o nome do token preenchidos.
    """
    permissoes = urllib.parse.quote(json.dumps(PERMISSOES_TOKEN, separators=(",", ":")), safe="")
    nome = urllib.parse.quote(nome_token, safe="")
    return (
        f"{URL_TOKENS_CLOUDFLARE}?permissionGroupKeys={permissoes}"
        f"&accountId=*&zoneId=all&name={nome}"
    )


def normalizar_slug(texto: str, padrao: str = "") -> str:
    """
    Normaliza um texto para identificador válido de subdomínio/Worker Cloudflare
    (3 a 63 caracteres: letras minúsculas, dígitos e hífens; sem hífen nas pontas).
    """
    bruto = (texto or "").strip() or padrao
    sem_acentos = unicodedata.normalize("NFKD", bruto)
    sem_acentos = "".join(c for c in sem_acentos if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9-]+", "-", sem_acentos.lower())
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    if not _RE_SLUG.match(slug):
        raise ErroCloudflare(
            "Use de 3 a 63 caracteres com letras minúsculas, números ou hífen "
            "(começando e terminando com letra ou número)."
        )
    return slug


def url_album(nome_album: str, subdominio: str) -> str:
    """URL pública HTTPS do álbum no workers.dev, ou string vazia se faltar dado."""
    album = (nome_album or "").strip().lower()
    sub = (subdominio or "").strip().lower()
    if not album or not sub:
        return ""
    return f"https://{album}.{sub}.workers.dev/"


def hash_ativo(conteudo: bytes, caminho: str) -> str:
    """Hash hexadecimal de 32 caracteres (base64 + extensão sem ponto) exigido pela Cloudflare."""
    ext = Path(caminho).suffix.lstrip(".").lower()
    carga = base64.b64encode(conteudo).decode("ascii") + ext
    return hashlib.sha256(carga.encode("utf-8")).hexdigest()[:32]


def _tipo_mime(caminho: str) -> str:
    ext = Path(caminho).suffix.lower()
    if ext in _MIMES_EXPLICITOS:
        return _MIMES_EXPLICITOS[ext]
    tipo, _ = mimetypes.guess_type(caminho)
    return tipo or "application/octet-stream"


def _sessao(session):
    return session if session is not None else http.get_session()


def _headers(token: str) -> Dict[str, str]:
    token_limpo = (token or "").strip()
    if not token_limpo:
        raise ErroCloudflare("Informe a chave de acesso (token) da Cloudflare.")
    return {"Authorization": f"Bearer {token_limpo}"}


def _ler_json(resp) -> dict:
    try:
        dados = resp.json()
        return dados if isinstance(dados, dict) else {}
    except ValueError:
        return {}


def _extrair_erro(resp) -> str:
    dados = _ler_json(resp)
    erros = dados.get("errors") or []
    detalhe = ""
    if isinstance(erros, list) and erros:
        primeiro = erros[0]
        if isinstance(primeiro, dict):
            detalhe = str(primeiro.get("message") or "").strip()
    status = getattr(resp, "status_code", 0)
    if status == 401:
        return "Chave da Cloudflare inválida ou expirada. Gere uma nova chave e tente novamente."
    if status == 403:
        return "A chave da Cloudflare não tem permissão de edição em Workers Scripts."
    if status == 409:
        return f"Esse endereço já está em uso na Cloudflare. Escolha outro nome.{f' ({detalhe})' if detalhe else ''}"
    if status == 429:
        return "A Cloudflare limitou temporariamente as requisições. Aguarde alguns segundos e tente de novo."
    if detalhe:
        return f"A Cloudflare recusou a operação (HTTP {status}): {detalhe}"
    return f"Falha na comunicação com a Cloudflare (HTTP {status})."


def obter_subdominio(token: str, account_id: str, session=None) -> str:
    """Consulta o subdomínio *.workers.dev da conta. Retorna '' se ainda não existir."""
    sess = _sessao(session)
    resp = sess.get(
        f"{CF_API_BASE}/accounts/{account_id}/workers/subdomain",
        headers=_headers(token),
        timeout=TIMEOUT_PADRAO,
    )
    if resp.status_code == 404:
        return ""
    if resp.status_code >= 400:
        # Algumas contas novas retornam 400/10007 enquanto não há subdomínio criado
        dados = _ler_json(resp)
        codigos = {e.get("code") for e in (dados.get("errors") or []) if isinstance(e, dict)}
        if 10007 in codigos:
            return ""
        raise ErroCloudflare(_extrair_erro(resp))
    dados = _ler_json(resp)
    return str((dados.get("result") or {}).get("subdomain") or "").strip()


def verificar_token_e_conta(token: str, session=None) -> dict:
    """
    Valida a chave da Cloudflare, descobre automaticamente o account_id/nome da conta
    e verifica se já existe subdomínio *.workers.dev configurado.
    """
    headers = _headers(token)
    sess = _sessao(session)

    resp_verify = sess.get(f"{CF_API_BASE}/user/tokens/verify", headers=headers, timeout=TIMEOUT_PADRAO)
    if resp_verify.status_code >= 400:
        raise ErroCloudflare(_extrair_erro(resp_verify))
    dados_verify = _ler_json(resp_verify)
    status_token = (dados_verify.get("result") or {}).get("status", "")
    if not dados_verify.get("success") or status_token != "active":
        raise ErroCloudflare("A chave da Cloudflare não está ativa. Gere uma nova chave e tente novamente.")

    resp_contas = sess.get(f"{CF_API_BASE}/accounts", headers=headers, timeout=TIMEOUT_PADRAO)
    if resp_contas.status_code >= 400:
        raise ErroCloudflare(_extrair_erro(resp_contas))
    dados_contas = _ler_json(resp_contas)
    contas = [
        {"id": str(c.get("id") or ""), "name": str(c.get("name") or "")}
        for c in (dados_contas.get("result") or [])
        if isinstance(c, dict) and c.get("id")
    ]
    if not contas:
        raise ErroCloudflare(
            "Nenhuma conta Cloudflare foi retornada por essa chave. "
            "Confirme se ela inclui acesso à sua conta e a permissão Workers Scripts: Edit."
        )

    principal = contas[0]
    subdominio = obter_subdominio(token, principal["id"], session=sess)
    return {
        "valido": True,
        "account_id": principal["id"],
        "account_name": principal["name"],
        "subdominio": subdominio,
        "contas": contas,
    }


def garantir_subdominio(token: str, account_id: str, subdominio_desejado: str, session=None) -> str:
    """
    Mantém o subdomínio *.workers.dev já existente na conta ou cria um novo com o nome pedido.
    """
    sess = _sessao(session)
    existente = obter_subdominio(token, account_id, session=sess)
    if existente:
        logging.info(f"[Stamps] Subdomínio Cloudflare já existente: {existente}.workers.dev")
        return existente

    slug = normalizar_slug(subdominio_desejado)
    resp = sess.put(
        f"{CF_API_BASE}/accounts/{account_id}/workers/subdomain",
        headers=_headers(token),
        json={"subdomain": slug},
        timeout=TIMEOUT_PADRAO,
    )
    if resp.status_code >= 400:
        raise ErroCloudflare(_extrair_erro(resp))
    dados = _ler_json(resp)
    criado = str((dados.get("result") or {}).get("subdomain") or slug).strip()
    logging.info(f"[Stamps] Subdomínio Cloudflare criado: {criado}.workers.dev")
    return criado


def _validar_arquivos(arquivos: Dict[str, bytes]) -> None:
    if not arquivos:
        raise ErroCloudflare("Nenhum arquivo foi gerado para publicar no álbum.")
    if len(arquivos) > LIMITE_ARQUIVOS_FREE:
        raise ErroCloudflare(
            f"O álbum tem {len(arquivos)} arquivos, acima do limite gratuito de "
            f"{LIMITE_ARQUIVOS_FREE} arquivos da Cloudflare."
        )
    for caminho, conteudo in arquivos.items():
        if not caminho.startswith("/"):
            raise ErroCloudflare(f"Caminho inválido no manifesto do álbum: {caminho}")
        if len(conteudo) > LIMITE_ARQUIVO_BYTES:
            raise ErroCloudflare(
                f"O arquivo {caminho} ultrapassa o limite de 25 MiB por arquivo da Cloudflare."
            )


def publicar_ativos_estaticos(
    token: str,
    account_id: str,
    nome_worker: str,
    arquivos: Dict[str, bytes],
    progresso: Optional[Callable[[str], None]] = None,
    session=None,
) -> dict:
    """
    Publica um site estático completo no Cloudflare Workers Static Assets usando upload
    incremental por hash (sem script de servidor).
    """
    def avisar(texto: str) -> None:
        if progresso:
            progresso(texto)

    worker = normalizar_slug(nome_worker)
    _validar_arquivos(arquivos)
    headers = _headers(token)
    sess = _sessao(session)

    manifesto = {}
    por_hash = {}
    for caminho, conteudo in arquivos.items():
        h = hash_ativo(conteudo, caminho)
        manifesto[caminho] = {"hash": h, "size": len(conteudo)}
        por_hash[h] = (caminho, conteudo)

    avisar("Preparando publicação incremental na Cloudflare...")
    resp_sessao = sess.post(
        f"{CF_API_BASE}/accounts/{account_id}/workers/scripts/{worker}/assets-upload-session",
        headers=headers,
        json={"manifest": manifesto},
        timeout=TIMEOUT_PADRAO,
    )
    if resp_sessao.status_code >= 400:
        raise ErroCloudflare(_extrair_erro(resp_sessao))
    resultado_sessao = _ler_json(resp_sessao).get("result") or {}
    upload_jwt = str(resultado_sessao.get("jwt") or "").strip()
    buckets = resultado_sessao.get("buckets") or []
    if not upload_jwt:
        raise ErroCloudflare("A Cloudflare não retornou o token temporário de envio.")

    total_enviados = sum(len(b) for b in buckets)
    if not buckets:
        completion_jwt = upload_jwt
        avisar("Arquivos já atualizados no servidor. Finalizando publicação...")
    else:
        completion_jwt = ""
        headers_upload = {"Authorization": f"Bearer {upload_jwt}"}
        for indice, bucket in enumerate(buckets, start=1):
            avisar(f"Enviando lote {indice} de {len(buckets)} ({total_enviados} arquivo(s) novos)...")
            partes = []
            for h in bucket:
                if h not in por_hash:
                    raise ErroCloudflare(f"Arquivo esperado pelo servidor não encontrado localmente ({h}).")
                caminho, conteudo = por_hash[h]
                b64 = base64.b64encode(conteudo).decode("ascii")
                partes.append((h, (h, b64, _tipo_mime(caminho))))
            resp_upload = sess.post(
                f"{CF_API_BASE}/accounts/{account_id}/workers/assets/upload?base64=true",
                headers=headers_upload,
                files=partes,
                timeout=max(TIMEOUT_PADRAO, 60),
            )
            if resp_upload.status_code >= 400:
                raise ErroCloudflare(_extrair_erro(resp_upload))
            jwt_retorno = str((_ler_json(resp_upload).get("result") or {}).get("jwt") or "").strip()
            if jwt_retorno:
                completion_jwt = jwt_retorno
        if not completion_jwt:
            raise ErroCloudflare("Envio concluído sem confirmação final da Cloudflare. Tente novamente.")

    avisar("Ativando nova versão do álbum...")
    metadata = {
        "assets": {
            "jwt": completion_jwt,
            "config": {
                "html_handling": "auto-trailing-slash",
                "not_found_handling": "single-page-application",
            },
        }
    }
    resp_worker = sess.put(
        f"{CF_API_BASE}/accounts/{account_id}/workers/scripts/{worker}",
        headers=headers,
        files={"metadata": (None, json.dumps(metadata), "application/json")},
        timeout=TIMEOUT_PADRAO,
    )
    if resp_worker.status_code >= 400:
        raise ErroCloudflare(_extrair_erro(resp_worker))

    resp_sub = sess.post(
        f"{CF_API_BASE}/accounts/{account_id}/workers/scripts/{worker}/subdomain",
        headers=headers,
        json={"enabled": True},
        timeout=TIMEOUT_PADRAO,
    )
    if resp_sub.status_code >= 400:
        raise ErroCloudflare(_extrair_erro(resp_sub))

    logging.info(f"[Stamps] Worker estático '{worker}' publicado ({len(arquivos)} arquivos; {total_enviados} novos).")
    return {
        "worker": worker,
        "arquivos_total": len(arquivos),
        "arquivos_enviados": total_enviados,
    }


def configurar_espaco_servidor(
    token: str,
    subdominio_desejado: str,
    nome_album: str,
    titulo_album: str = "Meu álbum de aves",
    autor: str = "",
    noindex: bool = True,
    pasta_local=None,
    capa_estilo: str = "mosaico",
    capa_legenda: Optional[str] = None,
    progresso: Optional[Callable[[str], None]] = None,
    session=None,
) -> dict:
    """
    Fluxo completo de criação/ativação do espaço do álbum na Cloudflare:
    valida o token, descobre a conta, garante o subdomínio workers.dev, gera o pacote
    inicial do álbum e publica no servidor.
    """
    from modules.step8_stamps import stamps_album

    def avisar(texto: str) -> None:
        if progresso:
            progresso(texto)

    sess = _sessao(session)
    avisar("Validando chave de acesso e localizando conta Cloudflare...")
    info_conta = verificar_token_e_conta(token, session=sess)
    account_id = info_conta["account_id"]

    avisar("Verificando endereço workers.dev...")
    subdominio = garantir_subdominio(token, account_id, subdominio_desejado, session=sess)
    nome_slug = normalizar_slug(nome_album, padrao="ibirder-stamps")

    avisar("Montando estrutura inicial do iBirder Stamps...")
    pasta = Path(pasta_local) if pasta_local else stamps_album.pasta_stamps()
    arquivos = stamps_album.gerar_arquivos_album(
        pasta,
        titulo=titulo_album or "Meu álbum de aves",
        autor=autor or "",
        noindex=noindex,
        capa_estilo=capa_estilo,
        capa_legenda=capa_legenda,
    )

    resultado = publicar_ativos_estaticos(
        token,
        account_id,
        nome_slug,
        arquivos,
        progresso=progresso,
        session=sess,
    )
    endereco = url_album(nome_slug, subdominio)
    return {
        "account_id": account_id,
        "account_name": info_conta["account_name"],
        "subdominio": subdominio,
        "nome_album": nome_slug,
        "url": endereco,
        "arquivos_total": resultado["arquivos_total"],
        "arquivos_enviados": resultado["arquivos_enviados"],
    }
