"""Testes offline do módulo iBirder Stamps (Cloudflare client, álbum local, privacidade e UI)."""

import base64
import hashlib
import io
import json
import os
import urllib.parse
from dataclasses import fields
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from core import logger
from modules.step7_publicacao import inat_publicador
from modules.step8_stamps import cloudflare_client as cf
from modules.step8_stamps import stamps_album


class _RespFalsa:
    def __init__(self, status_code=200, dados=None):
        self.status_code = status_code
        self._dados = dados if dados is not None else {}

    def json(self):
        return self._dados


class _SessaoFalsa:
    def __init__(self, manipulador):
        self.manipulador = manipulador
        self.chamadas = []

    def get(self, url, **kwargs):
        self.chamadas.append(("GET", url, kwargs))
        return self.manipulador("GET", url, kwargs)

    def post(self, url, **kwargs):
        self.chamadas.append(("POST", url, kwargs))
        return self.manipulador("POST", url, kwargs)

    def put(self, url, **kwargs):
        self.chamadas.append(("PUT", url, kwargs))
        return self.manipulador("PUT", url, kwargs)


def _criar_jpeg_com_gps(caminho: Path, tamanho=(2400, 1600)) -> Path:
    img = Image.new("RGB", tamanho, color=(20, 120, 110))
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientação 90° CW
    exif[0x0132] = "2026:12:25 08:15:30"
    exif_ifd = exif.get_ifd(0x8769)
    exif_ifd[0x9003] = "2026:12:25 08:15:30"
    gps_ifd = exif.get_ifd(0x8825)
    gps_ifd[1] = "S"
    gps_ifd[2] = (23.0, 33.0, 1.0)
    gps_ifd[3] = "W"
    gps_ifd[4] = (46.0, 38.0, 2.0)
    img.save(caminho, format="JPEG", quality=90, exif=exif)
    return caminho


# ------------------------------------------------------- cloudflare_client


def test_url_criar_token_tem_permissao_minima():
    url = cf.url_criar_token("iBirder Stamps")
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    assert parsed.scheme == "https"
    assert parsed.netloc == "dash.cloudflare.com"
    assert json.loads(params["permissionGroupKeys"][0]) == [{"key": "workers_scripts", "type": "edit"}]
    assert params["name"] == ["iBirder Stamps"]
    assert params["accountId"] == ["*"]
    assert params["zoneId"] == ["all"]


@pytest.mark.parametrize("entrada,esperado", [
    ("  Aves João  ", "aves-joao"),
    ("iBirder__Stamps!!", "ibirder-stamps"),
    ("Meu-Álbum-2026", "meu-album-2026"),
])
def test_normalizar_slug_valido(entrada, esperado):
    assert cf.normalizar_slug(entrada) == esperado


@pytest.mark.parametrize("entrada", ["a", "ab", "---", "a" * 64])
def test_normalizar_slug_invalido(entrada):
    with pytest.raises(cf.ErroCloudflare):
        cf.normalizar_slug(entrada)


def test_url_album():
    assert cf.url_album("ibirder-stamps", "aves-joao") == "https://ibirder-stamps.aves-joao.workers.dev/"
    assert cf.url_album("", "aves-joao") == ""
    assert cf.url_album("ibirder-stamps", "") == ""


def test_hash_ativo_matches_cloudflare_rule():
    conteudo = b"<h1>oi</h1>"
    esperado = hashlib.sha256(
        (base64.b64encode(conteudo).decode("ascii") + "html").encode("utf-8")
    ).hexdigest()[:32]
    assert cf.hash_ativo(conteudo, "/index.html") == esperado


def test_verificar_token_e_conta_ok_sem_subdominio():
    def handler(metodo, url, _kw):
        if url.endswith("/user/tokens/verify"):
            return _RespFalsa(200, {"success": True, "result": {"status": "active"}})
        if url.endswith("/accounts"):
            return _RespFalsa(200, {"success": True, "result": [{"id": "acc123", "name": "Conta João"}]})
        if url.endswith("/accounts/acc123/workers/subdomain"):
            return _RespFalsa(404, {"success": False, "errors": [{"code": 10007, "message": "not found"}]})
        raise AssertionError(f"Chamada inesperada: {metodo} {url}")

    info = cf.verificar_token_e_conta("tok_secreto_123", session=_SessaoFalsa(handler))
    assert info["valido"] is True
    assert info["account_id"] == "acc123"
    assert info["account_name"] == "Conta João"
    assert info["subdominio"] == ""


def test_verificar_token_e_conta_codigo_10007_em_http_400():
    def handler(metodo, url, _kw):
        if url.endswith("/user/tokens/verify"):
            return _RespFalsa(200, {"success": True, "result": {"status": "active"}})
        if url.endswith("/accounts"):
            return _RespFalsa(200, {"success": True, "result": [{"id": "acc1", "name": "C1"}]})
        if url.endswith("/workers/subdomain"):
            return _RespFalsa(400, {"success": False, "errors": [{"code": 10007}]})
        raise AssertionError(f"{metodo} {url}")

    assert cf.verificar_token_e_conta("tok_12345678", session=_SessaoFalsa(handler))["subdominio"] == ""


@pytest.mark.parametrize("status_verify,corpo_verify,status_accounts,corpo_accounts,trecho", [
    (200, {"success": True, "result": {"status": "disabled"}}, 200, {}, "não está ativa"),
    (401, {"errors": [{"message": "Invalid token"}]}, 200, {}, "inválida ou expirada"),
    (403, {"errors": [{"message": "Forbidden"}]}, 200, {}, "permissão de edição"),
    (200, {"success": True, "result": {"status": "active"}}, 200, {"result": []}, "Nenhuma conta"),
])
def test_verificar_token_e_conta_erros(status_verify, corpo_verify, status_accounts, corpo_accounts, trecho):
    def handler(_m, url, _kw):
        if url.endswith("/user/tokens/verify"):
            return _RespFalsa(status_verify, corpo_verify)
        return _RespFalsa(status_accounts, corpo_accounts)

    with pytest.raises(cf.ErroCloudflare, match=trecho):
        cf.verificar_token_e_conta("tok_x", session=_SessaoFalsa(handler))


def test_garantir_subdominio_reutiliza_existente():
    def handler(metodo, url, _kw):
        assert metodo == "GET"
        return _RespFalsa(200, {"success": True, "result": {"subdomain": "existente"}})

    sess = _SessaoFalsa(handler)
    assert cf.garantir_subdominio("tok", "acc1", "outro-nome", session=sess) == "existente"
    assert len(sess.chamadas) == 1


def test_garantir_subdominio_cria_via_put():
    def handler(metodo, url, kw):
        if metodo == "GET":
            return _RespFalsa(404, {})
        assert metodo == "PUT"
        assert kw["json"] == {"subdomain": "aves-joao"}
        return _RespFalsa(200, {"success": True, "result": {"subdomain": "aves-joao"}})

    assert cf.garantir_subdominio("tok", "acc1", "Aves João", session=_SessaoFalsa(handler)) == "aves-joao"


def test_garantir_subdominio_conflito_409():
    def handler(metodo, _url, _kw):
        if metodo == "GET":
            return _RespFalsa(404, {})
        return _RespFalsa(409, {"errors": [{"message": "already taken"}]})

    with pytest.raises(cf.ErroCloudflare, match="já está em uso"):
        cf.garantir_subdominio("tok", "acc1", "aves-joao", session=_SessaoFalsa(handler))


def test_publicar_ativos_estaticos_upload_incremental():
    arquivos = {"/index.html": b"<html>ok</html>", "/styles.css": b"body{}"}
    h_html = cf.hash_ativo(arquivos["/index.html"], "/index.html")
    h_css = cf.hash_ativo(arquivos["/styles.css"], "/styles.css")

    def handler(metodo, url, kw):
        if url.endswith("/assets-upload-session"):
            assert metodo == "POST"
            manifesto = kw["json"]["manifest"]
            assert set(manifesto) == {"/index.html", "/styles.css"}
            assert manifesto["/index.html"]["hash"] == h_html
            return _RespFalsa(200, {"result": {"jwt": "jwt-up", "buckets": [[h_html, h_css]]}})
        if "/workers/assets/upload?base64=true" in url:
            assert kw["headers"]["Authorization"] == "Bearer jwt-up"
            nomes = {item[0] for item in kw["files"]}
            assert nomes == {h_html, h_css}
            return _RespFalsa(200, {"result": {"jwt": "jwt-done"}})
        if metodo == "PUT" and url.endswith("/workers/scripts/ibirder-stamps"):
            meta_raw = kw["files"]["metadata"][1]
            meta = json.loads(meta_raw)
            assert meta["assets"]["jwt"] == "jwt-done"
            assert meta["assets"]["config"] == {
                "html_handling": "auto-trailing-slash",
                "not_found_handling": "single-page-application",
            }
            return _RespFalsa(200, {"success": True})
        if metodo == "POST" and url.endswith("/workers/scripts/ibirder-stamps/subdomain"):
            assert kw["json"] == {"enabled": True}
            return _RespFalsa(200, {"success": True})
        raise AssertionError(f"Inesperado: {metodo} {url}")

    mensagens = []
    res = cf.publicar_ativos_estaticos(
        "tok", "acc1", "ibirder-stamps", arquivos,
        progresso=mensagens.append, session=_SessaoFalsa(handler),
    )
    assert res == {"worker": "ibirder-stamps", "arquivos_total": 2, "arquivos_enviados": 2}
    assert any("lote 1 de 1" in m for m in mensagens)


def test_publicar_ativos_estaticos_pula_upload_sem_buckets():
    arquivos = {"/index.html": b"<html>ok</html>"}

    def handler(metodo, url, kw):
        if url.endswith("/assets-upload-session"):
            return _RespFalsa(200, {"result": {"jwt": "jwt-skip", "buckets": []}})
        if "/workers/assets/upload" in url:
            raise AssertionError("Não deveria enviar arquivos quando buckets está vazio")
        if metodo == "PUT" and url.endswith("/workers/scripts/ibirder-stamps"):
            meta = json.loads(kw["files"]["metadata"][1])
            assert meta["assets"]["jwt"] == "jwt-skip"
            return _RespFalsa(200, {"success": True})
        if url.endswith("/subdomain"):
            return _RespFalsa(200, {"success": True})
        raise AssertionError(f"Inesperado: {metodo} {url}")

    res = cf.publicar_ativos_estaticos("tok", "acc1", "ibirder-stamps", arquivos, session=_SessaoFalsa(handler))
    assert res["arquivos_enviados"] == 0
    assert res["arquivos_total"] == 1


