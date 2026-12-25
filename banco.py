"""Tudo que o Vulto for Editors lembra fica num arquivo só: editors.db, na pasta de dados."""
import sqlite3
import time
from contextlib import contextmanager

ESQUEMA = """
CREATE TABLE IF NOT EXISTS clientes(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, arroba TEXT, fuso TEXT, idioma TEXT DEFAULT 'en', obs TEXT, pasta TEXT, drive_pasta TEXT, criado_em REAL);
CREATE TABLE IF NOT EXISTS moldes(id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL, nome TEXT NOT NULL, arquivo TEXT, notas TEXT, regras TEXT DEFAULT '', duracao REAL, pronto INTEGER DEFAULT 0, erro TEXT, criado_em REAL);
CREATE TABLE IF NOT EXISTS trabalhos(id INTEGER PRIMARY KEY, cliente_id INTEGER, molde_id INTEGER, origem TEXT, nome TEXT, status TEXT NOT NULL DEFAULT 'na_fila', ordem REAL, etapa TEXT, detalhe TEXT, erro TEXT, obs TEXT,
  antes INTEGER DEFAULT 0, ajuste TEXT, sessao TEXT, versao INTEGER DEFAULT 1, saida TEXT, saida_antes TEXT, resumo TEXT, duracao REAL, drive TEXT, drive_id TEXT, drive_link TEXT, drive_erro TEXT, drive_pct INTEGER,
  publico INTEGER DEFAULT 0, criado_em REAL, iniciado_em REAL, pronto_em REAL);
CREATE TABLE IF NOT EXISTS rodadas(id INTEGER PRIMARY KEY, pedido TEXT, status TEXT, fase TEXT, detalhe TEXT, abertos INTEGER DEFAULT 0, aprovados INTEGER DEFAULT 0, reservas INTEGER DEFAULT 0, descartes TEXT DEFAULT '{}', termos TEXT DEFAULT '[]', em REAL, fim REAL, planilha TEXT);
CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, perfil TEXT UNIQUE, nome TEXT, nicho TEXT, pais TEXT, sinal TEXT, seguidores INTEGER, ultimo_reel TEXT, reels30 TEXT, nota INTEGER, motivo TEXT, dm TEXT, video TEXT, status TEXT DEFAULT 'novo', rodada_id INTEGER, cliente_id INTEGER, em REAL);
CREATE TABLE IF NOT EXISTS lembretes(id INTEGER PRIMARY KEY, dia TEXT NOT NULL, texto TEXT NOT NULL, feito INTEGER DEFAULT 0, criado_em REAL, avisado INTEGER DEFAULT 0, chave TEXT);
CREATE TABLE IF NOT EXISTS aparelhos(id INTEGER PRIMARY KEY, nome TEXT, chave TEXT UNIQUE NOT NULL, criado_em REAL, visto_em REAL);
CREATE TABLE IF NOT EXISTS vistos(perfil TEXT PRIMARY KEY, motivo TEXT, em REAL);
CREATE TABLE IF NOT EXISTS termos(termo TEXT PRIMARY KEY, em REAL);
CREATE TABLE IF NOT EXISTS config(nome TEXT PRIMARY KEY, valor TEXT);
"""


class Banco:
    def __init__(self, pasta):
        pasta.mkdir(parents=True, exist_ok=True)
        self.arq = pasta / "editors.db"
        with self.con() as c:
            c.executescript(ESQUEMA)
            tem = [x["name"] for x in c.execute("PRAGMA table_info(lembretes)")]
            for nome, tipo in (("avisado", "INTEGER DEFAULT 0"), ("chave", "TEXT")):  # calendário das versões 1.1 e 1.2
                if nome not in tem:
                    c.execute(f"ALTER TABLE lembretes ADD COLUMN {nome} {tipo}")

    @contextmanager
    def con(self):
        c = sqlite3.connect(self.arq, timeout=15)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def linhas(self, sql, *a):
        with self.con() as c:
            return [dict(x) for x in c.execute(sql, a)]

    def uma(self, sql, *a):
        r = self.linhas(sql, *a)
        return r[0] if r else None

    def rodar(self, sql, *a):
        with self.con() as c:
            return c.execute(sql, a).rowcount

    def inserir(self, tabela, **v):
        with self.con() as c:
            return c.execute(f"INSERT INTO {tabela}({','.join(v)}) VALUES({','.join('?' * len(v))})", tuple(v.values())).lastrowid

    def mudar(self, tabela, i, **v):
        with self.con() as c:
            return c.execute(f"UPDATE {tabela} SET {','.join(k + '=?' for k in v)} WHERE id=?", (*v.values(), i)).rowcount

    def config(self, nome, padrao=None):
        r = self.uma("SELECT valor FROM config WHERE nome=?", nome)
        return r["valor"] if r else padrao

    def guardar(self, nome, valor):
        self.rodar("INSERT INTO config VALUES(?,?) ON CONFLICT(nome) DO UPDATE SET valor=excluded.valor", nome, str(valor))

    def copiar(self):
        """Uma cópia de segurança por dia, guardando as 5 últimas."""
        p = self.arq.parent / "copias"
        p.mkdir(exist_ok=True)
        a = p / f"editors-{time.strftime('%Y-%m-%d')}.db"
        if not a.exists():
            de, para = sqlite3.connect(self.arq, timeout=15), sqlite3.connect(a)
            try:
                de.backup(para)
            finally:
                de.close()
                para.close()
        for x in sorted(p.glob("editors-*.db"))[:-5]:
            x.unlink(missing_ok=True)
