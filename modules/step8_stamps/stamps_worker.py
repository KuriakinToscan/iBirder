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

"""Threads Qt para validação da conta, criação do servidor e publicação no iBirder Stamps."""

import logging

import requests
from PySide6.QtCore import QThread, Signal

from core.config import atualizar_config, carregar_config
from modules.step8_stamps import cloudflare_client as cf
from modules.step8_stamps import stamps_album


class VerificarContaStampsWorker(QThread):
    concluido = Signal(dict)
    falhou = Signal(str)

    def __init__(self, token, parent=None):
        super().__init__(parent)
        self.token = (token or "").strip()

    def run(self):
        try:
            info = cf.verificar_token_e_conta(self.token)
            self.concluido.emit(info)
        except cf.ErroCloudflare as e:
            self.falhou.emit(str(e))
        except requests.RequestException as e:
            logging.error(f"[Stamps] Erro de rede ao verificar conta: {e}")
            self.falhou.emit("Sem conexão com a Cloudflare. Verifique a internet e tente de novo.")
        except Exception as e:
            logging.exception("[Stamps] Falha inesperada ao verificar conta")
            self.falhou.emit(f"Falha inesperada ao verificar a conta: {e}")


class ProvisionarStampsWorker(QThread):
    progresso = Signal(str)
    concluido = Signal(dict)
    falhou = Signal(str)

    def __init__(self, parametros, parent=None):
        super().__init__(parent)
        self.parametros = dict(parametros)

    def run(self):
        try:
            p = self.parametros
            resultado = cf.configurar_espaco_servidor(
                token=p["cloudflare_api_token"],
                subdominio_desejado=p.get("cloudflare_subdomain", ""),
                nome_album=p.get("stamps_nome_album", "ibirder-stamps"),
                titulo_album=p.get("stamps_titulo_album", "Meu álbum de aves"),
                autor=p.get("stamps_autor", ""),
                noindex=bool(p.get("stamps_noindex", True)),
                progresso=self.progresso.emit,
            )
            atualizar_config(
                cloudflare_api_token=p["cloudflare_api_token"],
                cloudflare_account_id=resultado["account_id"],
                cloudflare_account_name=resultado["account_name"],
                cloudflare_subdomain=resultado["subdominio"],
                stamps_nome_album=resultado["nome_album"],
                stamps_titulo_album=p.get("stamps_titulo_album", "Meu álbum de aves"),
                stamps_autor=p.get("stamps_autor", ""),
                stamps_noindex=bool(p.get("stamps_noindex", True)),
                stamps_ocultar_municipio_ameacadas=bool(p.get("stamps_ocultar_municipio_ameacadas", True)),
            )
            self.concluido.emit(resultado)
        except cf.ErroCloudflare as e:
            self.falhou.emit(str(e))
        except requests.RequestException as e:
            logging.error(f"[Stamps] Erro de rede ao criar álbum no servidor: {e}")
            self.falhou.emit("Sem conexão com a Cloudflare. Verifique a internet e tente de novo.")
        except Exception as e:
            logging.exception("[Stamps] Falha inesperada ao criar álbum no servidor")
            self.falhou.emit(f"Falha inesperada ao criar o álbum no servidor: {e}")


class PublicarStampsWorker(QThread):
    progresso = Signal(str)
    concluido = Signal(dict)
    falhou = Signal(str)

    def __init__(self, caminho_foto, dados, nota="", ocultar_municipio=False, data_foto=None, parent=None):
        super().__init__(parent)
        self.caminho_foto = caminho_foto
        self.dados = dict(dados or {})
        self.nota = nota
        self.ocultar_municipio = bool(ocultar_municipio)
        self.data_foto = data_foto

    def run(self):
        try:
            config = carregar_config()
            token = (config.get("cloudflare_api_token") or "").strip()
            account_id = (config.get("cloudflare_account_id") or "").strip()
            subdominio = (config.get("cloudflare_subdomain") or "").strip()
            nome_album = cf.normalizar_slug(config.get("stamps_nome_album") or "ibirder-stamps")
            if not (token and account_id and subdominio):
                raise cf.ErroCloudflare("Configure e crie seu álbum iBirder Stamps antes de publicar.")

            self.progresso.emit("Preparando figurinha em WebP sem GPS...")
            pasta = stamps_album.pasta_stamps()
            figurinha = stamps_album.adicionar_figurinha(
                pasta,
                self.caminho_foto,
                self.dados,
                nota=self.nota,
                ocultar_municipio=self.ocultar_municipio,
                data_foto=self.data_foto,
            )

            self.progresso.emit("Montando arquivos do álbum...")
            arquivos = stamps_album.gerar_arquivos_album(
                pasta,
                titulo=config.get("stamps_titulo_album") or "Meu álbum de aves",
                autor=config.get("stamps_autor") or "",
                noindex=bool(config.get("stamps_noindex", True)),
            )

            res = cf.publicar_ativos_estaticos(
                token,
                account_id,
                nome_album,
                arquivos,
                progresso=self.progresso.emit,
            )
            res["url"] = cf.url_album(nome_album, subdominio)
            res["foto_id"] = figurinha["id"]
            res["numero"] = figurinha["numero"]
            self.concluido.emit(res)
        except cf.ErroCloudflare as e:
            self.falhou.emit(str(e))
        except requests.RequestException as e:
            logging.error(f"[Stamps] Erro de rede ao publicar figurinha: {e}")
            self.falhou.emit("Sem conexão com a Cloudflare. Verifique a internet e tente de novo.")
        except Exception as e:
            logging.exception("[Stamps] Falha inesperada ao publicar figurinha")
            self.falhou.emit(f"Falha inesperada ao publicar no iBirder Stamps: {e}")
