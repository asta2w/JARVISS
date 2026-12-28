"""Capacidades disponíveis ao modelo. O modelo nunca fornece um caminho executável."""
import hashlib
import json
from pathlib import Path
import secrets

from .memory import terms, STYLE, style_pair
from .server import checked, STATE
from .tools import Tool
from .windows import Apps, Controls


def research(query):
    """Consulta somente os arquivos de referência que o dono forneceu."""
    base=Path.home()/"Documents"/"Skydive"
    words={term for term in terms(query) if len(term)>2 or any(ch.isdigit() for ch in term)}
    candidates=[]
    for ref in json.loads(checked(STATE/"fontes.json").read_text(encoding="utf-8-sig")):
        name=ref["name"]
        if Path(name).name!=name or ":" in name or not name.endswith(".txt"):
            continue
        path=checked(base/name)
        if not path.is_file() or path.stat().st_size>128_000 or path.stat().st_nlink!=1:
            continue
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=ref["sha256"]:
            continue
        for n,line in enumerate(data.decode("utf-8-sig").splitlines(),1):
            line=line.strip()
            if len(line)<35 or line.startswith("http"):
                continue
            common=words & terms(line)
            if common:
                score=len(common)*3+len(words & terms(name))
                candidates.append((score,{"fonte":name,"linha":n,"trecho":line[:770]}))
    return [entry for _,entry in sorted(candidates,key=lambda x:-x[0])[:4]]


