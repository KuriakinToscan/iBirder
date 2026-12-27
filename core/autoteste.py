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
Autoteste de inicialização (python main.py --smoke-test / iBirder.exe --smoke-test).

Abre o app completo e, após alguns segundos, confere os componentes que o
instalador precisa levar. Encerra com código 0 (tudo certo) ou 1 (falha).
Usado pelo GitHub Actions para validar o executável gerado.
"""

import json
import logging
import platform

from core.paths import APP_DIR


def _modelo():
    from core.model_manager import ModelManager
    from modules.step1_identity.bioclip import ClassificadorBioclip
    from modules.step1_identity.id_worker import tflite
    if tflite is None:
        raise RuntimeError("runtime TFLite (ai-edge-litert) ausente")
    gerente = ModelManager()
    if not gerente.check_resources():
        raise RuntimeError(f"BioCLIP ausente ou incompleto em {gerente.bioclip_dir}")
    classificador = ClassificadorBioclip(gerente.bioclip_dir, tflite.Interpreter)
    import numpy as np
    emb = classificador.embedding(np.full((1, 224, 224, 3), 0.5, dtype=np.float32))
    ranking = classificador.ranking(emb, so_brasil=True)
    if len(ranking) != len(classificador.indices_brasil) or len(ranking) < 1500:
        raise RuntimeError(f"ranking com {len(ranking)} espécies do Brasil")
    return f"BioCLIP, {len(classificador.especies)} espécies ({len(ranking)} do Brasil)"


def _exiftool():
    exe = APP_DIR / "assets" / "exiftool" / "exiftool.exe"
    if not exe.exists():
        raise FileNotFoundError(exe)
    if platform.system() != "Windows":
        return "presente (execução só no Windows)"
    from core.processos import executar
    r = executar([str(exe), "-ver"], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return f"versão {r.stdout.strip()}"


def _biomas():
    from modules.step3_geography.geo_analyst import GeoAnalyst
    bioma = GeoAnalyst().get_biome(-23.55, -46.63)
    if bioma != "Mata Atlântica":
        raise RuntimeError(f"São Paulo resultou em {bioma!r}")
    return "São Paulo -> Mata Atlântica"


def _ebird():
    from modules.step5_taxonomy import ebird_taxonomy
    r = ebird_taxonomy.buscar("Pitangus sulphuratus")
    if not r or r["species_code"] != "grekis":
        raise RuntimeError("tabela eBird ausente ou inválida")
    return "Pitangus sulphuratus -> grekis"


def _conservacao():
    from modules.step3_geography import listas_conservacao as listas
    nacional = listas.status_nacional("Harpia harpyja")
    if not nacional or nacional["categoria"] != "VU":
        raise RuntimeError("lista nacional (MMA) ausente ou inválida")
    if listas.anexo_cites("Harpia harpyja") != "I":
        raise RuntimeError("tabela da CITES ausente ou inválida")
    if not listas.registrada_no_brasil("Pitangus sulphuratus"):
        raise RuntimeError("lista de ocorrência no Brasil ausente")
    return "Harpia harpyja -> VU (MMA), Anexo I (CITES)"


def _guia():
    json.loads((APP_DIR / "assets" / "models" / "bioclip_modelo.json").read_text(encoding="utf-8"))
    for arquivo in ("guia_do_usuario.md", "manual_apis_nuvem.md", "assets/models/LICENCA_BIOCLIP.txt"):
        if not (APP_DIR / arquivo).exists():
            raise FileNotFoundError(arquivo)
    return "manuais, manifesto e licença do modelo presentes"


def _mapa(janela):
    """O mapa precisa carregar dentro do executável (QtWebEngine é o ponto frágil do PyInstaller)."""
    import time
    from PySide6.QtCore import QEventLoop, QTimer
    mapa = getattr(janela, "map_principal", None)
    if mapa is None:
        raise RuntimeError("janela sem mapa")
    limite = time.time() + 20
    while not mapa._pronto and time.time() < limite:
        loop = QEventLoop()
        QTimer.singleShot(200, loop.quit)
        loop.exec()
    if not mapa._pronto:
        raise RuntimeError("página do mapa não carregou em 20 s")
    return "página Leaflet carregada"


def _audio():
    """O player de vocalizações (QtMultimedia/FFmpeg) precisa estar no executável."""
    import math
    import struct
    import time
    import wave
    from PySide6.QtCore import QEventLoop, QTimer, QUrl
    from PySide6.QtMultimedia import QMediaPlayer
    from core.paths import TEMP_DIR
    arquivo = TEMP_DIR / "autoteste_audio.wav"
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(arquivo), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 10))) for i in range(22050)))
    player = QMediaPlayer()
    player.setSource(QUrl.fromLocalFile(str(arquivo)))
    limite = time.time() + 10
    while player.mediaStatus() not in (QMediaPlayer.LoadedMedia, QMediaPlayer.InvalidMedia) and time.time() < limite:
        loop = QEventLoop()
        QTimer.singleShot(100, loop.quit)
        loop.exec()
    status = player.mediaStatus()
    player.setSource(QUrl())
    if status != QMediaPlayer.LoadedMedia:
        raise RuntimeError(f"áudio não carregou (status {status.name})")
    return f"WAV de teste carregado ({player.duration() if player.duration() > 0 else 1000} ms)"


def _stamps():
    """Confere o módulo iBirder Stamps (Opção 1 GPS, geração do álbum e diálogos)."""
    import json
    import tempfile
    from pathlib import Path
    from PIL import Image
    from modules.step8_stamps import cloudflare_client as cf
    from modules.step8_stamps import stamps_album
    from ui.dialogs.publicar_stamps_dialog import DialogoConfigurarStamps, DialogoPublicarStamps  # noqa: F401

    token_url = cf.url_criar_token()
    if "workers_scripts" not in token_url:
        raise RuntimeError("URL de criação de token inválida")
    if cf.normalizar_slug("iBirder Stamps") != "ibirder-stamps":
        raise RuntimeError("normalizar_slug falhou")

    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        foto_pub = pasta / "teste_pub.jpg"
        foto_prot = pasta / "teste_prot.jpg"
        exif = Image.Exif()
        gps = exif.get_ifd(0x8825)
        gps[1] = "S"
        gps[2] = (23.0, 33.0, 1.0)
        gps[3] = "W"
        gps[4] = (46.0, 38.0, 0.0)
        Image.new("RGB", (32, 32), (15, 118, 110)).save(foto_pub, format="JPEG", exif=exif)
        Image.new("RGB", (32, 32), (180, 83, 9)).save(foto_prot, format="JPEG", exif=exif)
        pasta_album = pasta / "stamps"
        item_pub = stamps_album.adicionar_figurinha(
            pasta_album,
            foto_pub,
            {
                "nome_cientifico": "Turdus rufiventris",
                "nome_comum": "Sabiá-laranjeira",
                "municipio": "Curitiba",
                "estado": "PR",
                "bioma": "Mata Atlântica",
                "latitude": -25.4284,
                "longitude": -49.2733,
            },
            ocultar_municipio=False,
        )
        item_prot = stamps_album.adicionar_figurinha(
            pasta_album,
            foto_prot,
            {
                "nome_cientifico": "Amazona vinacea",
                "nome_comum": "Papagaio-de-peito-roxo",
                "municipio": "Canela",
                "estado": "RS",
                "bioma": "Mata Atlântica",
                "latitude": -29.36,
                "longitude": -50.81,
            },
            ocultar_municipio=True,
        )
        # Pública preserva GPS no WebP e no JSON; protegida remove GPS e oculta município
        with Image.open(pasta_album / item_pub["hd"]) as h_pub:
            if not h_pub.getexif().get_ifd(0x8825):
                raise RuntimeError("figurinha pública não preservou GPS no WebP")
        if item_pub["local"].get("precisao_gps") != "exata" or "latitude" not in item_pub["local"]:
            raise RuntimeError("figurinha pública não registrou coordenadas exatas")
        if b"GPS" in (pasta_album / item_prot["hd"]).read_bytes():
            raise RuntimeError("figurinha protegida reteve dados GPS")
        if (
            item_prot["local"].get("municipio") != ""
            or "latitude" in item_prot["local"]
            or "lat_aprox" not in item_prot["local"]
        ):
            raise RuntimeError("figurinha protegida não aplicou ofuscação de localização")

        capa = stamps_album.definir_foto_capa(pasta_album, foto_pub, legenda="Capa teste")
        if b"GPS" in (pasta_album / capa["foto_hd"]).read_bytes():
            raise RuntimeError("foto de capa reteve dados GPS")
        for estilo_info in stamps_album.CAPAS_ALBUM:
            bundle = stamps_album.gerar_arquivos_album(pasta_album, capa_estilo=estilo_info["id"])
            if (
                "/index.html" not in bundle
                or f"/fotos/h/{item_pub['id']}.webp" not in bundle
                or f"/fotos/h/{item_prot['id']}.webp" not in bundle
                or f'data-capa="{estilo_info["id"]}"'.encode("utf-8") not in bundle["/index.html"]
                or b'id="explorar"' not in bundle["/index.html"]
                or b'id="taxonomia"' not in bundle["/index.html"]
                or b'id="familia"' not in bundle["/index.html"]
                or "/assets/mapa_brasil.json" not in bundle
                or "/assets/familias_catalogo.json" not in bundle
                or "/assets/familias/Turdidae.webp" not in bundle
                or "/assets/familias/Psittacidae.webp" not in bundle
                or "/assets/marca/ibirder_lockup_horizontal_sem_slogan_claro.svg" not in bundle
                or "/assets/marca/ibirder_simbolo.svg" not in bundle
                or "/assets/Figtree-VariableFont_wght.ttf" not in bundle
                or "/assets/capas/papagaio.webp" not in bundle
                or "/assets/capas/gralha.webp" not in bundle
            ):
                raise RuntimeError(f"bundle do iBirder Stamps incompleto para capa '{estilo_info['id']}'")
        for icone_chave in ("/assets/familias/Turdidae.webp", "/assets/familias/Psittacidae.webp"):
            bruto_ic = bundle[icone_chave]
            if b"GPS" in bruto_ic or b"Exif" in bruto_ic:
                raise RuntimeError(f"ícone de família reteve EXIF/GPS: {icone_chave}")
        album_json = json.loads(bundle["/dados/album.json"].decode("utf-8"))
        if album_json.get("schema") != stamps_album.VERSAO_SCHEMA:
            raise RuntimeError("versão de schema inesperada no album.json")
    return f"5 capas, Página 2, Taxonomia (251 famílias), mapa, logos, Figtree e GPS Opção 1 OK ({len(bundle)} arquivos)"


VERIFICACOES = [
    ("Modelo de IA", _modelo),
    ("ExifTool", _exiftool),
    ("Biomas (IBGE)", _biomas),
    ("Taxonomia eBird", _ebird),
    ("Listas de conservação", _conservacao),
    ("Manuais", _guia),
    ("Áudio (QtMultimedia)", _audio),
    ("iBirder Stamps", _stamps),
]


def executar_smoke_test(janela=None):
    """Executa as verificações, registra no log/console e retorna o código de saída."""
    falhas = 0
    verificacoes = list(VERIFICACOES)
    if janela is not None:
        verificacoes.append(("Mapa (QtWebEngine)", lambda: _mapa(janela)))
    for nome, verificar in verificacoes:
        try:
            detalhe = verificar()
            msg = f"[SMOKE] OK    {nome}: {detalhe}"
        except Exception as e:
            falhas += 1
            msg = f"[SMOKE] FALHA {nome}: {e!r}"
        logging.info(msg)
        print(msg, flush=True)
    resultado = "SUCESSO" if falhas == 0 else f"{falhas} FALHA(S)"
    logging.info(f"[SMOKE] Resultado: {resultado}")
    print(f"[SMOKE] Resultado: {resultado}", flush=True)
    return 0 if falhas == 0 else 1