def test_configurar_espaco_servidor_ponta_a_ponta(tmp_path):
    def handler(metodo, url, kw):
        if url.endswith("/user/tokens/verify"):
            return _RespFalsa(200, {"success": True, "result": {"status": "active"}})
        if url.endswith("/accounts"):
            return _RespFalsa(200, {"result": [{"id": "acc99", "name": "Conta Teste"}]})
        if metodo == "GET" and url.endswith("/workers/subdomain"):
            return _RespFalsa(404, {})
        if metodo == "PUT" and url.endswith("/workers/subdomain"):
            return _RespFalsa(200, {"result": {"subdomain": "aves-teste"}})
        if url.endswith("/assets-upload-session"):
            assert "/index.html" in kw["json"]["manifest"]
            assert "/dados/album.json" in kw["json"]["manifest"]
            return _RespFalsa(200, {"result": {"jwt": "j1", "buckets": []}})
        if metodo == "PUT" and url.endswith("/workers/scripts/meu-album"):
            return _RespFalsa(200, {"success": True})
        if metodo == "POST" and url.endswith("/workers/scripts/meu-album/subdomain"):
            return _RespFalsa(200, {"success": True})
        raise AssertionError(f"Inesperado: {metodo} {url}")

    res = cf.configurar_espaco_servidor(
        token="tok_valido_1234",
        subdominio_desejado="aves-teste",
        nome_album="meu-album",
        titulo_album="Aves do Sul",
        autor="Maria",
        noindex=True,
        pasta_local=tmp_path / "stamps",
        session=_SessaoFalsa(handler),
    )
    assert res["account_id"] == "acc99"
    assert res["account_name"] == "Conta Teste"
    assert res["subdominio"] == "aves-teste"
    assert res["nome_album"] == "meu-album"
    assert res["url"] == "https://meu-album.aves-teste.workers.dev/"


# ------------------------------------------------------------ stamps_album


def test_preparar_imagens_figurinha_redimensiona_e_remove_gps(tmp_path):
    foto = _criar_jpeg_com_gps(tmp_path / "papagaio.jpg", tamanho=(2400, 1600))

    # Pública (padrão): corrige orientação (6 -> rotacionado e Orientation=1) e preserva EXIF/GPS
    foto_id, thumb_pub, hd_pub = stamps_album.preparar_imagens_figurinha(foto, preservar_gps=True)
    assert len(foto_id) == 12
    with Image.open(io.BytesIO(thumb_pub)) as t:
        assert t.format == "WEBP"
        assert max(t.size) <= stamps_album.LADO_THUMB
        assert t.height > t.width
        assert t.getexif().get(0x0112) == 1
        assert t.getexif().get_ifd(0x8825)
    with Image.open(io.BytesIO(hd_pub)) as h:
        assert h.format == "WEBP"
        assert max(h.size) <= stamps_album.LADO_HD
        assert h.height > h.width
        assert h.getexif().get(0x0112) == 1
        assert h.getexif().get_ifd(0x8825)

    # Protegida: corrige orientação e remove totalmente EXIF, GPS e XMP
    foto_id_prot, thumb_prot, hd_prot = stamps_album.preparar_imagens_figurinha(foto, preservar_gps=False)
    assert foto_id_prot == foto_id
    with Image.open(io.BytesIO(thumb_prot)) as t:
        assert t.format == "WEBP"
        assert max(t.size) <= stamps_album.LADO_THUMB
        assert t.height > t.width
        assert len(t.getexif()) == 0
    with Image.open(io.BytesIO(hd_prot)) as h:
        assert h.format == "WEBP"
        assert max(h.size) <= stamps_album.LADO_HD
        assert h.height > h.width
        assert len(h.getexif()) == 0
        assert not h.info.get("xmp")
    assert b"GPS" not in thumb_prot
    assert b"GPS" not in hd_prot
    assert b"Exif" not in hd_prot


def test_privacidade_especie_ameacada_vs_comum():
    geo_ameacada, motivo = inat_publicador.sugerir_geoprivacidade("Amazona vinacea")
    assert geo_ameacada == "obscured"
    assert motivo

    loc_ameacada = stamps_album.local_publico(
        {"municipio": "Gramado", "estado": "RS", "bioma": "Mata Atlântica", "latitude": -29.3, "longitude": -50.8},
        ocultar_municipio=True,
        semente="semente-fixa",
    )
    assert loc_ameacada["municipio"] == ""
    assert loc_ameacada["estado"] == "RS"
    assert loc_ameacada["municipio_ocultado"] is True
    assert loc_ameacada["gps_ocultado"] is True
    assert loc_ameacada["precisao_gps"] == "aproximada"
    assert "latitude" not in loc_ameacada and "longitude" not in loc_ameacada
    assert "lat_aprox" in loc_ameacada and "lon_aprox" in loc_ameacada

    geo_comum, _ = inat_publicador.sugerir_geoprivacidade("Turdus rufiventris")
    assert geo_comum == "open"
    loc_comum = stamps_album.local_publico(
        {"municipio": "Curitiba", "estado": "PR", "bioma": "Mata Atlântica", "latitude": -25.43, "longitude": -49.27},
        ocultar_municipio=False,
    )
    assert loc_comum["municipio"] == "Curitiba"
    assert loc_comum["latitude"] == -25.43
    assert loc_comum["longitude"] == -49.27
    assert loc_comum["gps_ocultado"] is False
    assert loc_comum["precisao_gps"] == "exata"

    especial, texto_esp = stamps_album.especie_especial({"categoria_icmbio": "VU"})
    assert especial is True and "VU" in texto_esp


def test_adicionar_figurinha_dedup_e_gerar_bundle(tmp_path):
    foto = _criar_jpeg_com_gps(tmp_path / "ave.jpg", tamanho=(800, 600))
    pasta = tmp_path / "stamps"
    dados = {
        "nome_cientifico": "Amazona vinacea",
        "nome_comum": "Papagaio-de-peito-roxo",
        "familia": "Psittacidae",
        "municipio": "Canela",
        "estado": "RS",
        "bioma": "Mata Atlântica",
        "categoria_icmbio": "VU",
        "iucn_status": "Em Perigo (EN)",
        "latitude": -29.36,
        "longitude": -50.81,
    }
    item1 = stamps_album.adicionar_figurinha(pasta, foto, dados, nota="Primeira nota", ocultar_municipio=True)
    item2 = stamps_album.adicionar_figurinha(pasta, foto, dados, nota="Nota atualizada", ocultar_municipio=True)
    assert item1["id"] == item2["id"]
    assert item1["numero"] == item2["numero"] == 1
    assert item2["conservacao"]["mma_sigla"] == "VU"
    assert item2["conservacao"]["iucn_sigla"] == "EN"

    album_salvo = stamps_album.carregar_album(pasta)
    assert album_salvo["schema"] == stamps_album.VERSAO_SCHEMA
    assert len(album_salvo["figurinhas"]) == 1
    assert album_salvo["figurinhas"][0]["nota"] == "Nota atualizada"

    bundle = stamps_album.gerar_arquivos_album(pasta, titulo="Álbum Teste", autor="Ana", noindex=True)
    esperados = {
        "/index.html",
        "/styles.css",
        "/app.js",
        "/manifest.webmanifest",
        "/dados/album.json",
        "/assets/mapa_brasil.json",
        f"/fotos/t/{item1['id']}.webp",
        f"/fotos/h/{item1['id']}.webp",
    }
    assert esperados.issubset(bundle.keys())
    assert b'content="noindex, nofollow"' in bundle["/index.html"]
    json_str = bundle["/dados/album.json"].decode("utf-8")
    dados_json = json.loads(json_str)
    assert "latitude" not in json_str
    assert "Canela" not in json_str
    assert dados_json["figurinhas"][0]["local"]["municipio"] == ""
    assert dados_json["figurinhas"][0]["local"]["precisao_gps"] == "aproximada"
    assert "lat_aprox" in dados_json["figurinhas"][0]["local"]

    bundle_indexavel = stamps_album.gerar_arquivos_album(pasta, noindex=False)
    assert b"noindex" not in bundle_indexavel["/index.html"]


def test_cloudflare_token_mascarado_no_logger():
    segredo = "cf_token_super_secreto_12345"
    logger.atualizar_segredos({"cloudflare_api_token": segredo})
    try:
        limpo = logger.mascarar_segredos(f"Falha com token {segredo} na resposta")
        assert segredo not in limpo
        assert "***" in limpo
    finally:
        logger.atualizar_segredos({})


# ------------------------------------------------------------ UI offscreen