def install(reg,folder,mem,approve,cancel,window=None,provisional=None):
    def confirm(message):
        if cancel.is_set() or not approve(message) or cancel.is_set():
            raise PermissionError()

    def remember(text):
        confirm("Guardar na memória pessoal?\n\n"+text)
        ident=mem.remember("personal",text)
        row=mem.db.execute("SELECT text FROM memories WHERE active=1 AND id=?",(ident,)).fetchone()
        if row!=(text,):
            raise RuntimeError("Não foi possível confirmar a memória")
        return {"id":ident,"gravada":True}

    seen={}
    def search(query):
        seen.clear()
        rows=mem.search(query)
        seen.update((str(row["id"]),row["text"]) for row in rows
                    if row["kind"]=="personal" and row["source"]=="owner")
        return rows

    def revise_memory(memory_id,operation,text):
        if memory_id not in seen: raise ValueError()
        ident=int(memory_id)
        old=seen.pop(memory_id)
        def current():
            return mem.db.execute("SELECT text FROM memories WHERE id=? AND active=1 AND kind='personal' AND source='owner'",(ident,)).fetchone()
        if current()!=(old,): raise ValueError()
        if operation=="corrigir" and text.strip() and text.strip()!=old:
            confirm(f"Corrigir e limpar a conversa e a fila? A versão anterior ficará inativa. Planos vinculados sairão do contexto.\n\n{old}\n\nNova versão\n{text}")
            if current()!=(old,): raise ValueError()
            new=mem.remember("personal",text.strip(),supersedes=ident)
            if current() or not mem.db.execute("SELECT 1 FROM memories WHERE id=? AND active=1 AND text=?",(new,text.strip())).fetchone():
                raise RuntimeError()
            return {"corrigida":True,"id":new}
        if operation=="excluir" and not text:
            confirm(f"Excluir este registro e limpar a conversa e a fila? Planos vinculados sairão do contexto. Versões anteriores inativas serão mantidas.\n\n{old}")
            if current()!=(old,) or mem.forget(ident)!=1 or current(): raise RuntimeError()
            return {"excluida":True,"id":ident}
        raise ValueError()

    def adapt_style(aspecto,valor,duracao):
        style_pair(f"{aspecto} = {valor}")
        if cancel.is_set() or duracao not in ("conversa","permanente"):
            raise ValueError()
        if duracao=="permanente":
            confirm(f"Usar também nas próximas conversas?\n{aspecto} = {valor}")
            mem.save_style(aspecto,valor)
            provisional.pop(aspecto,None)
        else:
            provisional[aspecto]=valor
        return {"aspecto":aspecto,"valor":valor,"duracao":duracao}

    def note(text):
        if not text.strip():
            raise ValueError()
        from .tools import MissingProof
        plan=getattr(reg,"plan",None)
        key=None
        if plan:
            if plan["status"]!="active" or plan!=mem.get_plan(plan["id"]):
                raise MissingProof()
            step=plan["steps"][plan["current_step"]]
            if step.get("tool")!="save_note" or step.get("expected")!=text:
                raise MissingProof()
            key=(plan["id"],plan.get("revision",0),plan["current_step"])
            existing=mem.db.execute("SELECT filename FROM plan_notes WHERE plan=? AND revision=? AND step=?",key).fetchone()
            if existing:
                # Retomada somente por releitura. Não repetir escrita incerta.
                file=existing[0]
                if Path(file).name!=file or not file.startswith("nota-"): raise RuntimeError()
                target=checked(folder/file)
                if target.stat().st_nlink!=1 or target.stat().st_size!=len(text.encode()) or target.read_bytes()!=text.encode():
                    raise RuntimeError()
                return {"arquivo":file,"confirmado":True,"retomada":True}
        name="nota-"+secrets.token_hex(4)+".txt"
        confirm("Criar "+name+" na pasta do JARVIS?\n\n"+text)
        if key:
            with mem.db:
                mem.db.execute("BEGIN IMMEDIATE")
                if plan!=mem.get_plan(plan["id"]) or cancel.is_set(): raise MissingProof()
                mem.db.execute("INSERT INTO plan_notes VALUES(?,?,?,?)",(*key,name))
        path=checked(folder/name)
        with path.open("xb") as out:
            out.write(text.encode())
        if checked(path).read_bytes()!=text.encode():
            raise RuntimeError("Não confirmado")
        return {"arquivo":name,"confirmado":True}

    if window:
        Controls(window,approve,cancel).register(reg)
    else:
        Apps(approve,cancel).register(reg)
        if provisional is not None:
            reg.add(Tool("adapt_style","Adapte o estilo ao feedback sobre como conversar. Use conversa por padrão. Permanente só a pedido explícito.",
                         {"aspecto":", ".join(STYLE),"valor":" | ".join(k+": "+", ".join(v) for k,v in STYLE.items()),
                          "duracao":"conversa ou permanente"},adapt_style),effect=True)
        if checked(STATE/"fontes.json").is_file():
            reg.add(Tool("search_research","Busca nos 14 documentos do Skydive fornecidos sobre o projeto JARVIS. Cite a fonte e a linha.",
                         {"query":"Termos importantes para a busca documental"},research))
        if "search_memory" in reg.entries:
            reg.entries["search_memory"].run=search
            reg.add(Tool("revise_memory","Corrigir ou excluir uma memória pessoal a pedido explícito. Consulte search_memory antes. Requer confirmação.",
                         {"memory_id":"ID da última busca","operation":"corrigir ou excluir","text":"Novo fato ou string vazia para excluir"},revise_memory),effect=True)
        reg.add(Tool("remember","Gravação permanente mediante pedido explícito de persistência. Nunca para conversa casual.",
                     {"text":"Fato curto e não sensível"},remember),effect=True)
        reg.add(Tool("save_note","Cria um novo arquivo de texto no espaço do JARVIS após confirmação.",
                     {"text":"Texto completo da nota"},note),effect=True)
        from .procedures import install_routines
        install_routines(reg,mem,cancel)
    revisions=0
    def track(plan):
        reg.plan=plan
        return plan

    def describe(items):
        from .memory import plan_step
        if not isinstance(items,list): raise ValueError()
        labels=[]
        for item in items:
            step=plan_step(item)
            tool=step.get("tool")
            if tool and tool not in reg.entries: raise ValueError()
            label=step["title"]+(f" [{tool}]" if tool else "")
            if "criterion" in step:
                label+=f" · {step['resource']} · {step['criterion']} · {step['expected']}"
            if step.get("sources"): label+=f" · memórias {step['sources']}"
            if step.get("depends_on"): label+=f" · etapas {step['depends_on']}"
            labels.append(label)
        return labels

    def revise_plan(plan_id,remaining_json,reason):
        nonlocal revisions
        plan=getattr(reg,"plan",None)
        if not plan or plan["id"]!=plan_id or revisions>=2:
            raise ValueError("Consulte o plano antes de revisar. Limite de duas revisões por pedido.")
        remaining=json.loads(remaining_json)
        labels=describe(remaining)
        start=plan["current_step"]
        old="\n".join("• "+s["title"] for s in plan["steps"][start:])
        new="\n".join("• "+t for t in labels)
        confirm(f"Revisar o plano de {plan['goal']}?\n{reason}\n\nManter {start} etapas concluídas.\nSubstituir\n{old}\n\nPor\n{new}")
        result=mem.revise_plan(plan,remaining,reason,approved=True)
        revisions+=1
        return track(result)

    def start_plan(goal,steps_json):
        try:
            steps=json.loads(steps_json)
        except (TypeError,json.JSONDecodeError):
            raise ValueError("Etapas devem ser uma lista JSON")
        labels=describe(steps)
        confirm("Salvar o plano desta tarefa no histórico local?\n\n"+goal+"\n"+"\n".join(labels))
        return track(mem.create_plan(goal,steps))
    def update_plan(plan_id,step_index,status,note_text):
        try:
            index=int(step_index)
        except (TypeError,ValueError):
            raise ValueError("Índice inválido")
        active=getattr(reg,"plan",None)
        if not active or active["id"]!=plan_id or active!=mem.get_plan(plan_id):
            raise ValueError("Consulte o plano atualizado antes de alterar")
        if cancel.is_set(): raise PermissionError()
        receipt=None
        if status=="completed":
            from .tools import MissingProof
            receipt=reg.evidence.consume(reg,active,index)
            if not receipt: raise MissingProof()
        mem._approved_receipt=receipt
        try:
            return track(mem.update_plan(plan_id,index,status,note_text,expected=active["updated"],receipt=receipt))
        finally:
            mem._approved_receipt=None
    def get_plan(plan_id):
        return track(mem.get_plan(plan_id))
    reg.add(Tool("revise_plan","Depois de get_plan ou start_plan, substitui somente o restante do plano diante de evidência nova. Requer confirmação.",
                 {"plan_id":"ID do plano","remaining_json":"Contratos pendentes no formato de start_plan","reason":"Motivo observado, sem dados sensíveis"},revise_plan),effect=True)
    reg.add(Tool("start_plan","Cria um plano local persistente para uma tarefa com várias etapas. steps_json deve ser uma lista JSON com title, tool, resource, criterion e expected. read_text usa caminho e contains ou equals, list_files caminho e member, save_note new e equals. Etapas sem contrato exigem revisão. sources contém IDs inteiros da última busca e depends_on índices anteriores desde zero, opcionais. Requer confirmação.",
                 {"goal":"Objetivo resumido","steps_json":"Lista JSON de 1 a 12 etapas"},start_plan),effect=True)
    reg.add(Tool("update_plan","Atualiza o estado de uma etapa após verificar seu resultado. Conclua após uma ferramenta verificar a etapa atual. Só uma nota não basta. Status: pending, in_progress, completed ou blocked.",
                 {"plan_id":"ID retornado por start_plan","step_index":"Índice da etapa começando em zero","status":"pending, in_progress, completed ou blocked","note_text":"Evidência resumida, sem dados privados"},update_plan),effect=True)
    reg.add(Tool("get_plan","Recupera objetivo, etapas e progresso de um plano persistido.",
                 {"plan_id":"ID do plano"},get_plan))
    reg.add(Tool("list_active_plans","Lista tarefas persistidas que ainda estão ativas ou bloqueadas, para permitir retomada.",
                 {},mem.list_plans))
    def discover_capabilities(query):
        wanted=terms(query)
        rows=[]
        for tool in reg.entries.values():
            if not reg.available(tool.name): continue
            score=len(wanted & terms(tool.name+" "+tool.description))
            if not wanted or score:
                rows.append((score,{"name":tool.name,"description":tool.description,"effect":tool.name in reg.effects}))
        rows.sort(key=lambda item:(item[0],item[1]["name"]),reverse=True)
        return [item for _,item in rows[:12]]
    reg.add(Tool("discover_capabilities","Pesquisa as ferramentas e habilidades atualmente disponíveis. Não executa nenhuma ação.",
                 {"query":"Objetivo ou capacidade que deseja encontrar"},discover_capabilities))
    return reg
