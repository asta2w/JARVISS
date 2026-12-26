from datetime import datetime, timezone
import sqlite3
import re
import unicodedata


def terms(text):
    normalized=unicodedata.normalize("NFKD",text.casefold())
    folded="".join(char for char in normalized if not unicodedata.combining(char))
    return set(re.findall(r"\w+",folded))

STYLE={
    "tom":("casual","formal","neutro","acolhedor","direto"),
    "detalhe":("breve","equilibrado","detalhado"),
    "formato":("lista","parágrafos","passo a passo")
}


def style_pair(text):
    axis,_,value=text.partition(" = ")
    if value not in STYLE.get(axis,()):
        raise ValueError("Preferência de estilo inválida")
    return axis,value


class Memory:
    """Owner-confirmed records; no automatic promotion of model-generated claims."""
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL,
            source TEXT NOT NULL, created TEXT NOT NULL, supersedes INTEGER,
            active INTEGER NOT NULL DEFAULT 1)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY, status TEXT NOT NULL, updated TEXT NOT NULL)""")
        self.db.commit()

    def task(self, ident, status):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO tasks VALUES (?,?,?)",
                            (ident,status,datetime.now(timezone.utc).isoformat()))
            self.db.execute("DELETE FROM tasks WHERE rowid NOT IN (SELECT rowid FROM tasks ORDER BY rowid DESC LIMIT 100)")

    def recover(self):
        with self.db:
            return self.db.execute("UPDATE tasks SET status='interrupted' WHERE status IN ('running','executing')").rowcount

    def remember(self, kind, text, supersedes=None):
        if kind=="style":
            style_pair(text)
        if kind not in ("style","personal","semantic","episodic","procedural","reflective"):
            raise ValueError("Tipo inválido")
        if not 0 < len(text.strip()) <= 2000:
            raise ValueError("Memória vazia ou longa")
        with self.db:
            if supersedes is not None:
                n = self.db.execute("UPDATE memories SET active=0 WHERE id=? AND active=1", (supersedes,)).rowcount
                if n != 1:
                    raise ValueError("Memória anterior inexistente")
            c = self.db.execute("INSERT INTO memories(kind,text,source,created,supersedes) VALUES(?,?,?,?,?)",
                (kind,text,"owner",datetime.now(timezone.utc).isoformat(),supersedes))
            return c.lastrowid

    def styles(self):
        result={}
        for ident,text in self.db.execute("SELECT id,text FROM memories WHERE active=1 AND kind='style' ORDER BY id"):
            try:
                axis,value=style_pair(text)
            except ValueError:
                continue
            result[axis]=(ident,value)
        return result

    def save_style(self,axis,value):
        text=f"{axis} = {value}"
        style_pair(text)
        previous=self.styles().get(axis)
        if previous and previous[1]==value:
            return previous[0]
        return self.remember("style",text,previous[0] if previous else None)

    def search(self, query):
        words = terms(query)
        rows = self.db.execute("SELECT id,kind,text,source,created FROM memories WHERE active=1").fetchall()
        ranked = [(len(words & terms(r[2])),r) for r in rows]
        ranked.sort(key=lambda item:(item[0],item[1][0]),reverse=True)
        return [dict(zip(("id","kind","text","source","created"),r)) for score,r in ranked[:5] if score]

    def forget(self, ident):
        with self.db:
            return self.db.execute("DELETE FROM memories WHERE id=?",(ident,)).rowcount

    def export(self):
        return [dict(zip(("id","kind","text","source","created","active","supersedes"),r))
                for r in self.db.execute("SELECT id,kind,text,source,created,active,supersedes FROM memories ORDER BY id")]
    def close(self): self.db.close()