def test_api_settings_dialog_aba_stamps_e_persistencia(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication, QMessageBox
    from ui.dialogs.api_settings_dialog import APISettingsDialog

    app = QApplication.instance() or QApplication([])  # noqa: F841
    salvo = {}
    config_parcial = {"tema": "offwhite", "layout": "completo"}

    with (
        patch("ui.dialogs.api_settings_dialog.carregar_config", return_value=dict(config_parcial)),
        patch("ui.dialogs.api_settings_dialog.salvar_config", side_effect=lambda c: salvo.update(c)),
        patch.object(QMessageBox, "information"),
    ):
        dlg = APISettingsDialog(aba_inicial="stamps")
        try:
            assert dlg.abas.count() == 3
            assert dlg.abas.currentIndex() == 2
            assert dlg.abas.tabText(2) == "iBirder Stamps"
            assert dlg.btn_test.isHidden()

            dlg.abas.setCurrentIndex(1)
            assert not dlg.btn_test.isHidden()
            dlg.abas.setCurrentIndex(2)
            assert dlg.btn_test.isHidden()

            dlg.painel_stamps.input_token.setText("tok_ui_123456")
            dlg.painel_stamps.input_subdominio.setText("aves-ui")
            dlg.painel_stamps.input_nome_album.setText("album-ui")
            dlg.painel_stamps.input_titulo_album.setText("Álbum da UI")
            dlg.painel_stamps.input_autor.setText("Carlos")
            dlg.save_settings()
        finally:
            dlg.close()

    assert salvo["cloudflare_api_token"] == "tok_ui_123456"
    assert salvo["cloudflare_subdomain"] == "aves-ui"
    assert salvo["stamps_nome_album"] == "album-ui"
    assert salvo["stamps_titulo_album"] == "Álbum da UI"
    assert salvo["stamps_autor"] == "Carlos"


def test_dialogos_stamps_configurar_e_publicar():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication
    from ui.dialogs.publicar_stamps_dialog import DialogoConfigurarStamps, DialogoPublicarStamps

    app = QApplication.instance() or QApplication([])  # noqa: F841
    dlg_cfg = DialogoConfigurarStamps(config={"cloudflare_subdomain": "aves-demo"})
    try:
        assert dlg_cfg.painel_stamps.btn_criar_album.property("class") == "primario"
        assert dlg_cfg.painel_stamps.input_subdominio.text() == "aves-demo"
    finally:
        dlg_cfg.close()

    resumo = {
        "nome_cientifico": "Amazona vinacea",
        "nome_comum": "Papagaio-de-peito-roxo",
        "data": "2026-12-25 08:15:30",
        "municipio": "Canela",
        "estado": "RS",
        "bioma": "Mata Atlântica",
        "arquivo": "papagaio.jpg",
    }
    dlg_pub = DialogoPublicarStamps(
        resumo,
        url_album="https://ibirder-stamps.aves-demo.workers.dev/",
        ocultar_sugerido=True,
        motivo_sugestao="Em Perigo (EN) na Portaria MMA 148/2022",
    )
    try:
        assert dlg_pub.ocultar_municipio() is True
        assert "Canela" not in dlg_pub.lbl_local.text()
        assert "município ocultado" in dlg_pub.lbl_local.text()

        dlg_pub.chk_ocultar_municipio.setChecked(False)
        assert "Canela" in dlg_pub.lbl_local.text()

        dlg_pub.txt_nota.setPlainText("Ave alimentando-se no pinheiro.")
        assert dlg_pub.nota() == "Ave alimentando-se no pinheiro."

        dlg_pub.btn_configurar.click()
        assert dlg_pub.pediu_configurar() is True
    finally:
        dlg_pub.close()


# ------------------------------------------------------- cobertura ampliada


def test_validar_arquivos_limites():
    with pytest.raises(cf.ErroCloudflare, match="Nenhum arquivo"):
        cf._validar_arquivos({})
    muitos = {f"/f{i}.txt": b"x" for i in range(cf.LIMITE_ARQUIVOS_FREE + 1)}
    with pytest.raises(cf.ErroCloudflare, match="limite gratuito"):
        cf._validar_arquivos(muitos)
    with pytest.raises(cf.ErroCloudflare, match="Caminho inválido"):
        cf._validar_arquivos({"index.html": b"x"})
    with pytest.raises(cf.ErroCloudflare, match="25 MiB"):
        cf._validar_arquivos({"/grande.webp": b"x" * (cf.LIMITE_ARQUIVO_BYTES + 1)})


def test_publicar_ativos_estaticos_multi_bucket_202_201():
    arquivos = {"/index.html": b"<h1>a</h1>", "/styles.css": b"body{margin:0}"}
    h1 = cf.hash_ativo(arquivos["/index.html"], "/index.html")
    h2 = cf.hash_ativo(arquivos["/styles.css"], "/styles.css")
    uploads = []

    def handler(metodo, url, kw):
        if url.endswith("/assets-upload-session"):
            return _RespFalsa(200, {"result": {"jwt": "jwt-up", "buckets": [[h1], [h2]]}})
        if "/workers/assets/upload?base64=true" in url:
            uploads.append([p[0] for p in kw["files"]])
            if len(uploads) == 1:
                return _RespFalsa(202, {"result": {}})
            return _RespFalsa(201, {"result": {"jwt": "jwt-final"}})
        if metodo == "PUT" and url.endswith("/workers/scripts/ibirder-stamps"):
            meta = json.loads(kw["files"]["metadata"][1])
            assert meta["assets"]["jwt"] == "jwt-final"
            return _RespFalsa(200, {"success": True})
        if url.endswith("/subdomain"):
            return _RespFalsa(200, {"success": True})
        raise AssertionError(f"Inesperado: {metodo} {url}")

    res = cf.publicar_ativos_estaticos("tok", "acc1", "ibirder-stamps", arquivos, session=_SessaoFalsa(handler))
    assert uploads == [[h1], [h2]]
    assert res["arquivos_enviados"] == 2


def test_publicar_ativos_estaticos_erros_bucket_e_429():
    arquivos = {"/index.html": b"<h1>a</h1>"}
    h1 = cf.hash_ativo(arquivos["/index.html"], "/index.html")

    def handler_sem_jwt(_m, url, _kw):
        if url.endswith("/assets-upload-session"):
            return _RespFalsa(200, {"result": {"jwt": "jwt-up", "buckets": [[h1]]}})
        return _RespFalsa(202, {"result": {}})

    with pytest.raises(cf.ErroCloudflare, match="sem confirmação final"):
        cf.publicar_ativos_estaticos("tok", "acc1", "ibirder-stamps", arquivos, session=_SessaoFalsa(handler_sem_jwt))

    def handler_hash_desconhecido(_m, _url, _kw):
        return _RespFalsa(200, {"result": {"jwt": "jwt-up", "buckets": [["deadbeef" * 4]]}})

    with pytest.raises(cf.ErroCloudflare, match="não encontrado localmente"):
        cf.publicar_ativos_estaticos(
            "tok", "acc1", "ibirder-stamps", arquivos, session=_SessaoFalsa(handler_hash_desconhecido)
        )

    def handler_429(_m, _url, _kw):
        return _RespFalsa(429, {"errors": [{"message": "Rate limited"}]})

    with pytest.raises(cf.ErroCloudflare, match="limitou temporariamente"):
        cf.publicar_ativos_estaticos("tok", "acc1", "ibirder-stamps", arquivos, session=_SessaoFalsa(handler_429))


def test_multipart_real_cloudflare_requests():
    import requests

    arquivos = {"/index.html": b"<h1>oi</h1>"}
    h1 = cf.hash_ativo(arquivos["/index.html"], "/index.html")
    preparados = {}

    def handler(metodo, url, kw):
        if url.endswith("/assets-upload-session"):
            return _RespFalsa(200, {"result": {"jwt": "jwt-up", "buckets": [[h1]]}})
        if "/workers/assets/upload?base64=true" in url:
            preparados["upload"] = requests.Request(metodo, url, headers=kw["headers"], files=kw["files"]).prepare()
            return _RespFalsa(201, {"result": {"jwt": "jwt-done"}})
        if metodo == "PUT" and url.endswith("/workers/scripts/ibirder-stamps"):
            preparados["worker"] = requests.Request(metodo, url, headers=kw["headers"], files=kw["files"]).prepare()
            return _RespFalsa(200, {"success": True})
        if url.endswith("/subdomain"):
            return _RespFalsa(200, {"success": True})
        raise AssertionError(f"Inesperado: {metodo} {url}")

    cf.publicar_ativos_estaticos("tok", "acc1", "ibirder-stamps", arquivos, session=_SessaoFalsa(handler))
    corpo_upload = preparados["upload"].body.decode("utf-8")
    assert f'name="{h1}"' in corpo_upload
    assert "Content-Type: text/html; charset=utf-8" in corpo_upload
    assert base64.b64encode(arquivos["/index.html"]).decode("ascii") in corpo_upload

    corpo_worker = preparados["worker"].body.decode("utf-8")
    assert 'name="metadata"' in corpo_worker
    assert "Content-Type: application/json" in corpo_worker
    assert "main_module" not in corpo_worker
    assert "jwt-done" in corpo_worker


def test_sentinelas_e_especie_especial_conservation_worker(tmp_path):
    from ui.dialogs.publicar_stamps_dialog import DialogoPublicarStamps

    loc = stamps_album.local_publico({
        "pais": "Não informado",
        "estado": "N/A",
        "municipio": "Não informado",
        "bioma": "Não mapeado",
    })
    assert loc == {"pais": "", "estado": "", "municipio": "", "bioma": "", "municipio_ocultado": False}

    foto = _criar_jpeg_com_gps(tmp_path / "sem_gps.jpg", tamanho=(200, 200))
    item = stamps_album.adicionar_figurinha(
        tmp_path / "stamps",
        foto,
        {
            "nome_cientifico": "Turdus rufiventris",
            "nome_comum": "Não encontrado",
            "nome_ingles": "Não disponível",
            "familia": "Desconhecida",
            "ordem": "N/D",
            "municipio": "Não informado",
            "estado": "N/A",
            "bioma": "Não mapeado",
        },
    )
    assert item["nome_comum"] == ""
    assert item["nome_ingles"] == ""
    assert item["familia"] == "Turdidae"
    assert item["ordem"] == "Passeriformes"
    assert item["local"]["municipio"] == ""

    item_desconhecido = stamps_album.adicionar_figurinha(
        tmp_path / "stamps_desc",
        foto,
        {
            "nome_cientifico": "Avis desconhecida",
            "familia": "Desconhecida",
            "ordem": "N/D",
        },
    )
    assert item_desconhecido["familia"] == ""
    assert item_desconhecido["ordem"] == ""

    assert stamps_album.especie_especial({"categoria_icmbio": "Em Perigo"}) == (True, "Ameaçada (MMA: EN)")
    assert stamps_album.especie_especial({"categoria_icmbio": "Vulnerável"}) == (True, "Ameaçada (MMA: VU)")
    assert stamps_album.especie_especial({"categoria_icmbio": "Criticamente em Perigo"}) == (
        True,
        "Ameaçada (MMA: CR)",
    )
    assert stamps_album.especie_especial({"status_icmbio": "Em Perigo (EN)"}) == (True, "Ameaçada (MMA: EN)")
    assert stamps_album.especie_especial(
        {"status_icmbio": "Não ameaçada; subespécie ameaçada: X (VU)"}
    ) == (False, "")
    assert stamps_album.especie_especial({"status_cites": "Anexos I e II (varia por população)"}) == (
        True,
        "CITES Anexo I",
    )
    assert stamps_album.especie_especial({"status_cites": "Anexo II"}) == (False, "")
    assert stamps_album.especie_especial({"ocorrencia_brasil": "Endêmica do Brasil"}) == (
        True,
        "Endêmica do Brasil",
    )

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])  # noqa: F841
    dlg = DialogoPublicarStamps({
        "nome_cientifico": "Turdus rufiventris",
        "municipio": "Não informado",
        "estado": "N/A",
        "bioma": "Não mapeado",
        "arquivo": "sem_gps.jpg",
    })
    try:
        assert dlg.lbl_local.text() == "Sem localização pública informada."
    finally:
        dlg.close()


