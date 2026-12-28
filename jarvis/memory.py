from datetime import datetime, timezone
import math
import sqlite3
import re
import unicodedata


def terms(text):
    normalized=unicodedata.normalize("NFKD",text.casefold())
    folded="".join(char for char in normalized if not unicodedata.combining(char))
    return set(re.findall(r"\w+",folded))


def _tokens(text):
    normalized=unicodedata.normalize("NFKD",text.casefold())
    folded="".join(char for char in normalized if not unicodedata.combining(char))
    return re.findall(r"\w+",folded)


_STOPWORDS={
    "a","ao","aos","as","com","da","das","de","do","dos","e","ela","ele","em",
    "eu","foi","isso","isto","me","meu","minha","na","nas","no","nos","o","os",
    "ou","para","pela","pelas","pelo","pelos","por","qual","que","se","sua",
    "suas","seu","seus","um","uma","umas","uns","voce","voces","the","an",
    "and","are","for","from","in","is","it","of","on","or","that","to","was",
    "what","which","with","you","your"
}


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


def plan_step(item):
    links={}
    if isinstance(item,dict):
        item=dict(item)
        for key in ("sources","depends_on"):
            if key in item:
                values=item.pop(key)
                if (not isinstance(values,list) or len(values)>12
                        or any(type(i) is not int or i<0 for i in values)):
                    raise ValueError("Dependências inválidas")
                links[key]=sorted(set(values))
    return {**_step(item),**links}


def _step(item):
    step={"status":"pending","note":""}
    if isinstance(item,dict) and "criterion" in item:
        from .completion import Contract
        return Contract.parse(item).step()
    if isinstance(item,dict):
        if set(item)!={"title","tool"} or not isinstance(item["tool"],str) or not item["tool"].isidentifier():
            raise ValueError("Contrato inválido")
        step["tool"]=item["tool"]
        item=item["title"]
    if not isinstance(item,str) or not 1<=len(item.strip())<=240:
        raise ValueError("Etapa inválida")
    step["title"]=item.strip()
    return step


