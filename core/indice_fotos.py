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
Banco local SQLite com o índice de fotos já processadas pelo iBirder.

Armazena os campos principais para busca/filtro rápido, o status de publicação no
iBirder Stamps e no iNaturalist, e o conjunto completo de metadados EXIF/XMP em JSON
para consulta mesmo quando a pasta original está em mídia desconectada.

Sem Qt: pode ser usado tanto pela janela principal quanto pela varredura em segundo plano.
"""

from contextlib import contextmanager
import csv
from datetime import datetime
import json
import logging
import os
from pathlib import Path
import sqlite3

from core.paths import BASE_DIR

NOME_ARQUIVO_BANCO = "indice_fotos.db"
SCHEMA_VERSAO = "1"

COLUNAS_ORDENAVEIS = {
    "nome_arquivo": "nome_arquivo",
    "nome_comum": "nome_comum",
    "nome_cientifico": "nome_cientifico",
    "local": "municipio",
    "municipio": "municipio",
    "estado": "estado",
    "bioma": "bioma",
    "data_captura": "data_captura",
    "processado_em": "processado_em",
    "publicado_stamps": "publicado_stamps",
    "publicado_inat": "publicado_inat",
    "indexado_em": "indexado_em",
}

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fotos_indexadas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    foto_uid TEXT DEFAULT '',
    hash_arquivo TEXT DEFAULT '',
    caminho TEXT UNIQUE NOT NULL,
    pasta TEXT NOT NULL,
    nome_arquivo TEXT NOT NULL,
    nome_original TEXT DEFAULT '',
    tamanho_bytes INTEGER DEFAULT 0,
    mtime_ns INTEGER DEFAULT 0,
    nome_cientifico TEXT DEFAULT '',
    nome_comum TEXT DEFAULT '',
    nome_ingles TEXT DEFAULT '',
    rank TEXT DEFAULT '',
    familia TEXT DEFAULT '',
    ordem TEXT DEFAULT '',
    genero TEXT DEFAULT '',
    pais TEXT DEFAULT '',
    estado TEXT DEFAULT '',
    municipio TEXT DEFAULT '',
    bioma TEXT DEFAULT '',
    endemismo TEXT DEFAULT '',
    iucn TEXT DEFAULT '',
    status_brasil TEXT DEFAULT '',
    cites TEXT DEFAULT '',
    latitude REAL,
    longitude REAL,
    data_captura TEXT DEFAULT '',
    processado_em TEXT DEFAULT '',
    versao_ibirder TEXT DEFAULT '',
    publicado_stamps INTEGER DEFAULT 0,
    stamps_id TEXT DEFAULT '',
    stamps_detalhe TEXT DEFAULT '',
    publicado_inat INTEGER DEFAULT 0,
    inat_id TEXT DEFAULT '',
    camera TEXT DEFAULT '',
    lente TEXT DEFAULT '',
    exif_json TEXT NOT NULL DEFAULT '{}',
    arquivo_ausente INTEGER DEFAULT 0,
    indexado_em TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fotos_pasta ON fotos_indexadas(pasta);
CREATE INDEX IF NOT EXISTS idx_fotos_especie ON fotos_indexadas(nome_cientifico);
CREATE INDEX IF NOT EXISTS idx_fotos_stamps ON fotos_indexadas(publicado_stamps);
CREATE INDEX IF NOT EXISTS idx_fotos_processado ON fotos_indexadas(processado_em);
CREATE INDEX IF NOT EXISTS idx_fotos_uid ON fotos_indexadas(foto_uid);
CREATE INDEX IF NOT EXISTS idx_fotos_hash ON fotos_indexadas(hash_arquivo);

CREATE TABLE IF NOT EXISTS pastas_varredura (
    caminho TEXT PRIMARY KEY,
    incluir_subpastas INTEGER DEFAULT 1,
    ultima_varredura TEXT DEFAULT '',
    ultimo_total_processadas INTEGER DEFAULT 0
);
"""