def test_album_corrompido_escape_html_e_exif_manager(tmp_path):
    from modules.step6_persistence import registro_ibirder
    from modules.step6_persistence.exif_manager import EXIFManager

    pasta = tmp_path / "stamps"
    pasta.mkdir(parents=True)
    (pasta / stamps_album.ARQUIVO_ALBUM).write_text("{json invalido", encoding="utf-8")
    assert stamps_album.carregar_album(pasta) == {"schema": stamps_album.VERSAO_SCHEMA, "figurinhas": []}

    bundle = stamps_album.gerar_arquivos_album(
        pasta,
        titulo="<script>alert(1)</script>",
        autor="<b>Ana</b>",
        noindex=True,
    )
    html_out = bundle["/index.html"].decode("utf-8")
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_out
    assert "&lt;b&gt;Ana&lt;/b&gt;" in html_out

    assert registro_ibirder.ROTULOS[("Publicacao", "iBirderStamps")] == "Álbum iBirder Stamps"
    manager = EXIFManager()
    cmd = manager._gerar_comandos(
        {"nome_cientifico": "Turdus rufiventris"},
        {},
        registro_anterior={
            "tags": [
                "iBirder|Publicacao|iBirderStamps|abc123def456",
                "iBirder|Taxonomia|ScientificName|Antiga",
            ],
            "dados": {("Taxonomia", "ScientificName"): "Antiga"},
        },
    )
    texto_cmd = " ".join(str(x) for x in cmd)
    assert "iBirder|Publicacao|iBirderStamps|abc123def456" not in texto_cmd
    assert "-XMP-lr:HierarchicalSubject-=iBirder|Taxonomia|ScientificName|Antiga" in texto_cmd


def test_stamps_workers_offline(tmp_path):
    import requests
    from modules.step8_stamps import stamps_worker as sw

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])  # noqa: F841

    # VerificarContaStampsWorker: ok, ErroCloudflare, ConnectionError
    recebido, erros = [], []
    with patch.object(
        sw.cf, "verificar_token_e_conta", return_value={"valido": True, "account_id": "a1", "subdominio": "s1"}
    ):
        w = sw.VerificarContaStampsWorker("tok")
        w.concluido.connect(recebido.append)
        w.falhou.connect(erros.append)
        w.run()
    assert recebido == [{"valido": True, "account_id": "a1", "subdominio": "s1"}] and not erros

    erros.clear()
    with patch.object(sw.cf, "verificar_token_e_conta", side_effect=cf.ErroCloudflare("Token ruim")):
        w = sw.VerificarContaStampsWorker("tok")
        w.falhou.connect(erros.append)
        w.run()
    assert erros == ["Token ruim"]

    erros.clear()
    with patch.object(sw.cf, "verificar_token_e_conta", side_effect=requests.ConnectionError("sem rede")):
        w = sw.VerificarContaStampsWorker("tok")
        w.falhou.connect(erros.append)
        w.run()
    assert erros and "Sem conexão com a Cloudflare" in erros[0]

    # ProvisionarStampsWorker: sucesso + persistência das 9 chaves, erro Cloudflare e rede
    params = {
        "cloudflare_api_token": "tok12345",
        "cloudflare_subdomain": "aves-ok",
        "stamps_nome_album": "meu-stamps",
        "stamps_titulo_album": "Álbum Ok",
        "stamps_autor": "João",
        "stamps_noindex": True,
        "stamps_ocultar_municipio_ameacadas": False,
    }
    res_prov = {
        "account_id": "acc1",
        "account_name": "Conta 1",
        "subdominio": "aves-ok",
        "nome_album": "meu-stamps",
        "url": "https://meu-stamps.aves-ok.workers.dev/",
    }
    salvo_cfg, prog_msgs, concluido = {}, [], []

    def fake_configurar(**kwargs):
        kwargs["progresso"]("Passo teste")
        return res_prov

    with (
        patch.object(sw.cf, "configurar_espaco_servidor", side_effect=fake_configurar),
        patch.object(sw, "atualizar_config", side_effect=lambda **kw: salvo_cfg.update(kw)),
    ):
        w = sw.ProvisionarStampsWorker(params)
        w.progresso.connect(prog_msgs.append)
        w.concluido.connect(concluido.append)
        w.run()
    assert prog_msgs == ["Passo teste"]
    assert concluido == [res_prov]
    assert set(salvo_cfg.keys()) == {
        "cloudflare_api_token",
        "cloudflare_account_id",
        "cloudflare_account_name",
        "cloudflare_subdomain",
        "stamps_nome_album",
        "stamps_titulo_album",
        "stamps_autor",
        "stamps_noindex",
        "stamps_ocultar_municipio_ameacadas",
        "stamps_capa_estilo",
        "stamps_capa_legenda",
    }
    assert salvo_cfg["stamps_ocultar_municipio_ameacadas"] is False

    for exc, trecho in (
        (cf.ErroCloudflare("Falha CF"), "Falha CF"),
        (requests.ConnectionError("off"), "Sem conexão"),
    ):
        erros.clear()
        with patch.object(sw.cf, "configurar_espaco_servidor", side_effect=exc):
            w = sw.ProvisionarStampsWorker(params)
            w.falhou.connect(erros.append)
            w.run()
        assert erros and trecho in erros[0]

    # PublicarStampsWorker: sucesso em tmp_path e falha com config incompleta
    foto = _criar_jpeg_com_gps(tmp_path / "pub.jpg", tamanho=(300, 200))
    cfg_ok = {
        "cloudflare_api_token": "tok12345",
        "cloudflare_account_id": "acc1",
        "cloudflare_subdomain": "aves-ok",
        "stamps_nome_album": "meu-stamps",
        "stamps_titulo_album": "Álbum Ok",
        "stamps_autor": "João",
        "stamps_noindex": True,
    }
    concluido.clear()
    with (
        patch.object(sw, "carregar_config", return_value=cfg_ok),
        patch.object(sw.stamps_album, "pasta_stamps", return_value=tmp_path / "stamps_w"),
        patch.object(
            sw.cf,
            "publicar_ativos_estaticos",
            return_value={"worker": "meu-stamps", "arquivos_total": 7, "arquivos_enviados": 3},
        ),
    ):
        w = sw.PublicarStampsWorker(
            str(foto),
            {"nome_cientifico": "Turdus rufiventris", "municipio": "Curitiba", "estado": "PR"},
            nota="Nota teste",
            ocultar_municipio=False,
        )
        w.concluido.connect(concluido.append)
        w.run()
    assert len(concluido) == 1
    assert concluido[0]["url"] == "https://meu-stamps.aves-ok.workers.dev/"
    assert concluido[0]["numero"] == 1
    assert len(concluido[0]["foto_id"]) == 12

    erros.clear()
    with patch.object(sw, "carregar_config", return_value={"cloudflare_api_token": ""}):
        w = sw.PublicarStampsWorker(str(foto), {"nome_cientifico": "Turdus rufiventris"})
        w.falhou.connect(erros.append)
        w.run()
    assert erros and "Configure e crie" in erros[0]


def test_painel_conta_stamps_estados():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication
    from ui.widgets.painel_conta_stamps import PainelContaStamps

    app = QApplication.instance() or QApplication([])  # noqa: F841
    painel = PainelContaStamps()
    try:
        assert painel.conta_pronta() is False
        painel._testar_conexao()
        assert "Cole a chave" in painel.lbl_status.text()

        painel.input_token.setText("tok_123456")
        painel.input_subdominio.setText("a")
        painel._provisionar_servidor()
        assert "3 a 63 caracteres" in painel.lbl_status.text()

        painel._ao_verificar_conta({"account_id": "acc7", "account_name": "Conta 7", "subdominio": "aves-7"})
        assert painel.input_subdominio.text() == "aves-7"
        assert "Conta 7" in painel.lbl_conta.text()
        assert painel.conta_pronta() is True

        emitidos = []
        painel.conta_configurada.connect(emitidos.append)
        painel._ao_provisionar_servidor({
            "account_id": "acc7",
            "account_name": "Conta 7",
            "subdominio": "aves-7",
            "nome_album": "album-7",
            "url": "https://album-7.aves-7.workers.dev/",
        })
        assert len(emitidos) == 1
        assert painel.input_nome_album.text() == "album-7"
        assert "Álbum pronto" in painel.lbl_status.text()
    finally:
        painel.close()


