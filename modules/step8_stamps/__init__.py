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

"""Módulo iBirder Stamps: álbum online de figurinhas hospedado na Cloudflare."""

from modules.step8_stamps.cloudflare_client import (
    ErroCloudflare,
    URL_CADASTRO_CLOUDFLARE,
    URL_TOKENS_CLOUDFLARE,
    configurar_espaco_servidor,
    garantir_subdominio,
    hash_ativo,
    normalizar_slug,
    obter_subdominio,
    publicar_ativos_estaticos,
    url_album,
    url_criar_token,
    verificar_token_e_conta,
)
from modules.step8_stamps.familias_catalogo import carregar_catalogo_familias
from modules.step8_stamps.stamps_album import (
    CAPAS_ALBUM,
    CAPA_PADRAO,
    FOTOS_CAPA_PADRAO,
    FOTOS_CAPA_PADRAO_POR_ESTILO,
    adicionar_figurinha,
    carregar_album,
    classificar_tipo_area,
    dados_do_registro_exif,
    definir_foto_capa,
    definir_foto_capa_da_figurinha,
    definir_fotos_capa,
    especie_especial,
    extrair_conservacao,
    extrair_endemismo,
    gerar_arquivos_album,
    ler_gps_foto,
    limpar_foto_capa,
    local_publico,
    normalizar_estilo_capa,
    obter_capa_album,
    ofuscar_coordenadas,
    pasta_stamps,
    preparar_imagens_capa,
    preparar_imagens_figurinha,
    salvar_album,
    selos_especiais,
)

__all__ = [
    "CAPAS_ALBUM",
    "CAPA_PADRAO",
    "FOTOS_CAPA_PADRAO",
    "FOTOS_CAPA_PADRAO_POR_ESTILO",
    "ErroCloudflare",
    "URL_CADASTRO_CLOUDFLARE",
    "URL_TOKENS_CLOUDFLARE",
    "configurar_espaco_servidor",
    "garantir_subdominio",
    "hash_ativo",
    "normalizar_slug",
    "obter_subdominio",
    "publicar_ativos_estaticos",
    "url_album",
    "url_criar_token",
    "verificar_token_e_conta",
    "adicionar_figurinha",
    "carregar_album",
    "carregar_catalogo_familias",
    "classificar_tipo_area",
    "dados_do_registro_exif",
    "definir_foto_capa",
    "definir_foto_capa_da_figurinha",
    "definir_fotos_capa",
    "especie_especial",
    "extrair_conservacao",
    "extrair_endemismo",
    "gerar_arquivos_album",
    "ler_gps_foto",
    "limpar_foto_capa",
    "local_publico",
    "normalizar_estilo_capa",
    "obter_capa_album",
    "ofuscar_coordenadas",
    "pasta_stamps",
    "preparar_imagens_capa",
    "preparar_imagens_figurinha",
    "salvar_album",
    "selos_especiais",
]
