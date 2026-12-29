"""Persistent, provenance-aware working world state. No model-authored facts are promoted."""
from datetime import datetime, timezone
import re
import unicodedata
import hashlib
import uuid


def norm(value):
    value=unicodedata.normalize("NFKD",value.casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


_SUBJECT=r"(?P<entity>\w+(?:\s+\w+){0,3}?)"
_REL=r"(?P<relation>(?i:usa|tem|possui|vale|\u00e9|corresponde a|fica com|cont\u00e9m))"
_VALUE=r"(?P<value>[^.;!?\n]{1,100})"
_ASSERT=re.compile(r"^\s*"+_SUBJECT+r"\s+(?:agora\s+)?"+_REL+r"\s+"+_VALUE)


class WorldState:
    """Small event-backed fact ledger shared by all JARVIS modalities and sessions."""
    def __init__(self,db):
        self.db=db
        db.execute("""CREATE TABLE IF NOT EXISTS world_meta(
            key TEXT PRIMARY KEY,value TEXT NOT NULL)""")
        db.execute("INSERT OR IGNORE INTO world_meta VALUES('scope','workspace')")
        db.execute("INSERT OR IGNORE INTO world_meta VALUES('scenario_id','default')")
        db.execute("""CREATE TABLE IF NOT EXISTS world_facts(
            scope TEXT NOT NULL,entity TEXT NOT NULL,relation TEXT NOT NULL,value TEXT NOT NULL,
            version INTEGER NOT NULL,source TEXT NOT NULL,updated TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY(scope,entity,relation))""")
        db.execute("""CREATE TABLE IF NOT EXISTS world_events(
            id INTEGER PRIMARY KEY,scope TEXT NOT NULL,kind TEXT NOT NULL,entity TEXT NOT NULL,
            relation TEXT NOT NULL,old_value TEXT NOT NULL,new_value TEXT NOT NULL,
            source TEXT NOT NULL,created TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS world_inputs(
            source TEXT PRIMARY KEY,digest TEXT NOT NULL,scope TEXT NOT NULL,created TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS world_directives(
            id INTEGER PRIMARY KEY, scope TEXT NOT NULL, kind TEXT NOT NULL,
            label TEXT NOT NULL, body TEXT, source TEXT UNIQUE NOT NULL, created TEXT NOT NULL)""")
        db.execute("""CREATE INDEX IF NOT EXISTS directives_by_scope
            ON world_directives(scope,kind,label,id)""")
        # Migrate the first experimental scenario namespace without losing facts.
        for table in ("world_facts","world_events","world_inputs"):
            db.execute(f"UPDATE {table} SET scope='scenario:default' WHERE scope='scenario'")
        db.commit()

    @property
    def scope(self):
        return self.db.execute("SELECT value FROM world_meta WHERE key='scope'").fetchone()[0]

    @property
    def namespace(self):
        if self.scope=="workspace": return "workspace"
        ident=self.db.execute("SELECT value FROM world_meta WHERE key='scenario_id'").fetchone()[0]
        return "scenario:"+ident

    def _first_entity(self,text):
        clauses=re.split(r"\s+e\s+(?=(?:projeto|grupo|equipe|time|arquivo|modulo|tarefa)\s+[A-Z])",text,flags=re.I)
        for clause in clauses:
            m=_ASSERT.match(clause)
            if not m: continue
            entity=m.group("entity").strip()
            words=entity.split()
            typed=bool(words and words[0].casefold() in {"projeto","grupo","equipe","time","arquivo","modulo","tarefa"})
            if typed or all(token[:1].isupper() for token in words): return norm(entity)
        return None

    def _scope(self,text):
        folded=norm(text)
        markers=("apenas teoria","so na teoria","somente teoria","so hipotese","apenas hipotese","sem executar nada","nao execute nada","somente como hipotese","nao pode executar")
        # Leaving the sandbox requires a standalone control, never a substring.
        exit_control=r"(?:sair da teoria|saia da teoria|fim da hipotese|voltar ao workspace|agora execute|pode executar|vamos executar)"
        explicit_pair=re.fullmatch(r"(?:saia|sair) da teoria\. agora execute [a-z0-9 ]+[.!]?",folded)
        if re.fullmatch(exit_control+r"[.!]?",folded) or (
                explicit_pair and not re.search(r"\b(?:nao|nunca|sem|se|mas|exceto|apenas|so|teoria)\b",folded.split(".",1)[1])):
            self.db.execute("UPDATE world_meta SET value='workspace' WHERE key='scope'")
            return self.scope
        current=self.namespace
        entities=[r[0] for r in self.db.execute("SELECT DISTINCT entity FROM world_facts WHERE scope=? AND active=1",(current,))]

        if any(x in folded for x in markers):
            entity=self._first_entity(text)
            continuing=any(x in folded for x in ("continuamos","nesse cenario","neste cenario","no mesmo cenario"))
            if entity and entity not in entities and not continuing:
                self.db.execute("UPDATE world_meta SET value=? WHERE key='scenario_id'",(entity,))
            self.db.execute("UPDATE world_meta SET value='scenario' WHERE key='scope'")
            return self.scope
        if any(x in folded for x in ("retome","retomar","volte ao cenario","voltar ao cenario")):
            candidates=[]
            rows=self.db.execute("SELECT DISTINCT scope,entity FROM world_facts WHERE scope LIKE 'scenario:%' AND active=1").fetchall()
            for namespace,entity in rows:
                full=entity
                words=[token for token in entity.split() if token not in {"projeto","grupo","equipe","time","arquivo","modulo","tarefa"}]
                aliases=[full,*words]
                if len(words)>=2: aliases.append(" ".join(words[-2:]))
                for alias in aliases:
                    if len(alias)>2 and re.search(r"(?<!\w)"+re.escape(alias)+r"(?!\w)",folded):
                        candidates.append((len(alias),namespace.split(":",1)[1]))
            if candidates:
                longest=max(length for length,_ in candidates)
                namespaces={namespace for length,namespace in candidates if length==longest}
                if len(namespaces)>1:
                    return "ambiguous"
                if len(namespaces)==1:
                    self.db.execute("UPDATE world_meta SET value=? WHERE key='scenario_id'",(next(iter(namespaces)),))
                    self.db.execute("UPDATE world_meta SET value='scenario' WHERE key='scope'")
        return self.scope

    def _put(self,scope,entity,relation,value,source,kind="assert"):
        entity=" ".join(entity.strip().split())
        relation=norm(relation)
        value=" ".join(value.strip(" \t,:").split())
        if not (1<=len(entity)<=80 and 1<=len(relation)<=40 and 1<=len(value)<=120):
            return False
        old=self.db.execute("SELECT value,version FROM world_facts WHERE scope=? AND entity=? AND relation=? AND active=1",
                            (scope,norm(entity),relation)).fetchone()
        if old and norm(old[0])==norm(value):
            return False
        version=old[1]+1 if old else 1
        now=datetime.now(timezone.utc).isoformat()
        self.db.execute("INSERT OR REPLACE INTO world_facts VALUES(?,?,?,?,?,?,?,1)",
                        (scope,norm(entity),relation,value,version,source,now))
        self.db.execute("INSERT INTO world_events(scope,kind,entity,relation,old_value,new_value,source,created) VALUES(?,?,?,?,?,?,?,?)",
                        (scope,kind,entity,relation,old[0] if old else "",value,source,now))
        return True

    def directives(self):
        return self.db.execute("""
            SELECT kind,label,body,id FROM world_directives WHERE id IN (
                SELECT max(id) FROM world_directives WHERE scope=? GROUP BY kind,label
            ) AND body IS NOT NULL ORDER BY kind,label""",(self.namespace,)).fetchall()

    def revision(self):
        return self.db.execute("SELECT coalesce(max(id),0) FROM world_directives WHERE scope=?",
                               (self.namespace,)).fetchone()[0]

    def _directive(self,text,source):
        # Only explicit, labelled declarations. No conversion to tool permissions.
        match=re.fullmatch(
            r"(revogar )?(objetivo|restri[c\u00e7][a\u00e3]o|decis[a\u00e3]o|hip[o\u00f3]tese) \[([\w-]{1,32})\](?::[ \t]*([^\r\n]{1,240}))?",
            text.strip(),re.I)
        if not match:
            return None
        revoke,kind,label,body=match.groups()
        kind,label=norm(kind),norm(label)
        if bool(revoke)==bool(body):
            return 0
        live={(k,l):v for k,l,v,_ in self.directives()}
        if live.get((kind,label))==body:
            return 0
        self.db.execute("""INSERT INTO world_directives(scope,kind,label,body,source,created)
                           VALUES(?,?,?,?,?,?)""",
                        (self.namespace,kind,label,body,source,datetime.now(timezone.utc).isoformat()))
        return 1

    def ingest(self,text,source=None):
        with self.db:
            return self._ingest(text,source)

    def _ingest(self,text,source=None):
        if not isinstance(text,str) or not text.strip(): return {"scope":self.scope,"updates":0}
        source=source or uuid.uuid4().hex
        digest=hashlib.sha256(text.encode("utf-8")).hexdigest()
        prior=self.db.execute("SELECT digest,scope FROM world_inputs WHERE source=?",(source,)).fetchone()
        if prior:
            if prior[0]!=digest: raise ValueError("Identificador de turno reutilizado com outro conteudo")
            return {"scope":"scenario" if prior[1].startswith("scenario:") else "workspace","namespace":prior[1],"updates":0,"facts":len(self.facts(prior[1])),"duplicate":True}
        change=self._directive(text,source)
        mode=self._scope(text) if change is None else self.scope
        if mode=="ambiguous":
            return dict(scope=self.scope,namespace=self.namespace,updates=0,
                        facts=len(self.facts()),clarify=True)
        scope=self.namespace
        self.db.execute("INSERT INTO world_inputs VALUES(?,?,?,?)",(source,digest,scope,datetime.now(timezone.utc).isoformat()))
        if change is not None or "?" in text:
            return dict(scope=mode,namespace=scope,updates=change or 0,facts=len(self.facts(scope)))
        folded=norm(text)
        updates=0
        # A deliberate swap is a reversible state transition, not a request to
        # execute tools. Preserve both values and record both resulting versions.
        if re.match(r"^(?:por favor,? )?(inverta|troque|trocar|permut(e|ar)|swap)\b",folded):
            entities=[r[0] for r in self.db.execute(
                "SELECT DISTINCT entity FROM world_facts WHERE scope=? AND active=1 ORDER BY entity",(scope,))]
            # Match longest names first at each position, with no overlapping spans.
            names=sorted(entities,key=len,reverse=True)
            pattern=r"(?<!\w)(?:"+"|".join(map(re.escape,names))+r")(?!\w)"
            chosen=[(name,name) for name in dict.fromkeys(re.findall(pattern,folded))] if names else []
            if len(chosen)==2:
                a,b=chosen
                rows=self.db.execute("SELECT relation,value FROM world_facts WHERE scope=? AND entity=? AND active=1",(scope,a[0])).fetchall()
                for relation,av in rows:
                    bv=self.db.execute("SELECT value FROM world_facts WHERE scope=? AND entity=? AND relation=? AND active=1",(scope,b[0],relation)).fetchone()
                    if bv:
                        updates+=self._put(scope,a[1],relation,bv[0],source,"swap")
                        updates+=self._put(scope,b[1],relation,av,source,"swap")
        # Parse only explicit user assertions. Model answers and tool output are
        # never ingested. Each clause ends at punctuation or the next assertion.
        clauses=re.split(r"\s+e\s+(?=(?:projeto|grupo|equipe|time|arquivo|modulo|tarefa)\s+[A-Z])",text,flags=re.I)
        for clause in clauses:
            m=_ASSERT.match(clause)
            entity=m.group("entity").strip() if m else ""
            words=entity.split()
            typed=bool(words and words[0].casefold() in {"projeto","grupo","equipe","time","arquivo","modulo","tarefa"})
            if m and (typed or all(token[:1].isupper() for token in words)):
                value=m.group("value").strip(" ,;:")
                if value:
                    updates+=self._put(scope,entity,m.group("relation"),value,source)
        return {"scope":mode,"namespace":scope,"updates":updates,"facts":len(self.facts(scope))}

    def facts(self,scope=None):
        scope=scope or self.namespace
        if scope=="scenario":
            ident=self.db.execute("SELECT value FROM world_meta WHERE key='scenario_id'").fetchone()[0]
            scope="scenario:"+ident
        rows=self.db.execute("SELECT entity,relation,value,version,source FROM world_facts WHERE scope=? AND active=1 ORDER BY entity,relation",(scope,)).fetchall()
        return [dict(entity=r[0],relation=r[1],value=r[2],version=r[3],source=r[4]) for r in rows]

    def context(self):
        rows=self.facts()
        lines=[f"ESCOPO COGNITIVO: {self.scope} ({self.namespace}). Este estado persistente e versionado nao e autorizacao para efeitos." ]
        lines.append("FATOS ATIVOS (origem: declaracoes do usuario; atualizacoes e trocas registradas). Este snapshot e mais recente e prevalece sobre valores antigos no historico; nao reaplique operacoes ja refletidas aqui:")
        if rows:
            lines.extend(f"- {r['entity']} | {r['relation']} | {r['value']} | v{r['version']}" for r in rows)
        else:
            lines.append("Nenhum fato ativo neste escopo ainda.")
        active=self.directives()
        if active:
            lines.append("REGISTROS ATIVOS do usuario. Hipoteses sao incertas. Nenhum registro concede permissao ou comprova execucao.")
            for kind,label,body,_ in active:
                lines.append(f"- {kind} [{label}]: {body}")
        latest=self.db.execute("SELECT kind,entity,relation,old_value,new_value FROM world_events WHERE scope=? ORDER BY id DESC LIMIT 4",(self.namespace,)).fetchall()
        if latest:
            kind,entity,relation,old,new=latest[0]
            if kind=="swap": lines.append(f"ATUALIZACAO DETERMINISTICA JA APLICADA NESTE ESTADO: os valores de {entity} e da outra entidade mencionada foram trocados. A atualizacao interna ja esta autorizada pela frase do usuario; nao peca autorizacao novamente e nao tente executar uma acao externa.")
            elif old: lines.append(f"CORRECAO DETERMINISTICA JA APLICADA NESTE ESTADO: {entity}.{relation} mudou de {old} para {new}. Nao peca autorizacao novamente.")
        for kind,entity,relation,old,new in reversed(latest):
            if kind=="swap": lines.append(f"EVENTO APLICADO: troca de {entity}.{relation}: {old} -> {new}. Ja esta refletida nos fatos atuais; nao troque novamente.")
            elif old: lines.append(f"EVENTO APLICADO: correcao de {entity}.{relation}: {old} -> {new}.")
        if self.scope=="scenario":
            lines.append("MODO TEORICO: nao consulte memoria pessoal, arquivos, aplicativos, rede nem outras ferramentas. Nao execute efeitos externos. Atualizacoes da propria tabela cognitiva ja foram aplicadas deterministicamente antes da inferencia; isso nao e uma acao no PC e nao requer confirmacao adicional. Responda usando o snapshot atual. Uma troca altera ambos os valores; nao some, nao infira nem recupere dados externos.")
        else:
            lines.append("Use estes fatos como estado atual compartilhado entre texto, voz, tela e tarefas. Correcoes posteriores substituem a versao anterior. Se houver conflito ou falta de dado, pergunte; nao invente nem converta hipotese em fato confirmado.")
        return "\n".join(lines)

    def close(self):
        pass