def test_janela_principal_publicar_stamps_fluxo(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from types import SimpleNamespace
    from PySide6.QtWidgets import QApplication, QPushButton
    from ui import janela_principal as jp

    app = QApplication.instance() or QApplication([])  # noqa: F841

    class _StatusFalsa:
        def __init__(self):
            self.msgs = []

        def showMessage(self, msg, _ms=0):
            self.msgs.append(msg)

    class _SinalFalso:
        def connect(self, _fn):
            pass

    class _WorkerFalso:
        iniciados = []

        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs
            self.progresso = _SinalFalso()
            self.concluido = _SinalFalso()
            self.falhou = _SinalFalso()

        def isRunning(self):
            return False

        def start(self):
            _WorkerFalso.iniciados.append((self.args, self.kwargs))

    def _falsa(foto_path=None, buffer=None):
        return SimpleNamespace(
            caminho_imagem_atual=foto_path,
            session_logger=SimpleNamespace(buffer=buffer if buffer is not None else []),
            especie_em_processamento="Amazona vinacea",
            worker_stamps=None,
            status_bar=_StatusFalsa(),
            btn_publicar_stamps=QPushButton("Publicar no iBirder Stamps"),
            _ao_publicar_stamps=lambda *_a: None,
            _ao_falhar_stamps=lambda *_a: None,
        )

    foto = _criar_jpeg_com_gps(tmp_path / "fluxo.jpg", tamanho=(100, 100))
    avisos = []

    class _AvisoFalso:
        def __init__(self, titulo, msg, *_a, **_kw):
            avisos.append((titulo, msg))

        def exec(self):
            return 1

    # 1. Sem foto/buffer
    j = _falsa()
    with patch.object(jp, "DialogoAviso", _AvisoFalso):
        jp.JanelaPrincipal._publicar_stamps(j)
    assert avisos[-1][0] == "Sem Dados"

    # 2. Config incompleta abre DialogoConfigurarStamps e retorna se continuar incompleta
    cfg_vazia = {"cloudflare_api_token": ""}
    abriu_cfg = []

    class _DlgCfgFalso:
        def __init__(self, *_a, **_kw):
            abriu_cfg.append(True)

        def exec(self):
            return 0

    j = _falsa(str(foto), [{"nome_cientifico": "Amazona vinacea", "nome_comum": "Papagaio"}])
    with (
        patch.object(jp, "carregar_config", return_value=cfg_vazia),
        patch("ui.dialogs.publicar_stamps_dialog.DialogoConfigurarStamps", _DlgCfgFalso),
    ):
        jp.JanelaPrincipal._publicar_stamps(j)
    assert abriu_cfg == [True]

    # 3. Fluxo Configurar servidor... recarrega ocultar_sugerido e inicia worker
    configs = [
        {
            "cloudflare_api_token": "tok12345",
            "cloudflare_account_id": "acc1",
            "cloudflare_subdomain": "aves-1",
            "stamps_nome_album": "stamps-1",
            "stamps_ocultar_municipio_ameacadas": True,
        },
        {
            "cloudflare_api_token": "tok12345",
            "cloudflare_account_id": "acc1",
            "cloudflare_subdomain": "aves-2",
            "stamps_nome_album": "stamps-2",
            "stamps_ocultar_municipio_ameacadas": False,
        },
    ]
    chamadas_pub = []

    class _DlgPubFalso:
        def __init__(self, _resumo, url_album="", ocultar_sugerido=False, **_kw):
            self._idx = len(chamadas_pub)
            chamadas_pub.append((url_album, ocultar_sugerido))

        def exec(self):
            return self._idx == 1

        def pediu_configurar(self):
            return self._idx == 0

        def nota(self):
            return "Nota da janela"

        def ocultar_municipio(self):
            return False

    cfg_idx = {"i": 0}

    def _next_cfg():
        val = configs[min(cfg_idx["i"], len(configs) - 1)]
        cfg_idx["i"] += 1
        return val

    _WorkerFalso.iniciados.clear()
    j = _falsa(str(foto), [{"nome_cientifico": "Amazona vinacea", "nome_comum": "Papagaio"}])
    with (
        patch.object(jp, "carregar_config", side_effect=_next_cfg),
        patch("ui.dialogs.publicar_stamps_dialog.DialogoConfigurarStamps", _DlgCfgFalso),
        patch("ui.dialogs.publicar_stamps_dialog.DialogoPublicarStamps", _DlgPubFalso),
        patch("modules.step8_stamps.stamps_worker.PublicarStampsWorker", _WorkerFalso),
    ):
        jp.JanelaPrincipal._publicar_stamps(j)
    assert chamadas_pub == [
        ("https://stamps-1.aves-1.workers.dev/", True),
        ("https://stamps-2.aves-2.workers.dev/", False),
    ]
    assert len(_WorkerFalso.iniciados) == 1
    assert j.btn_publicar_stamps.isEnabled() is False

    # 4. _ao_publicar_stamps (gravar_publicacao True e False) e _ao_falhar_stamps
    for gravado in (True, False):
        avisos.clear()
        with (
            patch.object(jp, "EXIFManager") as mgr_cls,
            patch.object(jp, "DialogoAviso", _AvisoFalso),
        ):
            mgr_cls.return_value.gravar_publicacao.return_value = gravado
            jp.JanelaPrincipal._ao_publicar_stamps(
                j, {"foto_id": "abc123", "numero": 2, "url": "https://x.workers.dev/"}, str(foto)
            )
        assert j.btn_publicar_stamps.isEnabled() is True
        assert ("não pôde ser gravado" in avisos[-1][1]) is (not gravado)

    j.btn_publicar_stamps.setEnabled(False)
    avisos.clear()
    with patch.object(jp, "DialogoAviso", _AvisoFalso):
        jp.JanelaPrincipal._ao_falhar_stamps(j, "Erro simulado")
    assert j.btn_publicar_stamps.isEnabled() is True
    assert avisos[-1] == ("Publicação não concluída", "Erro simulado")


@pytest.mark.parametrize("id_layout", ("completo", "ficha", "mesa_luz", "cartoes", "trilha", "foco"))
@pytest.mark.parametrize("largura,altura", ((1920, 1020), (1366, 705), (1000, 680)))
def test_todos_layouts_com_tema_e_rotulos_reais(id_layout, largura, altura):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QWidget
    from core.style_manager import StyleManager
    from ui import estado_identificacao as ei
    from ui.custom_widgets import ImageCardWidget
    from ui.layouts import LAYOUTS, Paineis
    from ui.layouts import cartoes as mod_cartoes

    app = QApplication.instance() or QApplication([])
    StyleManager.apply_theme(app, tema="offwhite", modo="claro")

    p = Paineis(**{f.name: QLabel(f.name) for f in fields(Paineis)})
    p.foto = ImageCardWidget()
    p.referencia = ImageCardWidget()
    p.btn_lens = QPushButton("Pesquisar com Google Lens")
    p.btn_fonte = QPushButton("Ver origem da foto")
    p.btn_nova = QPushButton("Nova identificação")
    p.btn_publicar = QPushButton("Publicar no iNaturalist")
    p.btn_stamps = QPushButton("Publicar no iBirder Stamps")
    p.btn_gravar = QPushButton("Gravar na foto")
    p.btn_gravar.setProperty("class", "primario")
    buscas = QWidget()
    lb = QHBoxLayout(buscas)
    lb.setContentsMargins(0, 0, 0, 0)
    lb.setSpacing(10)
    for txt in ("WikiAves", "eBird", "Google"):
        b = QPushButton(txt)
        b.setProperty("class", "btn-link")
        StyleManager.definir_icone(b, str(Path(__file__).resolve().parent.parent / "assets" / "icon_externo.svg"))
        lb.addWidget(b)
    p.buscas = buscas

    estado = ei.EstadoIdentificacao()
    raiz = LAYOUTS[id_layout].montar(p, estado)
    raiz.resize(largura, altura)
    raiz.show()
    if id_layout == "cartoes":
        raiz.controle_cartoes.ir_para(mod_cartoes.FICHA)
    elif id_layout == "trilha":
        raiz.controle_trilha.pilha.setCurrentIndex(4)
    elif id_layout == "foco":
        estado.foto_aberta("ave.jpg")
    QApplication.processEvents()
    try:
        for nome in ("btn_nova", "btn_publicar", "btn_stamps", "btn_gravar"):
            b = getattr(p, nome)
            if not b.isVisible():
                continue
            pos = b.mapTo(raiz, QPoint(0, 0))
            assert b.width() >= b.sizeHint().width() - 2, (id_layout, largura, nome, b.width(), b.sizeHint().width())
            assert pos.x() + b.width() <= largura + 1, (id_layout, largura, nome, pos.x() + b.width())
            assert pos.y() + b.height() <= altura + 1, (id_layout, largura, nome, pos.y() + b.height())
        if id_layout in ("completo", "ficha"):
            nova_dir = p.btn_nova.mapTo(raiz, QPoint(p.btn_nova.width(), 0)).x()
            pub_esq = p.btn_publicar.mapTo(raiz, QPoint(0, 0)).x()
            stamps_esq = p.btn_stamps.mapTo(raiz, QPoint(0, 0)).x()
            assert pub_esq - nova_dir >= 24, (id_layout, largura, pub_esq - nova_dir)
            assert stamps_esq >= p.btn_publicar.mapTo(raiz, QPoint(p.btn_publicar.width(), 0)).x()
    finally:
        raiz.close()


@pytest.mark.parametrize("tema,modo", [("offwhite", "claro"), ("offwhite", "escuro"), ("contraste", "escuro")])
def test_dialogos_stamps_em_multiplos_temas(tema, modo):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication
    from core.style_manager import StyleManager
    from ui.dialogs.api_settings_dialog import APISettingsDialog
    from ui.dialogs.publicar_stamps_dialog import DialogoConfigurarStamps, DialogoPublicarStamps

    app = QApplication.instance() or QApplication([])
    StyleManager.apply_theme(app, tema=tema, modo=modo)

    with patch("ui.dialogs.api_settings_dialog.carregar_config", return_value={"tema": tema, "modo": modo}):
        d1 = APISettingsDialog(aba_inicial="stamps")
    d2 = DialogoConfigurarStamps(config={"cloudflare_subdomain": "aves-tema"})
    d3 = DialogoPublicarStamps(
        {"nome_cientifico": "Turdus rufiventris", "municipio": "Curitiba", "estado": "PR", "arquivo": "a.jpg"},
        url_album="https://ibirder-stamps.aves-tema.workers.dev/",
    )
    for d in (d1, d2, d3):
        d.show()
        QApplication.processEvents()
        d.close()


# ------------------------------------------- 5 capas e foto personalizada


def test_normalizar_estilo_capa_e_aliases():
    assert [c["id"] for c in stamps_album.CAPAS_ALBUM] == [
        "mosaico",
        "caderno",
        "vitrine",
        "colecionador",
        "galeria",
    ]
    for c in stamps_album.CAPAS_ALBUM:
        assert stamps_album.normalizar_estilo_capa(c["id"]) == c["id"]
        assert stamps_album.normalizar_estilo_capa(c["alias"]) == c["id"]
        assert stamps_album.normalizar_estilo_capa(f"  {c['alias'].upper()} ") == c["id"]
    assert stamps_album.normalizar_estilo_capa("inexistente") == stamps_album.CAPA_PADRAO
    assert stamps_album.normalizar_estilo_capa("") == stamps_album.CAPA_PADRAO
    assert stamps_album.normalizar_estilo_capa(None) == stamps_album.CAPA_PADRAO


def test_preparar_definir_limpar_foto_capa(tmp_path):
    foto1 = _criar_jpeg_com_gps(tmp_path / "capa1.jpg", tamanho=(2400, 1600))
    foto2 = _criar_jpeg_com_gps(tmp_path / "capa2.jpg", tamanho=(1600, 1000))
    pasta = tmp_path / "stamps"

    cid, thumb, hd = stamps_album.preparar_imagens_capa(foto1)
    assert len(cid) == 12
    for raw, max_lado in ((thumb, stamps_album.LADO_CAPA_THUMB), (hd, stamps_album.LADO_CAPA_HD)):
        with Image.open(io.BytesIO(raw)) as im:
            assert im.format == "WEBP"
            assert max(im.size) <= max_lado
            assert im.height > im.width  # EXIF orientação 6 aplicada
            assert len(im.getexif()) == 0
        assert b"GPS" not in raw
        assert b"Exif" not in raw

    invalido = tmp_path / "nao_eh_imagem.txt"
    invalido.write_text("texto puro", encoding="utf-8")
    with pytest.raises(ValueError, match="imagem escolhida"):
        stamps_album.preparar_imagens_capa(invalido)

    capa1 = stamps_album.definir_foto_capa(pasta, foto1, legenda="Amanhecer na serra", autor_foto="Kuriakin")
    assert capa1["foto_origem"] == "personalizada"
    assert (pasta / capa1["foto_thumb"]).is_file()
    assert (pasta / capa1["foto_hd"]).is_file()

    # Trocar foto deve limpar os arquivos WebP da foto anterior
    capa2 = stamps_album.definir_foto_capa(pasta, foto2, legenda="Nova capa", autor_foto="Kuriakin")
    assert capa2["foto_id"] != capa1["foto_id"]
    restantes = {p.name for p in (pasta / "fotos" / "capa").glob("*.webp")}
    assert restantes == {f"{capa2['foto_id']}_t.webp", f"{capa2['foto_id']}_h.webp"}

    # Adicionar figurinha e usar como capa deve remover arquivos em fotos/capa
    item = stamps_album.adicionar_figurinha(
        pasta, foto1, {"nome_cientifico": "Amazona vinacea", "nome_comum": "Papagaio-de-peito-roxo"}
    )
    capa_fig = stamps_album.definir_foto_capa_da_figurinha(pasta, item["id"])
    assert capa_fig["foto_origem"] == "figurinha"
    assert capa_fig["figurinha_id"] == item["id"]
    assert capa_fig["nome_comum"] == "Papagaio-de-peito-roxo"
    assert list((pasta / "fotos" / "capa").glob("*.webp")) == []

    # Se a figurinha for removida do album.json, volta para automática sem erro
    album = stamps_album.carregar_album(pasta)
    album["figurinhas"] = []
    stamps_album.salvar_album(pasta, album)
    assert stamps_album.obter_capa_album(pasta) == {"foto_origem": "automatica"}

    with pytest.raises(ValueError, match="não encontrada"):
        stamps_album.definir_foto_capa_da_figurinha(pasta, "id-inexistente")

    assert stamps_album.limpar_foto_capa(pasta) == {"foto_origem": "automatica"}


def test_gerar_bundle_todas_capas_assets_marca_e_privacidade(tmp_path):
    foto_fig = _criar_jpeg_com_gps(tmp_path / "ave.jpg", tamanho=(800, 600))
    foto_prot = _criar_jpeg_com_gps(tmp_path / "ave_prot.jpg", tamanho=(760, 580))
    foto_capa = _criar_jpeg_com_gps(tmp_path / "minha_capa_secreta.jpg", tamanho=(1200, 800))
    pasta = tmp_path / "stamps"

    fig_pub = stamps_album.adicionar_figurinha(
        pasta,
        foto_fig,
        {"nome_cientifico": "Turdus rufiventris", "nome_comum": "Sabiá-laranjeira", "bioma": "Mata Atlântica"},
        ocultar_municipio=False,
    )
    fig_prot = stamps_album.adicionar_figurinha(
        pasta,
        foto_prot,
        {
            "nome_cientifico": "Amazona vinacea",
            "nome_comum": "Papagaio-de-peito-roxo",
            "municipio": "Morretes",
            "estado": "PR",
            "bioma": "Mata Atlântica",
        },
        ocultar_municipio=True,
    )
    capa = stamps_album.definir_foto_capa(pasta, foto_capa, legenda="Minha foto própria", autor_foto="Ana")

    for info in stamps_album.CAPAS_ALBUM:
        bundle = stamps_album.gerar_arquivos_album(
            pasta,
            titulo="Aves da Serra",
            autor="Ana",
            capa_estilo=info["id"],
            capa_legenda="Legenda atualizada",
        )
        html_txt = bundle["/index.html"].decode("utf-8")
        json_txt = bundle["/dados/album.json"].decode("utf-8")
        dados = json.loads(json_txt)

        assert f'data-capa="{info["id"]}"' in html_txt
        assert dados["capa"]["estilo"] == info["id"]
        assert dados["capa"]["foto_origem"] == "personalizada"
        assert dados["capa"]["legenda"] == "Legenda atualizada"
        assert "minha_capa_secreta" not in json_txt
        assert "Morretes" not in json_txt
        assert str(tmp_path) not in json_txt

        figs_por_id = {f["id"]: f for f in dados["figurinhas"]}
        assert figs_por_id[fig_pub["id"]]["local"]["precisao_gps"] == "exata"
        assert "latitude" in figs_por_id[fig_pub["id"]]["local"]
        assert figs_por_id[fig_prot["id"]]["local"]["precisao_gps"] == "aproximada"
        assert "latitude" not in figs_por_id[fig_prot["id"]]["local"]
        assert "lat_aprox" in figs_por_id[fig_prot["id"]]["local"]
        assert b"GPS" not in bundle[f"/{fig_prot['hd']}"]
        assert b"GPS" not in bundle[f"/{capa['foto_hd']}"]
        assert f"/{capa['foto_hd']}" in bundle
        assert f"/{capa['foto_thumb']}" in bundle
        assert "/assets/mapa_brasil.json" in bundle
        assert "/assets/Figtree-VariableFont_wght.ttf" in bundle
        for nome_svg in (
            "ibirder_lockup_horizontal_sem_slogan_claro.svg",
            "ibirder_lockup_horizontal_sem_slogan_escuro.svg",
            "ibirder_lockup_horizontal_1cor_branco.svg",
            "ibirder_lockup_vertical_sem_slogan_claro.svg",
            "ibirder_lockup_vertical_sem_slogan_escuro.svg",
            "ibirder_simbolo.svg",
            "ibirder_simbolo_escuro.svg",
        ):
            chave = f"/assets/marca/{nome_svg}"
            assert chave in bundle
            assert b"<metadata" not in bundle[chave].lower()


def test_workers_capa_arquivo_e_usar_como_capa(tmp_path):
    from modules.step8_stamps import stamps_worker as sw

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])  # noqa: F841
    pasta_stamps = tmp_path / "stamps_capa"
    foto_capa = _criar_jpeg_com_gps(tmp_path / "capa_worker.jpg", tamanho=(600, 400))
    foto_fig = _criar_jpeg_com_gps(tmp_path / "fig_worker.jpg", tamanho=(600, 400))

    # ProvisionarStampsWorker aplica capa_acao="arquivo" e envia capa_estilo/capa_legenda
    chamada_cf = {}
    salvo_cfg = {}

    def fake_configurar(**kwargs):
        chamada_cf.update(kwargs)
        return {
            "account_id": "acc1",
            "account_name": "Conta 1",
            "subdominio": "aves-capa",
            "nome_album": "meu-album",
            "url": "https://meu-album.aves-capa.workers.dev/",
        }

    with (
        patch.object(sw.stamps_album, "pasta_stamps", return_value=pasta_stamps),
        patch.object(sw.cf, "configurar_espaco_servidor", side_effect=fake_configurar),
        patch.object(sw, "atualizar_config", side_effect=lambda **kw: salvo_cfg.update(kw)),
    ):
        w = sw.ProvisionarStampsWorker({
            "cloudflare_api_token": "tok12345",
            "cloudflare_subdomain": "aves-capa",
            "stamps_nome_album": "meu-album",
            "stamps_titulo_album": "Álbum Capa",
            "stamps_autor": "Kuriakin",
            "stamps_capa_estilo": "m3",
            "stamps_capa_legenda": "Gralha na serra",
            "capa_acao": "arquivo",
            "capa_caminho": str(foto_capa),
        })
        w.run()

    assert chamada_cf["capa_estilo"] == "vitrine"
    assert chamada_cf["capa_legenda"] == "Gralha na serra"
    assert salvo_cfg["stamps_capa_estilo"] == "vitrine"
    assert salvo_cfg["stamps_capa_legenda"] == "Gralha na serra"
    assert stamps_album.obter_capa_album(pasta_stamps)["foto_origem"] == "personalizada"

    # PublicarStampsWorker com usar_como_capa=True define a figurinha publicada como capa
    arquivos_enviados = {}

    def fake_publicar(_tok, _acc, _worker, arquivos, **_kw):
        arquivos_enviados.update(arquivos)
        return {"worker": "meu-album", "arquivos_total": len(arquivos), "arquivos_enviados": 2}

    cfg = {
        "cloudflare_api_token": "tok12345",
        "cloudflare_account_id": "acc1",
        "cloudflare_subdomain": "aves-capa",
        "stamps_nome_album": "meu-album",
        "stamps_titulo_album": "Álbum Capa",
        "stamps_autor": "Kuriakin",
        "stamps_capa_estilo": "colecionador",
        "stamps_capa_legenda": "",
    }
    concluido = []
    with (
        patch.object(sw, "carregar_config", return_value=cfg),
        patch.object(sw.stamps_album, "pasta_stamps", return_value=pasta_stamps),
        patch.object(sw.cf, "publicar_ativos_estaticos", side_effect=fake_publicar),
    ):
        w2 = sw.PublicarStampsWorker(
            str(foto_fig),
            {"nome_cientifico": "Cyanocorax caeruleus", "nome_comum": "Gralha-azul"},
            usar_como_capa=True,
        )
        w2.concluido.connect(concluido.append)
        w2.run()

    assert len(concluido) == 1
    capa_final = stamps_album.obter_capa_album(pasta_stamps)
    assert capa_final["foto_origem"] == "figurinha"
    assert capa_final["figurinha_id"] == concluido[0]["foto_id"]
    assert b'data-capa="colecionador"' in arquivos_enviados["/index.html"]