_COLUNAS_RESUMO = (
    "id, foto_uid, hash_arquivo, caminho, pasta, nome_arquivo, nome_original, tamanho_bytes, mtime_ns, "
    "nome_cientifico, nome_comum, nome_ingles, rank, familia, ordem, genero, "
    "pais, estado, municipio, bioma, endemismo, iucn, status_brasil, cites, "
    "latitude, longitude, data_captura, processado_em, versao_ibirder, "
    "publicado_stamps, stamps_id, stamps_detalhe, publicado_inat, inat_id, "
    "camera, lente, arquivo_ausente, indexado_em"
)


def normalizar_caminho(caminho):
    """Normaliza um caminho de arquivo ou pasta para armazenamento consistente."""
    p = Path(caminho)
    try:
        return str(p.resolve())
    except OSError:
        return str(p.absolute())


def _agora_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class IndiceFotos:
    """Repositório SQLite para o índice de fotos processadas pelo iBirder."""

    def __init__(self, caminho_db=None):
        self.caminho_db = Path(caminho_db) if caminho_db else (BASE_DIR / NOME_ARQUIVO_BANCO)
        self._inicializado = False

    def _guardar_banco_corrompido(self, erro):
        destino = self.caminho_db.with_name(self.caminho_db.name + ".corrompido")
        n = 1
        while destino.exists():
            n += 1
            destino = self.caminho_db.with_name(f"{self.caminho_db.name}.corrompido-{n}")
        try:
            if self.caminho_db.exists():
                os.replace(self.caminho_db, destino)
            for sufixo in ("-wal", "-shm"):
                aux = Path(str(self.caminho_db) + sufixo)
                if aux.exists():
                    aux.unlink(missing_ok=True)
            logging.error(f"Índice de fotos ilegível ({erro}). Cópia guardada em {destino}; recriando banco.")
        except OSError as e:
            logging.error(f"Índice de fotos ilegível ({erro}) e falha ao mover cópia: {e}")

    @contextmanager
    def _conexao(self):
        self.caminho_db.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.caminho_db), timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _garantir_colunas(self, conn):
        colunas = {r["name"] for r in conn.execute("PRAGMA table_info(fotos_indexadas)").fetchall()}
        if "foto_uid" not in colunas:
            conn.execute("ALTER TABLE fotos_indexadas ADD COLUMN foto_uid TEXT DEFAULT ''")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_fotos_uid ON fotos_indexadas(foto_uid)")
        if "hash_arquivo" not in colunas:
            conn.execute("ALTER TABLE fotos_indexadas ADD COLUMN hash_arquivo TEXT DEFAULT ''")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_fotos_hash ON fotos_indexadas(hash_arquivo)")

    def inicializar(self):
        if self._inicializado and self.caminho_db.exists():
            return
        try:
            with self._conexao() as conn:
                conn.executescript(_SCHEMA_SQL)
                self._garantir_colunas(conn)
                conn.execute(
                    "INSERT OR REPLACE INTO meta (chave, valor) VALUES ('schema_version', ?)",
                    (SCHEMA_VERSAO,),
                )
            self._inicializado = True
        except sqlite3.DatabaseError as e:
            self._guardar_banco_corrompido(e)
            with self._conexao() as conn:
                conn.executescript(_SCHEMA_SQL)
                self._garantir_colunas(conn)
                conn.execute(
                    "INSERT OR REPLACE INTO meta (chave, valor) VALUES ('schema_version', ?)",
                    (SCHEMA_VERSAO,),
                )
            self._inicializado = True

    def _tupla_valores(self, meta):
        caminho = normalizar_caminho(meta["caminho"])
        pasta = str(Path(caminho).parent)
        exif_json = meta.get("exif_json")
        if exif_json is None:
            exif_json = json.dumps(meta.get("exif_grupos") or {}, ensure_ascii=False)
        return (
            meta.get("foto_uid") or "",
            meta.get("hash_arquivo") or "",
            caminho,
            pasta,
            meta.get("nome_arquivo") or Path(caminho).name,
            meta.get("nome_original") or "",
            int(meta.get("tamanho_bytes") or 0),
            int(meta.get("mtime_ns") or 0),
            meta.get("nome_cientifico") or "",
            meta.get("nome_comum") or "",
            meta.get("nome_ingles") or "",
            meta.get("rank") or "",
            meta.get("familia") or "",
            meta.get("ordem") or "",
            meta.get("genero") or "",
            meta.get("pais") or "",
            meta.get("estado") or "",
            meta.get("municipio") or "",
            meta.get("bioma") or "",
            meta.get("endemismo") or "",
            meta.get("iucn") or "",
            meta.get("status_brasil") or "",
            meta.get("cites") or "",
            meta.get("latitude"),
            meta.get("longitude"),
            meta.get("data_captura") or "",
            meta.get("processado_em") or "",
            meta.get("versao_ibirder") or "",
            1 if meta.get("publicado_stamps") else 0,
            meta.get("stamps_id") or "",
            meta.get("stamps_detalhe") or "",
            1 if meta.get("publicado_inat") else 0,
            meta.get("inat_id") or "",
            meta.get("camera") or "",
            meta.get("lente") or "",
            exif_json,
            1 if meta.get("arquivo_ausente") else 0,
            meta.get("indexado_em") or _agora_iso(),
        )

    _SQL_INSERT = """
        INSERT INTO fotos_indexadas (
            foto_uid, hash_arquivo, caminho, pasta, nome_arquivo, nome_original, tamanho_bytes, mtime_ns,
            nome_cientifico, nome_comum, nome_ingles, rank, familia, ordem, genero,
            pais, estado, municipio, bioma, endemismo, iucn, status_brasil, cites,
            latitude, longitude, data_captura, processado_em, versao_ibirder,
            publicado_stamps, stamps_id, stamps_detalhe, publicado_inat, inat_id,
            camera, lente, exif_json, arquivo_ausente, indexado_em
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?
        )
    """

    _SQL_UPDATE_POR_ID = """
        UPDATE fotos_indexadas SET
            foto_uid=?, hash_arquivo=?, caminho=?, pasta=?, nome_arquivo=?, nome_original=?,
            tamanho_bytes=?, mtime_ns=?, nome_cientifico=?, nome_comum=?, nome_ingles=?,
            rank=?, familia=?, ordem=?, genero=?, pais=?, estado=?, municipio=?, bioma=?,
            endemismo=?, iucn=?, status_brasil=?, cites=?, latitude=?, longitude=?,
            data_captura=?, processado_em=?, versao_ibirder=?, publicado_stamps=?,
            stamps_id=?, stamps_detalhe=?, publicado_inat=?, inat_id=?, camera=?, lente=?,
            exif_json=?, arquivo_ausente=?, indexado_em=?
        WHERE id=?
    """

    def _localizar_registro_movido(self, conn, foto_uid, hash_arquivo, caminho_novo):
        """
        Procura um registro existente que corresponda à mesma imagem (por foto_uid ou
        hash_arquivo) cujo caminho antigo não existe mais no disco.

        Se o caminho antigo ainda existe no disco, trata-se de uma cópia — não sobrescreve.
        """
        consultas = []
        if foto_uid:
            consultas.append(("SELECT id, caminho, arquivo_ausente FROM fotos_indexadas WHERE foto_uid = ? ORDER BY arquivo_ausente DESC, id ASC", (foto_uid,)))
        if hash_arquivo:
            consultas.append(("SELECT id, caminho, arquivo_ausente FROM fotos_indexadas WHERE hash_arquivo = ? ORDER BY arquivo_ausente DESC, id ASC", (hash_arquivo,)))

        vistos = set()
        for sql, params in consultas:
            for row in conn.execute(sql, params).fetchall():
                rid = row["id"]
                if rid in vistos or row["caminho"] == caminho_novo:
                    continue
                vistos.add(rid)
                # Só relocaliza se o arquivo antigo realmente saiu do lugar original
                if row["arquivo_ausente"] or not Path(row["caminho"]).is_file():
                    return rid
        return None

    def _upsert_na_conexao(self, conn, meta):
        tupla = self._tupla_valores(meta)
        foto_uid, hash_arquivo, caminho = tupla[0], tupla[1], tupla[2]

        existente = conn.execute("SELECT id FROM fotos_indexadas WHERE caminho = ?", (caminho,)).fetchone()
        if existente:
            conn.execute(self._SQL_UPDATE_POR_ID, (*tupla, existente["id"]))
            return "atualizada"

        id_movido = self._localizar_registro_movido(conn, foto_uid, hash_arquivo, caminho)
        if id_movido is not None:
            conn.execute(self._SQL_UPDATE_POR_ID, (*tupla, id_movido))
            return "movida"

        conn.execute(self._SQL_INSERT, tupla)
        return "nova"

    def upsert_foto(self, meta):
        """Insere, atualiza ou relocaliza (se movida) a foto no índice. Retorna 'nova'|'atualizada'|'movida'."""
        self.inicializar()
        with self._conexao() as conn:
            return self._upsert_na_conexao(conn, meta)

    def upsert_lote(self, lista_metas):
        """Processa um lote de fotos retornando {'novas': int, 'atualizadas': int, 'movidas': int}."""
        resumo = {"novas": 0, "atualizadas": 0, "movidas": 0}
        if not lista_metas:
            return resumo
        self.inicializar()
        mapa = {"nova": "novas", "atualizada": "atualizadas", "movida": "movidas"}
        with self._conexao() as conn:
            for m in lista_metas:
                acao = self._upsert_na_conexao(conn, m)
                resumo[mapa[acao]] += 1
        return resumo

    def verificar_arquivos_existentes(self):
        """
        Verifica no disco se os arquivos indexados ainda existem nos caminhos registrados.
        Marca arquivos deletados/movidos como arquivo_ausente=1 e reativa os que voltaram.
        """
        self.inicializar()
        marcar_ausentes = []
        marcar_presentes = []
        total_ausentes = 0
        with self._conexao() as conn:
            rows = conn.execute("SELECT id, caminho, arquivo_ausente FROM fotos_indexadas").fetchall()
            for r in rows:
                existe = Path(r["caminho"]).is_file()
                if not existe:
                    total_ausentes += 1
                    if not r["arquivo_ausente"]:
                        marcar_ausentes.append((r["id"],))
                elif r["arquivo_ausente"]:
                    marcar_presentes.append((r["id"],))
            if marcar_ausentes:
                conn.executemany("UPDATE fotos_indexadas SET arquivo_ausente = 1 WHERE id = ?", marcar_ausentes)
            if marcar_presentes:
                conn.executemany("UPDATE fotos_indexadas SET arquivo_ausente = 0 WHERE id = ?", marcar_presentes)
        return {
            "ausentes_novos": len(marcar_ausentes),
            "reativados": len(marcar_presentes),
            "total_ausentes": total_ausentes,
        }

    def registrar_renomeacao(self, caminho_antigo, caminho_novo):
        """Atualiza o caminho de uma foto já indexada após renomeação ou desfazimento."""
        self.inicializar()
        antigo = normalizar_caminho(caminho_antigo)
        novo = normalizar_caminho(caminho_novo)
        if antigo == novo:
            return False
        nova_pasta = str(Path(novo).parent)
        novo_nome = Path(novo).name
        with self._conexao() as conn:
            # Se o destino já existia no índice, remove o antigo para não violar UNIQUE
            existe_destino = conn.execute(
                "SELECT 1 FROM fotos_indexadas WHERE caminho = ?", (novo,)
            ).fetchone()
            if existe_destino:
                cur = conn.execute("DELETE FROM fotos_indexadas WHERE caminho = ?", (antigo,))
                return cur.rowcount > 0
            cur = conn.execute(
                "UPDATE fotos_indexadas SET caminho = ?, pasta = ?, nome_arquivo = ?, "
                "arquivo_ausente = 0, indexado_em = ? WHERE caminho = ?",
                (novo, nova_pasta, novo_nome, _agora_iso(), antigo),
            )
            return cur.rowcount > 0

    def _filtro_pasta_sql(self, pasta, incluir_subpastas):
        pasta_norm = normalizar_caminho(pasta)
        if not incluir_subpastas:
            return "pasta = ?", [pasta_norm]
        sep = os.sep
        prefixo = pasta_norm.rstrip("/\\") + sep
        # Cobre também separador '/' caso tenha sido gravado em outro formato
        if sep == "\\":
            return "(pasta = ? OR pasta LIKE ? OR pasta LIKE ?)", [
                pasta_norm,
                prefixo + "%",
                pasta_norm.rstrip("/\\") + "/%",
            ]
        return "(pasta = ? OR pasta LIKE ?)", [pasta_norm, prefixo + "%"]

    def obter_assinaturas_pasta(self, pasta, incluir_subpastas=True):
        """Retorna {caminho: (tamanho_bytes, mtime_ns, arquivo_ausente)} das fotos indexadas na pasta."""
        self.inicializar()
        cond, params = self._filtro_pasta_sql(pasta, incluir_subpastas)
        with self._conexao() as conn:
            rows = conn.execute(
                f"SELECT caminho, tamanho_bytes, mtime_ns, arquivo_ausente FROM fotos_indexadas WHERE {cond}",
                params,
            ).fetchall()
        return {r["caminho"]: (r["tamanho_bytes"], r["mtime_ns"], bool(r["arquivo_ausente"])) for r in rows}

    def marcar_presentes(self, caminhos):
        if not caminhos:
            return 0
        self.inicializar()
        norm = [(normalizar_caminho(c),) for c in caminhos]
        with self._conexao() as conn:
            cur = conn.executemany(
                "UPDATE fotos_indexadas SET arquivo_ausente = 0 WHERE caminho = ? AND arquivo_ausente = 1",
                norm,
            )
            return cur.rowcount

    def marcar_ausentes_na_pasta(self, pasta, caminhos_presentes, incluir_subpastas=True):
        """Marca como arquivo_ausente=1 registros da pasta que não foram encontrados na varredura."""
        self.inicializar()
        presentes = {normalizar_caminho(c) for c in caminhos_presentes}
        cond, params = self._filtro_pasta_sql(pasta, incluir_subpastas)
        with self._conexao() as conn:
            rows = conn.execute(
                f"SELECT id, caminho, arquivo_ausente FROM fotos_indexadas WHERE {cond}",
                params,
            ).fetchall()
            ausentes_ids = [(r["id"],) for r in rows if r["caminho"] not in presentes and not r["arquivo_ausente"]]
            if ausentes_ids:
                conn.executemany("UPDATE fotos_indexadas SET arquivo_ausente = 1 WHERE id = ?", ausentes_ids)
        return len(ausentes_ids)

    def obter_por_id(self, foto_id):
        self.inicializar()
        with self._conexao() as conn:
            row = conn.execute("SELECT * FROM fotos_indexadas WHERE id = ?", (int(foto_id),)).fetchone()
        return self._linha_completa(row)

    def obter_por_caminho(self, caminho):
        self.inicializar()
        norm = normalizar_caminho(caminho)
        with self._conexao() as conn:
            row = conn.execute("SELECT * FROM fotos_indexadas WHERE caminho = ?", (norm,)).fetchone()
        return self._linha_completa(row)

    def _linha_completa(self, row):
        if not row:
            return None
        d = dict(row)
        d["publicado_stamps"] = bool(d.get("publicado_stamps"))
        d["publicado_inat"] = bool(d.get("publicado_inat"))
        d["arquivo_ausente"] = bool(d.get("arquivo_ausente"))
        try:
            d["exif_grupos"] = json.loads(d.get("exif_json") or "{}")
        except ValueError:
            d["exif_grupos"] = {}
        return d

    def buscar(
        self,
        texto="",
        filtro_stamps="todos",
        filtro_arquivo="todos",
        pasta="",
        ordem="processado_em",
        desc=True,
    ):
        """Busca fotos indexadas com filtros de texto (incluindo EXIF JSON), Stamps e disponibilidade."""
        self.inicializar()
        condicoes = []
        params = []

        termo = (texto or "").strip()
        if termo:
            like = f"%{termo}%"
            condicoes.append(
                "(nome_arquivo LIKE ? OR nome_original LIKE ? OR nome_comum LIKE ? OR "
                "nome_cientifico LIKE ? OR nome_ingles LIKE ? OR familia LIKE ? OR "
                "municipio LIKE ? OR estado LIKE ? OR bioma LIKE ? OR camera LIKE ? OR "
                "stamps_id LIKE ? OR inat_id LIKE ? OR exif_json LIKE ?)"
            )
            params.extend([like] * 13)

        if filtro_stamps == "publicadas":
            condicoes.append("publicado_stamps = 1")
        elif filtro_stamps == "pendentes":
            condicoes.append("publicado_stamps = 0")

        if filtro_arquivo == "acessiveis":
            condicoes.append("arquivo_ausente = 0")
        elif filtro_arquivo == "ausentes":
            condicoes.append("arquivo_ausente = 1")

        if pasta:
            c_pasta, p_pasta = self._filtro_pasta_sql(pasta, True)
            condicoes.append(c_pasta)
            params.extend(p_pasta)

        where = (" WHERE " + " AND ".join(condicoes)) if condicoes else ""
        col_ordem = COLUNAS_ORDENAVEIS.get(ordem, "processado_em")
        direcao = "DESC" if desc else "ASC"
        sql = (
            f"SELECT {_COLUNAS_RESUMO} FROM fotos_indexadas{where} "
            f"ORDER BY {col_ordem} {direcao}, id DESC"
        )
        with self._conexao() as conn:
            rows = conn.execute(sql, params).fetchall()
        resultado = []
        for r in rows:
            d = dict(r)
            d["publicado_stamps"] = bool(d["publicado_stamps"])
            d["publicado_inat"] = bool(d["publicado_inat"])
            d["arquivo_ausente"] = bool(d["arquivo_ausente"])
            resultado.append(d)
        return resultado

    def estatisticas(self):
        self.inicializar()
        with self._conexao() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    COUNT(DISTINCT CASE WHEN nome_cientifico <> '' THEN nome_cientifico END) AS especies,
                    SUM(CASE WHEN publicado_stamps = 1 THEN 1 ELSE 0 END) AS stamps_publicadas,
                    SUM(CASE WHEN publicado_stamps = 0 THEN 1 ELSE 0 END) AS stamps_pendentes,
                    SUM(CASE WHEN publicado_inat = 1 THEN 1 ELSE 0 END) AS inat_publicadas,
                    SUM(CASE WHEN arquivo_ausente = 1 THEN 1 ELSE 0 END) AS ausentes
                FROM fotos_indexadas
                """
            ).fetchone()
        return {
            "total": int(row["total"] or 0),
            "especies": int(row["especies"] or 0),
            "stamps_publicadas": int(row["stamps_publicadas"] or 0),
            "stamps_pendentes": int(row["stamps_pendentes"] or 0),
            "inat_publicadas": int(row["inat_publicadas"] or 0),
            "ausentes": int(row["ausentes"] or 0),
        }

    def remover_por_ids(self, ids):
        if not ids:
            return 0
        self.inicializar()
        with self._conexao() as conn:
            cur = conn.executemany("DELETE FROM fotos_indexadas WHERE id = ?", [(int(i),) for i in ids])
            return cur.rowcount

    def remover_por_caminho(self, caminho):
        self.inicializar()
        with self._conexao() as conn:
            cur = conn.execute("DELETE FROM fotos_indexadas WHERE caminho = ?", (normalizar_caminho(caminho),))
            return cur.rowcount

    def limpar_ausentes(self):
        self.inicializar()
        with self._conexao() as conn:
            cur = conn.execute("DELETE FROM fotos_indexadas WHERE arquivo_ausente = 1")
            return cur.rowcount

    # --- Pastas salvas para varredura ------------------------------------

    def listar_pastas(self):
        self.inicializar()
        with self._conexao() as conn:
            rows = conn.execute(
                "SELECT caminho, incluir_subpastas, ultima_varredura, ultimo_total_processadas "
                "FROM pastas_varredura ORDER BY caminho COLLATE NOCASE"
            ).fetchall()
        return [
            {
                "caminho": r["caminho"],
                "incluir_subpastas": bool(r["incluir_subpastas"]),
                "ultima_varredura": r["ultima_varredura"] or "",
                "ultimo_total_processadas": int(r["ultimo_total_processadas"] or 0),
            }
            for r in rows
        ]

    def adicionar_pasta(self, caminho, incluir_subpastas=True):
        self.inicializar()
        norm = normalizar_caminho(caminho)
        with self._conexao() as conn:
            conn.execute(
                """
                INSERT INTO pastas_varredura (caminho, incluir_subpastas)
                VALUES (?, ?)
                ON CONFLICT(caminho) DO UPDATE SET incluir_subpastas = excluded.incluir_subpastas
                """,
                (norm, 1 if incluir_subpastas else 0),
            )
        return norm

    def atualizar_pasta_varredura(self, caminho, total_processadas):
        self.inicializar()
        norm = normalizar_caminho(caminho)
        with self._conexao() as conn:
            conn.execute(
                """
                UPDATE pastas_varredura
                SET ultima_varredura = ?, ultimo_total_processadas = ?
                WHERE caminho = ?
                """,
                (_agora_iso(), int(total_processadas), norm),
            )

    def remover_pasta(self, caminho):
        self.inicializar()
        norm = normalizar_caminho(caminho)
        with self._conexao() as conn:
            cur = conn.execute("DELETE FROM pastas_varredura WHERE caminho = ?", (norm,))
            return cur.rowcount > 0

    def exportar_csv(self, caminho_destino, registros=None):
        """Exporta registros do índice para CSV UTF-8 com BOM (abre direito no Excel)."""
        if registros is None:
            registros = self.buscar()
        campos = [
            ("nome_arquivo", "Arquivo"),
            ("nome_original", "Nome original"),
            ("nome_comum", "Nome comum"),
            ("nome_cientifico", "Nome científico"),
            ("familia", "Família"),
            ("ordem", "Ordem"),
            ("municipio", "Município"),
            ("estado", "Estado"),
            ("bioma", "Bioma"),
            ("iucn", "IUCN"),
            ("status_brasil", "Lista nacional (MMA)"),
            ("data_captura", "Data da captura"),
            ("processado_em", "Processado em"),
            ("versao_ibirder", "Versão iBirder"),
            ("publicado_stamps", "Publicado no iBirder Stamps"),
            ("stamps_id", "ID iBirder Stamps"),
            ("publicado_inat", "Publicado no iNaturalist"),
            ("inat_id", "ID iNaturalist"),
            ("camera", "Câmera"),
            ("lente", "Lente"),
            ("latitude", "Latitude"),
            ("longitude", "Longitude"),
            ("arquivo_ausente", "Arquivo ausente"),
            ("caminho", "Caminho completo"),
        ]
        destino = Path(caminho_destino)
        with open(destino, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow([rotulo for _, rotulo in campos])
            for r in registros:
                linha = []
                for chave, _ in campos:
                    val = r.get(chave, "")
                    if isinstance(val, bool):
                        val = "Sim" if val else "Não"
                    elif val is None:
                        val = ""
                    linha.append(val)
                writer.writerow(linha)
        return len(registros)


# Instância padrão do aplicativo (trocada por um banco temporário em tests/conftest.py)
_indice = None


def obter_indice():
    """Retorna a instância padrão do índice de fotos (criada sob demanda)."""
    global _indice
    if _indice is None:
        _indice = IndiceFotos()
    return _indice


def registrar_foto_no_indice(caminho, caminho_anterior=None):
    """
    Lê os metadados completos de `caminho` e atualiza o índice padrão.
    Usado após gravar EXIF, renomear foto ou publicar no iNaturalist.
    Retorna True se atualizou o índice, False se não foi possível ler a imagem.
    """
    from core.leitor_exif import ler_metadados_completos

    indice = obter_indice()
    if caminho_anterior and normalizar_caminho(caminho_anterior) != normalizar_caminho(caminho):
        indice.registrar_renomeacao(caminho_anterior, caminho)

    meta = ler_metadados_completos(caminho, apenas_processadas=False)
    if meta is None:
        return False
    indice.upsert_foto(meta)
    return True
