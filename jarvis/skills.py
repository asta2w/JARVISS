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
        name="nota-"+secrets.token_hex(4)+".txt"
        confirm("Criar "+name+" na pasta do JARVIS?\n\n"+text)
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
        reg.add(Tool("remember","Gravação permanente mediante pedido explícito de persistência. Nunca para conversa casual.",
                     {"text":"Fato curto e não sensível"},remember),effect=True)
        reg.add(Tool("save_note","Cria um novo arquivo de texto no espaço do JARVIS após confirmação.",
                     {"text":"Texto completo da nota"},note),effect=True)
    return reg