def test_ui_controles_capa_painel_e_dialogos(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication, QMessageBox
    from ui.dialogs.api_settings_dialog import APISettingsDialog
    from ui.dialogs.publicar_stamps_dialog import DialogoPublicarStamps
    from ui.widgets.painel_conta_stamps import PainelContaStamps

    app = QApplication.instance() or QApplication([])  # noqa: F841
    pasta_local = tmp_path / "stamps_ui"
    foto = _criar_jpeg_com_gps(tmp_path / "capa_ui.jpg", tamanho=(500, 400))

    with patch("modules.step8_stamps.stamps_album.pasta_stamps", return_value=pasta_local):
        painel = PainelContaStamps()
        try:
            assert painel.combo_estilo_capa.count() == 5
            assert painel.btn_criar_album.text() == "Criar álbum no servidor"

            painel.carregar_de_config({
                "cloudflare_api_token": "tok_ok",
                "cloudflare_account_id": "acc1",
                "cloudflare_subdomain": "aves-ui",
                "stamps_nome_album": "album-ui",
                "stamps_capa_estilo": "caderno",
                "stamps_capa_legenda": "Capa UI",
            })
            assert painel.btn_criar_album.text() == "Atualizar álbum no servidor"
            assert painel.coletar_config()["stamps_capa_estilo"] == "caderno"
            assert painel.coletar_config()["stamps_capa_legenda"] == "Capa UI"

            painel._capa_acao = "arquivo"
            painel._capa_caminho = str(foto)
            painel._atualizar_previa_capa(pasta=pasta_local)
            assert painel.btn_remover_capa.isEnabled() is True

            salvo = painel.aplicar_alteracoes_capa_locais(pasta=pasta_local)
            assert salvo["foto_origem"] == "personalizada"
            assert painel.btn_remover_capa.isEnabled() is True

            painel._voltar_capa_automatica()
            limpo = painel.aplicar_alteracoes_capa_locais(pasta=pasta_local)
            assert limpo == {"foto_origem": "automatica"}
            assert painel.btn_remover_capa.isEnabled() is False
        finally:
            painel.close()

    salvo_cfg = {}
    with (
        patch("modules.step8_stamps.stamps_album.pasta_stamps", return_value=pasta_local),
        patch("ui.dialogs.api_settings_dialog.carregar_config", return_value={"stamps_capa_estilo": "galeria"}),
        patch("ui.dialogs.api_settings_dialog.salvar_config", side_effect=lambda c: salvo_cfg.update(c)),
        patch.object(QMessageBox, "information"),
    ):
        dlg = APISettingsDialog(aba_inicial="stamps")
        try:
            assert dlg.painel_stamps.coletar_config()["stamps_capa_estilo"] == "galeria"
            idx_vit = dlg.painel_stamps.combo_estilo_capa.findData("vitrine")
            dlg.painel_stamps.combo_estilo_capa.setCurrentIndex(idx_vit)
            dlg.painel_stamps.input_legenda_capa.setText("Serra Gaúcha")
            dlg.painel_stamps._capa_acao = "arquivo"
            dlg.painel_stamps._capa_caminho = str(foto)
            dlg.save_settings()
        finally:
            dlg.close()

    assert salvo_cfg["stamps_capa_estilo"] == "vitrine"
    assert salvo_cfg["stamps_capa_legenda"] == "Serra Gaúcha"
    assert stamps_album.obter_capa_album(pasta_local)["foto_origem"] == "personalizada"

    dlg_pub = DialogoPublicarStamps({"nome_cientifico": "Turdus rufiventris", "arquivo": "a.jpg"})
    try:
        assert dlg_pub.usar_como_capa() is False
        dlg_pub.chk_usar_como_capa.setChecked(True)
        assert dlg_pub.usar_como_capa() is True
    finally:
        dlg_pub.close()


def test_fotos_capa_padrao_multiplas_fotos_e_anticache(tmp_path):
    pasta = tmp_path / "stamps_multi"
    f1 = _criar_jpeg_com_gps(tmp_path / "f1.jpg", tamanho=(400, 300))
    f2 = _criar_jpeg_com_gps(tmp_path / "f2.jpg", tamanho=(500, 300))
    f3 = _criar_jpeg_com_gps(tmp_path / "f3.jpg", tamanho=(600, 300))
    f4 = _criar_jpeg_com_gps(tmp_path / "f4.jpg", tamanho=(700, 300))

    # Bundle vazio traz todas as 5 aves padrão dos mockups e ?v= anti-cache
    bundle_padrao = stamps_album.gerar_arquivos_album(pasta, titulo="Padrão", autor="Kuriakin")
    html_txt = bundle_padrao["/index.html"].decode("utf-8")
    assert 'href="styles.css?v=' in html_txt
    assert 'src="app.js?v=' in html_txt
    assert 'data-versao="' in html_txt
    for nome in stamps_album.FOTOS_CAPA_PADRAO:
        assert f"/assets/capas/{nome}" in bundle_padrao
        assert b"GPS" not in bundle_padrao[f"/assets/capas/{nome}"]

    # definir_fotos_capa aceita até 3 fotos, descarta a 4ª e remove EXIF/GPS de todas
    capa = stamps_album.definir_fotos_capa(pasta, [f1, f2, f3, f4], legenda="Tríptico próprio", autor_foto="Ana")
    assert capa["foto_origem"] == "personalizada"
    assert len(capa["fotos"]) == 3
    bundle_multi = stamps_album.gerar_arquivos_album(pasta, titulo="Com 3 fotos", autor="Ana")
    for entry in capa["fotos"]:
        assert f"/{entry['foto_hd']}" in bundle_multi
        assert f"/{entry['foto_thumb']}" in bundle_multi
        assert b"GPS" not in bundle_multi[f"/{entry['foto_hd']}"]
        assert b"Exif" not in bundle_multi[f"/{entry['foto_hd']}"]

    with pytest.raises(ValueError, match="pelo menos uma imagem"):
        stamps_album.definir_fotos_capa(pasta, [])

    # Trocar para 1 foto limpa as sobras das 3 anteriores
    capa_uma = stamps_album.definir_foto_capa(pasta, f4, legenda="Só uma", autor_foto="Ana")
    assert len(capa_uma["fotos"]) == 1
    restantes = {p.name for p in (pasta / "fotos" / "capa").glob("*.webp")}
    assert restantes == {f"{capa_uma['foto_id']}_t.webp", f"{capa_uma['foto_id']}_h.webp"}

    # Painel mostra miniatura padrão real ao abrir e ao trocar o estilo
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication
    from ui.widgets.painel_conta_stamps import PainelContaStamps

    app = QApplication.instance() or QApplication([])  # noqa: F841
    with patch("modules.step8_stamps.stamps_album.pasta_stamps", return_value=tmp_path / "vazio"):
        painel = PainelContaStamps()
        try:
            assert not painel.lbl_previa_capa.pixmap().isNull()
            assert "padrão dos mockups" in painel.lbl_info_capa.text()
            idx_vit = painel.combo_estilo_capa.findData("vitrine")
            painel.combo_estilo_capa.setCurrentIndex(idx_vit)
            assert not painel.lbl_previa_capa.pixmap().isNull()
            painel._capa_acao = "arquivo"
            painel._capa_caminhos = [str(f1), str(f2)]
            painel._capa_caminho = str(f1)
            params = painel.coletar_parametros_provisionamento()
            assert params["capa_caminhos"] == [str(f1), str(f2)]
            assert params["capa_caminho"] == str(f1)
        finally:
            painel.close()


# ------------------------------------------------------------ Página 2 / schema v2


def test_pagina2_classificacao_endemismo_conservacao_e_selos():
    # Endemismo não confunde "Não endêmico do Brasil" com "Endêmica"
    assert stamps_album.extrair_endemismo({"endemismo": "Não endêmico do Brasil"}) == ("nativa", "Nativa")
    assert stamps_album.extrair_endemismo({"ocorrencia_brasil": "Endêmica do Brasil"}) == (
        "endemica",
        "Endêmica do Brasil",
    )
    assert stamps_album.extrair_endemismo({"ocorrencia_brasil": "Introduzida"}) == ("introduzida", "Introduzida")

    # Tipo de área separa biomas terrestres de costeira/marinha, água continental e exterior
    assert stamps_album.classificar_tipo_area("Mata Atlântica") == ("bioma_terrestre", "Mata Atlântica")
    assert stamps_album.classificar_tipo_area("Zona Econômica Exclusiva, 200 milhas") == (
        "zona_costeira_marinha",
        "Área costeira e marinha",
    )
    assert stamps_album.classificar_tipo_area("Massa Dagua Continental") == (
        "agua_continental",
        "Águas continentais",
    )
    assert stamps_album.classificar_tipo_area("Não mapeado", pais="Argentina") == ("exterior", "")

    # CITES separado de ameacada; I/NC e CR (PEX) reconhecidos
    c_i_nc = stamps_album.extrair_conservacao({"status_cites": "I/NC"})
    assert c_i_nc["anexos_cites"] == ["I"]
    assert c_i_nc["ameacada"] is False

    c_pex = stamps_album.extrair_conservacao({"categoria_icmbio": "CR (PEX)"})
    assert c_pex["mma_sigla"] == "CR (PEX)"
    assert c_pex["ameacada"] is True

    # Multi-selo sem short-circuit
    selos_lear = stamps_album.selos_especiais(
        {
            "nome_cientifico": "Anodorhynchus leari",
            "ocorrencia_brasil": "Endêmica do Brasil",
            "iucn_status": "Em Perigo (EN)",
        },
        conservacao=stamps_album.extrair_conservacao(
            {"nome_cientifico": "Anodorhynchus leari", "iucn_status": "Em Perigo (EN)"},
            completar_listas=True,
        ),
    )
    assert "Endêmica do Brasil" in selos_lear
    assert "Ameaçada (MMA: EN)" in selos_lear
    assert "Ameaçada (IUCN: EN)" in selos_lear
    assert "CITES Anexo I" in selos_lear

    selos_rourei = stamps_album.selos_especiais(
        {
            "nome_cientifico": "Nemosia rourei",
            "ocorrencia_brasil": "Endêmica do Brasil",
            "iucn_status": "Criticamente em Perigo (CR)",
        },
        conservacao=stamps_album.extrair_conservacao(
            {"nome_cientifico": "Nemosia rourei", "iucn_status": "Criticamente em Perigo (CR)"},
            completar_listas=True,
        ),
    )
    assert "Endêmica do Brasil" in selos_rourei
    assert "Ameaçada (MMA: CR)" in selos_rourei
    assert "Ameaçada (IUCN: CR)" in selos_rourei

    # Amazona vinacea: MMA real é VU (e IUCN EN, CITES I)
    cons_vinacea = stamps_album.extrair_conservacao(
        {"nome_cientifico": "Amazona vinacea", "iucn_status": "Em Perigo (EN)"},
        completar_listas=True,
    )
    assert cons_vinacea["mma_sigla"] == "VU"
    assert cons_vinacea["anexos_cites"] == ["I"]
    selos_vinacea = stamps_album.selos_especiais(
        {"nome_cientifico": "Amazona vinacea", "iucn_status": "Em Perigo (EN)"},
        conservacao=cons_vinacea,
    )
    assert selos_vinacea == ["Ameaçada (MMA: VU)", "Ameaçada (IUCN: EN)", "CITES Anexo I"]


def test_dados_exif_xmp_rank_superior_e_preserva_favorita(tmp_path):
    foto = _criar_jpeg_com_gps(tmp_path / "exif_completa.jpg", tamanho=(400, 300))
    pasta = tmp_path / "stamps_v2"

    reg_falso = {
        "dados": {
            ("Taxonomia", "ScientificName"): "Amazona vinacea",
            ("Taxonomia", "CommonName"): "Papagaio-de-peito-roxo",
            ("Taxonomia", "Family"): "Psittacidae",
            ("Taxonomia", "Order"): "Psittaciformes",
            ("Geografia", "Country"): "Brasil",
            ("Geografia", "State"): "PR",
            ("Geografia", "City"): "Morretes",
            ("Geografia", "Biome"): "Mata Atlântica",
            ("Geografia", "Endemism"): "Não endêmico do Brasil",
            ("Conservacao", "IUCN"): "Em Perigo (EN)",
        }
    }
    with patch("modules.step8_stamps.stamps_album.registro_ibirder.ler_registro", return_value=reg_falso):
        lidos = stamps_album.dados_do_registro_exif(foto)

    assert lidos["nome_cientifico"] == "Amazona vinacea"
    assert lidos["municipio"] == "Morretes"
    assert lidos["ocorrencia_brasil"] == "Nativa"
    assert lidos["data_foto"] == "2026-12-25 08:15:30"
    assert "latitude" in lidos and "longitude" in lidos

    # Republicar com favorita=None preserva favorita=True já salva
    item1 = stamps_album.adicionar_figurinha(
        pasta, foto, {"nome_cientifico": "Turdus rufiventris", "nome_comum": "Sabiá-laranjeira"}, favorita=True
    )
    assert item1["favorita"] is True
    item2 = stamps_album.adicionar_figurinha(
        pasta, foto, {"nome_cientifico": "Turdus rufiventris", "nome_comum": "Sabiá-laranjeira"}, favorita=None
    )
    assert item2["favorita"] is True

    # rank familia/ordem zera genero
    foto_fam = _criar_jpeg_com_gps(tmp_path / "familia.jpg", tamanho=(300, 200))
    item_fam = stamps_album.adicionar_figurinha(
        pasta, foto_fam, {"nome_cientifico": "Furnariidae", "rank": "familia"}
    )
    assert item_fam["rank"] == "familia"
    assert item_fam["genero"] == ""

    foto_ord = _criar_jpeg_com_gps(tmp_path / "ordem.jpg", tamanho=(300, 210))
    item_ord = stamps_album.adicionar_figurinha(
        pasta, foto_ord, {"nome_cientifico": "Passeriformes", "rank": "ordem"}
    )
    assert item_ord["rank"] == "ordem"
    assert item_ord["genero"] == ""


def test_dialogo_favorita_aviso_nota_e_publicacao_sem_sessao(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication, QPushButton
    from types import SimpleNamespace
    from ui import janela_principal as jp
    from ui.dialogs.publicar_stamps_dialog import DialogoPublicarStamps

    app = QApplication.instance() or QApplication([])  # noqa: F841

    dlg = DialogoPublicarStamps(
        {
            "nome_cientifico": "Amazona vinacea",
            "nome_comum": "Papagaio-de-peito-roxo",
            "municipio": "São José",
            "estado": "SC",
            "bioma": "Mata Atlântica",
            "arquivo": "papagaio.jpg",
        },
        ocultar_sugerido=True,
        motivo_sugestao="MMA: VU",
    )
    try:
        assert dlg.favorita() is False
        dlg.chk_favorita.setChecked(True)
        assert dlg.favorita() is True
        assert "município ocultado" in dlg.lbl_local.text()
        assert dlg.lbl_aviso_nota.isHidden() is True
        # Detecção sem acento e case-insensitive
        dlg.txt_nota.setPlainText("Visto em sao jose ao amanhecer")
        assert dlg.lbl_aviso_nota.isHidden() is False
        dlg.chk_ocultar_municipio.setChecked(False)
        assert dlg.lbl_aviso_nota.isHidden() is True
    finally:
        dlg.close()

    # _publicar_stamps publica foto já processada mesmo com session_logger.buffer vazio
    foto = _criar_jpeg_com_gps(tmp_path / "antiga.jpg", tamanho=(400, 300))
    capturado = {}

    class _DlgFalso:
        def __init__(self, resumo, **_kw):
            capturado["resumo"] = resumo

        def exec(self):
            return True

        def nota(self):
            return "Foto antiga"

        def ocultar_municipio(self):
            return True

        def usar_como_capa(self):
            return False

        def favorita(self):
            return True

    class _WorkerFalso:
        def __init__(self, caminho, dados, **kw):
            capturado["caminho"] = caminho
            capturado["dados"] = dados
            capturado["kw"] = kw
            self.progresso = SimpleNamespace(connect=lambda *_a: None)
            self.concluido = SimpleNamespace(connect=lambda *_a: None)
            self.falhou = SimpleNamespace(connect=lambda *_a: None)

        def isRunning(self):
            return False

        def start(self):
            capturado["iniciou"] = True

    janela_falsa = SimpleNamespace(
        caminho_imagem_atual=str(foto),
        session_logger=SimpleNamespace(buffer=[]),
        worker_stamps=None,
        especie_em_processamento="",
        status_bar=SimpleNamespace(showMessage=lambda *_a: None),
        btn_publicar_stamps=QPushButton("Publicar no iBirder Stamps"),
        _ao_publicar_stamps=lambda *_a: None,
        _ao_falhar_stamps=lambda *_a: None,
    )
    cfg = {
        "cloudflare_api_token": "tok_ok",
        "cloudflare_account_id": "acc_ok",
        "cloudflare_subdomain": "aves-ok",
        "stamps_nome_album": "meu-album",
    }
    exif_simulado = {
        "nome_cientifico": "Amazona vinacea",
        "nome_comum": "Papagaio-de-peito-roxo",
        "municipio": "Morretes",
        "estado": "PR",
        "bioma": "Mata Atlântica",
        "data_foto": "2025-05-10 07:30:00",
        "latitude": -25.47,
        "longitude": -48.83,
    }
    with (
        patch("modules.step8_stamps.stamps_album.dados_do_registro_exif", return_value=exif_simulado),
        patch("ui.janela_principal.carregar_config", return_value=cfg),
        patch("ui.dialogs.publicar_stamps_dialog.DialogoPublicarStamps", _DlgFalso),
        patch("modules.step8_stamps.stamps_worker.PublicarStampsWorker", _WorkerFalso),
    ):
        jp.JanelaPrincipal._publicar_stamps(janela_falsa)

    assert capturado["iniciou"] is True
    assert capturado["resumo"]["nome_cientifico"] == "Amazona vinacea"
    assert capturado["resumo"]["municipio"] == "Morretes"
    assert capturado["kw"]["favorita"] is True
    assert capturado["kw"]["ocultar_municipio"] is True


def test_catalogo_familias_integridade_icones_e_bundle(tmp_path):
    from core.paths import APP_DIR
    from modules.step8_stamps import familias_catalogo

    pasta_assets = APP_DIR / "assets" / "stamps_familias"
    assert pasta_assets.is_dir()

    licenca_txt = (pasta_assets / "LICENCA.md").read_text(encoding="utf-8")
    assert "huashu-bird-sticker" in licenca_txt
    assert "CC BY 4.0" in licenca_txt

    cat = familias_catalogo.carregar_catalogo_familias()
    ordens = cat["ordens"]
    familias = cat["familias"]
    assert len(ordens) == 45
    assert sum(1 for o in ordens if o["brasil"]) == 32
    assert len(familias) == 251
    assert sum(1 for f in familias if f["brasil"]) == 100

    ordens_ids = {o["id"] for o in ordens}
    for fam in familias:
        assert fam["ordem"] in ordens_ids
        assert fam["nome_pt"].strip()
        assert fam["icone"].startswith("assets/familias/")
        arq = pasta_assets / Path(fam["icone"]).name
        assert arq.is_file(), f"Ícone ausente: {arq}"
        if arq.suffix == ".webp":
            raw = arq.read_bytes()
            assert b"EXIF" not in raw and b"GPS" not in raw and b"XMP " not in raw
            with Image.open(arq) as im:
                assert max(im.size) <= 200
                assert len(im.getexif()) == 0

    # Degradação limpa quando assets_dir customizado não tem stamps_familias/
    assert familias_catalogo.carregar_assets_familias(assets_dir=tmp_path) == {}
    assert familias_catalogo.carregar_catalogo_familias(assets_dir=tmp_path) == {}

    # Bundle real contém catalogo JSON, os 251 ícones e as seções #taxonomia / #familia
    bundle = stamps_album.gerar_arquivos_album(tmp_path / "stamps_tax")
    html_txt = bundle["/index.html"].decode("utf-8")
    assert 'id="taxonomia"' in html_txt
    assert 'id="familia"' in html_txt
    assert "/assets/familias_catalogo.json" in bundle
    for fam in familias:
        assert f"/{fam['icone']}" in bundle
