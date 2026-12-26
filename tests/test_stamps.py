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
    foto_id, thumb_bytes, hd_bytes = stamps_album.preparar_imagens_figurinha(foto)

    assert len(foto_id) == 12
    with Image.open(io.BytesIO(thumb_bytes)) as t:
        assert t.format == "WEBP"
        assert max(t.size) <= stamps_album.LADO_THUMB
        # Orientação 6 (90° CW) deve ter invertido largura/altura
        assert t.height > t.width
        assert len(t.getexif()) == 0
    with Image.open(io.BytesIO(hd_bytes)) as h:
        assert h.format == "WEBP"
        assert max(h.size) <= stamps_album.LADO_HD
        assert h.height > h.width
        assert len(h.getexif()) == 0
    assert b"GPS" not in thumb_bytes
    assert b"GPS" not in hd_bytes
    assert b"Exif" not in hd_bytes


def test_privacidade_especie_ameacada_vs_comum():
    geo_ameacada, motivo = inat_publicador.sugerir_geoprivacidade("Amazona vinacea")
    assert geo_ameacada == "obscured"
    assert motivo

    loc_ameacada = stamps_album.local_publico(
        {"municipio": "Gramado", "estado": "RS", "bioma": "Mata Atlântica", "latitude": -29.3, "longitude": -50.8},
        ocultar_municipio=True,
    )
    assert loc_ameacada["municipio"] == ""
    assert loc_ameacada["estado"] == "RS"
    assert loc_ameacada["municipio_ocultado"] is True
    assert "latitude" not in loc_ameacada and "longitude" not in loc_ameacada

    geo_comum, _ = inat_publicador.sugerir_geoprivacidade("Turdus rufiventris")
    assert geo_comum == "open"
    loc_comum = stamps_album.local_publico(
        {"municipio": "Curitiba", "estado": "PR", "bioma": "Mata Atlântica"},
        ocultar_municipio=False,
    )
    assert loc_comum["municipio"] == "Curitiba"

    especial, texto_esp = stamps_album.especie_especial({"categoria_icmbio": "EN"})
    assert especial is True and "EN" in texto_esp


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
        "categoria_icmbio": "EN",
        "latitude": -29.36,
        "longitude": -50.81,
    }
    item1 = stamps_album.adicionar_figurinha(pasta, foto, dados, nota="Primeira nota", ocultar_municipio=True)
    item2 = stamps_album.adicionar_figurinha(pasta, foto, dados, nota="Nota atualizada", ocultar_municipio=True)
    assert item1["id"] == item2["id"]
    assert item1["numero"] == item2["numero"] == 1

    album_salvo = stamps_album.carregar_album(pasta)
    assert len(album_salvo["figurinhas"]) == 1
    assert album_salvo["figurinhas"][0]["nota"] == "Nota atualizada"

    bundle = stamps_album.gerar_arquivos_album(pasta, titulo="Álbum Teste", autor="Ana", noindex=True)
    esperados = {
        "/index.html",
        "/styles.css",
        "/app.js",
        "/manifest.webmanifest",
        "/dados/album.json",
        f"/fotos/t/{item1['id']}.webp",
        f"/fotos/h/{item1['id']}.webp",
    }
    assert esperados.issubset(bundle.keys())
    assert b'content="noindex, nofollow"' in bundle["/index.html"]
    dados_json = json.loads(bundle["/dados/album.json"].decode("utf-8"))
    assert "latitude" not in bundle["/dados/album.json"].decode("utf-8")
    assert dados_json["figurinhas"][0]["local"]["municipio"] == ""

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


@pytest.mark.parametrize("id_layout", ("completo", "ficha"))
@pytest.mark.parametrize("largura,altura", ((1366, 705), (1000, 680)))
def test_layouts_com_rotulos_reais_stamps(id_layout, largura, altura):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QApplication, QLabel, QPushButton
    from ui import estado_identificacao as ei
    from ui.custom_widgets import ImageCardWidget
    from ui.layouts import LAYOUTS, Paineis

    app = QApplication.instance() or QApplication([])  # noqa: F841
    p = Paineis(**{f.name: QLabel(f.name) for f in fields(Paineis)})
    p.foto = ImageCardWidget()
    p.referencia = ImageCardWidget()
    p.btn_lens = QPushButton("Pesquisar com Google Lens")
    p.btn_fonte = QPushButton("Ver origem da foto")
    p.btn_nova = QPushButton("Nova identificação")
    p.btn_publicar = QPushButton("Publicar no iNaturalist")
    p.btn_stamps = QPushButton("Publicar no iBirder Stamps")
    p.btn_gravar = QPushButton("Gravar na foto")
    p.buscas = QLabel("WikiAves  eBird  Google")

    raiz = LAYOUTS[id_layout].montar(p, ei.EstadoIdentificacao())
    raiz.resize(largura, altura)
    raiz.show()
    QApplication.processEvents()
    try:
        nova_dir = p.btn_nova.mapTo(raiz, QPoint(p.btn_nova.width(), 0)).x()
        pub_esq = p.btn_publicar.mapTo(raiz, QPoint(0, 0)).x()
        stamps_esq = p.btn_stamps.mapTo(raiz, QPoint(0, 0)).x()
        gravar_dir = p.btn_gravar.mapTo(raiz, QPoint(p.btn_gravar.width(), 0)).x()
        assert pub_esq - nova_dir >= 24, (id_layout, largura, pub_esq - nova_dir)
        assert stamps_esq >= p.btn_publicar.mapTo(raiz, QPoint(p.btn_publicar.width(), 0)).x()
        assert gravar_dir <= largura, (id_layout, largura, gravar_dir)
    finally:
        raiz.close()