class Memory:
    """Owner-confirmed records; no automatic promotion of model-generated claims."""
    def __init__(self, path, *, embedder=None):
        from .retrieval import HybridIndex
        self.index = HybridIndex(embedder) if embedder is not None else None
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL,
            source TEXT NOT NULL, created TEXT NOT NULL, supersedes INTEGER,
            active INTEGER NOT NULL DEFAULT 1)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY, status TEXT NOT NULL, updated TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS task_plans (
            id TEXT PRIMARY KEY, goal TEXT NOT NULL, status TEXT NOT NULL,
            steps TEXT NOT NULL, current_step INTEGER NOT NULL DEFAULT 0,
            created TEXT NOT NULL, updated TEXT NOT NULL)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS plan_revisions(
            plan_id TEXT NOT NULL, revision INTEGER NOT NULL, first_step INTEGER NOT NULL,
            previous TEXT NOT NULL, replacement TEXT NOT NULL, reason TEXT NOT NULL,
            created TEXT NOT NULL, PRIMARY KEY(plan_id,revision))""")
        # Metadados sem o conteúdo esquecido. A criação do registro desambigua
        # IDs que o SQLite pode voltar a atribuir depois de uma exclusão.
        self.db.execute("CREATE TABLE IF NOT EXISTS context_revision (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
        self.db.execute("INSERT OR IGNORE INTO context_revision VALUES(1,0)")
        self.db.execute("""CREATE TABLE IF NOT EXISTS plan_sources(
            plan TEXT, source INTEGER, created TEXT, PRIMARY KEY(plan,source,created))""")
        self.db.execute("CREATE TABLE IF NOT EXISTS consumed_receipts(uid TEXT PRIMARY KEY)")
        self.db.execute("""CREATE TABLE IF NOT EXISTS step_sources(
            plan TEXT, step INTEGER, source INTEGER, created TEXT,
            PRIMARY KEY(plan,step,source,created))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS plan_notes(
            plan TEXT, revision INTEGER, step INTEGER, filename TEXT,
            PRIMARY KEY(plan,revision,step))""")
        self.lookup={}
        self.index_revision=None
        from .consolidation import setup
        setup(self.db)
        from .procedures import setup as setup_routines
        setup_routines(self.db)
        self.db.commit()

    def revision(self):
        return self.db.execute("SELECT value FROM context_revision WHERE id=1").fetchone()[0]

    def invalidate(self):
        self.db.execute("UPDATE context_revision SET value=value+1 WHERE id=1")
        self.lookup.clear()
        if self.index is not None: self.index.clear()

    def bind_steps(self,ident,steps,start=0):
        # Só os IDs declarados da última busca podem gerar novas dependências.
        # O prefixo e suas referências sobrevivem a revisões do restante.
        self.db.execute("DELETE FROM step_sources WHERE plan=? AND step>=?",(ident,start))
        for index,step in enumerate(steps,start):
            for source in step.get("sources",[]):
                stamp=self.lookup.get(source)
                if not stamp or not self.db.execute(
                        "SELECT 1 FROM memories WHERE id=? AND created=? AND active=1",
                        (source,stamp)).fetchone():
                    raise ValueError("Recupere a fonte ativa antes de usá-la")
                self.db.execute("INSERT INTO step_sources VALUES(?,?,?,?)",(ident,index,source,stamp))
            for parent in step.get("depends_on",[]):
                if parent>=index: raise ValueError("Origem deve ser uma etapa anterior")
                self.db.execute("""INSERT OR IGNORE INTO step_sources
                    SELECT plan,?,source,created FROM step_sources WHERE plan=? AND step=?""",
                    (index,ident,parent))
        self.lookup.clear()

    def revoked_steps(self,ident):
        return {row[0] for row in self.db.execute("""SELECT step FROM step_sources s
            WHERE plan=? AND NOT EXISTS (SELECT 1 FROM memories m WHERE m.id=s.source
            AND m.created=s.created AND m.active=1)""",(ident,))}

    def plan_visible(self, ident):
        return not self.db.execute("""SELECT 1 FROM plan_sources s WHERE plan=? AND NOT EXISTS
            (SELECT 1 FROM memories m WHERE m.id=s.source AND m.created=s.created AND m.active=1)
            LIMIT 1""",(ident,)).fetchone()

    def task(self, ident, status):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO tasks VALUES (?,?,?)",
                            (ident,status,datetime.now(timezone.utc).isoformat()))
            self.db.execute("DELETE FROM tasks WHERE rowid NOT IN (SELECT rowid FROM tasks ORDER BY rowid DESC LIMIT 100)")

    def recover(self):
        with self.db:
            return self.db.execute("UPDATE tasks SET status='interrupted' WHERE status IN ('running','executing')").rowcount

    def create_plan(self, goal, steps):
        import json, uuid
        if not isinstance(goal, str) or not 1 <= len(goal.strip()) <= 500:
            raise ValueError("Objetivo inválido")
        if not isinstance(steps, list) or not 1 <= len(steps) <= 12:
            raise ValueError("O plano deve conter de 1 a 12 etapas")
        clean=[plan_step(step) for step in steps]
        ident=uuid.uuid4().hex[:16]
        now=datetime.now(timezone.utc).isoformat()
        with self.db:
            self.bind_steps(ident,clean)
            self.db.execute("INSERT INTO task_plans VALUES (?,?,?,?,?,?,?)",
                            (ident,goal.strip(),"active",json.dumps(clean,ensure_ascii=False),0,now,now))
        return self.get_plan(ident)

    def update_plan(self, ident, step_index, status, note="",*,expected=None,receipt=None):
        import json
        if status not in ("pending","in_progress","completed","blocked"):
            raise ValueError("Estado inválido")
        if not isinstance(note,str) or len(note)>500:
            raise ValueError("Nota inválida")
        if status=="completed" and not note.strip():
            raise ValueError("Conclusão exige evidência resumida")
        row=self.db.execute("SELECT steps,status,updated FROM task_plans WHERE id=?",(ident,)).fetchone()
        if not row:
            raise ValueError("Plano inexistente")
        if expected is not None and expected!=row[2]: raise ValueError("Plano alterado")
        steps=json.loads(row[0])
        if type(step_index) is not int or not 0 <= step_index < len(steps):
            raise ValueError("Etapa inexistente")
        if steps[step_index]["status"]=="completed": raise ValueError("Etapa concluída é imutável")
        if any(s["status"]!="completed" for s in steps[:step_index]):
            raise ValueError("Conclua as etapas anteriores primeiro")
        steps[step_index].update(status=status,note=note)
        if status=="completed":
            from .completion import Receipt, binding
            if (not isinstance(receipt,Receipt) or receipt.step!=step_index
                or receipt.scope!=binding(self.get_plan(ident))
                or getattr(self,"_approved_receipt",None) is not receipt):
                raise ValueError("Prova ausente ou inválida")
            self._approved_receipt=None
            steps[step_index]["receipt"]=receipt.record()
        elif receipt is not None:
            raise ValueError("Prova fora de conclusão")
        current=next((i for i,s in enumerate(steps) if s["status"] in ("pending","in_progress","blocked")),len(steps))
        plan_status="completed" if all(s["status"]=="completed" for s in steps) else "blocked" if any(s["status"]=="blocked" for s in steps) else "active"
        with self.db:
            if receipt and self.db.execute("INSERT OR IGNORE INTO consumed_receipts VALUES(?)",
                                           (receipt.uid,)).rowcount!=1:
                raise ValueError("Prova já utilizada")
            if not self.plan_visible(ident) or self.revoked_steps(ident):
                raise ValueError("Revise etapas com fontes revogadas")
            changed=self.db.execute("UPDATE task_plans SET steps=?,current_step=?,status=?,updated=? WHERE id=? AND updated=?",
                            (json.dumps(steps,ensure_ascii=False),current,plan_status,datetime.now(timezone.utc).isoformat(),ident,row[2]))
            if changed.rowcount!=1: raise ValueError("Plano desatualizado")
        return self.get_plan(ident)

    def revise_plan(self,plan,remaining,reason,*,approved=False):
        import json
        if approved is not True: raise PermissionError()
        start=plan["current_step"]
        previous=plan["steps"][start:]
        if not previous or any(r["status"]=="completed" for r in previous):
            raise ValueError("Plano sem trecho substituível")
        if not isinstance(reason,str) or not 1<=len(reason.strip())<=300:
            raise ValueError("Justifique a alteração")
        if not isinstance(remaining,list) or not 1<=len(remaining)<=12-start:
            raise ValueError("Quantidade de etapas inválida")
        prefix=plan["steps"][:start]
        replacement=[plan_step(item) for item in remaining]
        def titles(rows): return [" ".join(r["title"].casefold().split()) for r in rows]
        names=titles(replacement)
        def criteria(rows):
            return [tuple(item.get(k) for k in ("criterion","resource","expected","tool","sources","depends_on")) for item in rows]
        if ((names==titles(previous) and criteria(previous)==criteria(replacement))
                or len(set(names))!=len(names) or set(names)&set(titles(prefix))):
            raise ValueError("Rota repetida ou já concluída")
        ident=plan["id"]
        now=datetime.now(timezone.utc).isoformat()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.get_plan(ident)!=plan: raise ValueError("Plano alterado durante a revisão")
            revision=self.db.execute("SELECT COUNT(*) FROM plan_revisions WHERE plan_id=?",(ident,)).fetchone()[0]+1
            self.bind_steps(ident,replacement,start)
            self.db.execute("INSERT INTO plan_revisions VALUES (?,?,?,?,?,?,?)",
                            (ident,revision,start,json.dumps(previous),json.dumps(replacement),reason.strip(),now))
            self.db.execute("UPDATE task_plans SET steps=?,status='active',updated=? WHERE id=?",
                            (json.dumps(prefix+replacement),now,ident))
        return self.get_plan(ident)

    def get_plan(self, ident):
        import json
        if not self.plan_visible(ident): raise ValueError("Plano com referência revogada")
        row=self.db.execute("SELECT id,goal,status,steps,current_step,created,updated FROM task_plans WHERE id=?",(ident,)).fetchone()
        if not row:
            raise ValueError("Plano inexistente")
        plan=dict(zip(("id","goal","status","steps","current_step","created","updated"),row))
        plan["steps"]=json.loads(row[3])
        last=self.db.execute("SELECT revision,reason FROM plan_revisions WHERE plan_id=? ORDER BY revision DESC LIMIT 1",(ident,)).fetchone()
        if last: plan.update(revision=last[0],reason=last[1])
        stale=self.revoked_steps(ident)
        if stale:
            if len(stale)==len(plan["steps"]): raise ValueError("Plano sem fontes válidas")
            plan.pop("reason",None)
            plan["status"]="blocked"
            plan["current_step"]=min(plan["current_step"],min(stale))
            for i in stale:
                plan["steps"][i]=dict(title="Fonte revogada",status="blocked",note="",revoked=True)
        return plan

    def list_plans(self):
        rows=self.db.execute("SELECT id,goal,status,current_step,updated FROM task_plans WHERE status IN ('active','blocked') ORDER BY updated DESC LIMIT 10").fetchall()
        plans=[]
        for row in rows:
            if self.plan_visible(row[0]):
                try: plan=self.get_plan(row[0])
                except ValueError: continue
                plans.append({key:plan[key] for key in ("id","goal","status","current_step","updated")})
        return plans

    def remember(self, kind, text, supersedes=None):
        if kind=="style":
            style_pair(text)
        if kind not in ("style","personal","semantic","episodic","procedural","reflective"):
            raise ValueError("Tipo inválido")
        if not 0 < len(text.strip()) <= 2000:
            raise ValueError("Memória vazia ou longa")
        with self.db:
            if supersedes is not None:
                self.trace_literals(supersedes)
                n = self.db.execute("UPDATE memories SET active=0 WHERE id=? AND active=1", (supersedes,)).rowcount
                if n != 1:
                    raise ValueError("Memória anterior inexistente")
                self.invalidate()
            c = self.db.execute("INSERT INTO memories(kind,text,source,created,supersedes) VALUES(?,?,?,?,?)",
                (kind,text,"owner",datetime.now(timezone.utc).isoformat(),supersedes))
            if self.index is not None:
                self.index.clear()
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
        """Rank owner-approved memories with BM25-style lexical relevance.

        Phrase matches and query coverage help short personal facts outrank
        long records that merely share common words. This remains lexical:
        an explicitly supplied experimental embedder can add semantic ranking.
        """
        if self.index is not None:
            revision=self.revision()
            if revision!=self.index_revision:
                self.index.clear()
                self.index_revision=revision
            self.index.mode = "lexical"
        self.lookup.clear()
        query_tokens=[t for t in _tokens(query) if t not in _STOPWORDS]
        words=set(query_tokens)
        if not words:
            return []
        rows=self.db.execute(
            "SELECT id,kind,text,source,created FROM memories WHERE active=1"
        ).fetchall()
        if not rows:
            return []
        documents=[_tokens(row[2]) for row in rows]
        lengths=[len(doc) for doc in documents]
        average_length=max(1.0,sum(lengths)/len(lengths))
        token_sets=[set(doc) for doc in documents]
        document_frequency={word:sum(word in token_set for token_set in token_sets) for word in words}
        normalized_query=" ".join(query_tokens)
        ranked=[]
        for row, tokens, length, token_set in zip(rows,documents,lengths,token_sets):
            overlap=words & token_set
            if not overlap:
                continue
            score=0.0
            for word in overlap:
                frequency=tokens.count(word)
                df=document_frequency[word]
                inverse=math.log(1+(len(rows)-df+0.5)/(df+0.5))
                denominator=frequency+1.2*(1-0.75+0.75*length/average_length)
                score+=inverse*(frequency*2.2)/denominator
            coverage=len(overlap)/len(words)
            score+=coverage*1.25
            normalized_text=" ".join(tokens)
            if normalized_query and normalized_query in normalized_text:
                score+=2.0
            ranked.append((score,row))
        ranked.sort(key=lambda item:(item[0],item[1][4],item[1][0]),reverse=True)
        ordered=[row for _,row in ranked]
        if self.index is not None:
            ordered=self.index.rank(query,rows,ordered)
        self.lookup.update((row[0],row[4]) for row in ordered[:5])
        return [dict(zip(("id","kind","text","source","created"),row))
                for row in ordered[:5]]

    def trace_literals(self, ident):
        """Proteção para cópias literais em planos anteriores à proveniência explícita."""
        import json
        row=self.db.execute("SELECT created,text FROM memories WHERE id=?",(ident,)).fetchone()
        if not row: return
        stamp,text=row
        needle=" ".join(text.casefold().split())
        def mentions(value):
            return needle in " ".join(value.casefold().split())
        for pid,goal,raw in self.db.execute("SELECT id,goal,steps FROM task_plans"):
            reason=self.db.execute("SELECT reason FROM plan_revisions WHERE plan_id=? ORDER BY revision DESC LIMIT 1",(pid,)).fetchone()
            if mentions(goal) or (reason and mentions(reason[0])):
                self.db.execute("INSERT OR IGNORE INTO plan_sources VALUES(?,?,?)",(pid,ident,stamp))
            stale=set()
            for i,step in enumerate(json.loads(raw)):
                if (any(mentions(step.get(key,"")) for key in ("title","note","resource","expected"))
                        or stale.intersection(step.get("depends_on",[]))):
                    stale.add(i)
                    self.db.execute("INSERT OR IGNORE INTO step_sources VALUES(?,?,?,?)",(pid,i,ident,stamp))

    def forget(self, ident):
        with self.db:
            row=self.db.execute("SELECT created,text FROM memories WHERE id=?",(ident,)).fetchone()
            if not row: return 0
            self.invalidate()
            self.trace_literals(ident)
            # Uma união não pode reaparecer pela desfação de outra união.
            merged=[r[0] for r in self.db.execute("""WITH RECURSIVE derived(id) AS (
                SELECT ? UNION SELECT merged_id FROM memory_reviews JOIN derived
                ON left_id=derived.id OR right_id=derived.id
                WHERE merged_id IS NOT NULL AND undone IS NULL)
                SELECT id FROM derived WHERE id<>?""",(ident,ident))]
            for mid in merged:
                self.trace_literals(mid)
                self.db.execute("UPDATE memories SET active=0 WHERE id=?",(mid,))
                self.db.execute("DELETE FROM memory_reviews WHERE merged_id=?",(mid,))
            self.db.execute("DELETE FROM memory_reviews WHERE left_id=? OR right_id=? OR merged_id=?",(ident,)*3)
            count = self.db.execute("DELETE FROM memories WHERE id=?",(ident,)).rowcount
            if self.index is not None:
                self.index.clear()
            return count

    def export(self):
        return [dict(zip(("id","kind","text","source","created","active","supersedes"),r))
                for r in self.db.execute("SELECT id,kind,text,source,created,active,supersedes FROM memories ORDER BY id")]
    def close(self):
        if self.index is not None:
            self.index.clear()
        self.db.close()
