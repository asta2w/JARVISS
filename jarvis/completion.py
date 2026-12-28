"""Contratos fechados. A prova só nasce de uma observação do executor local."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from pathlib import PureWindowsPath
import time
from uuid import uuid4


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Contract:
    title: str
    tool: str
    resource: str
    criterion: str
    expected: str
    precondition: str

    @classmethod
    def parse(cls, item):
        if set(item) != {"title","tool","resource","criterion","expected"}:
            raise ValueError("Contrato incompleto")
        if any(not isinstance(v,str) or not v.strip() or len(v)>500 for v in item.values()):
            raise ValueError("Valor inválido")
        tool, op, path = item["tool"],item["criterion"],item["resource"]
        rules = {"read_text": (("equals","contains"),"regular_file"),
                 "list_files": (("member",),"directory"),
                 "save_note": (("equals",),"exclusive_create")}
        if tool not in rules or op not in rules[tool][0] or len(item["title"])>240:
            raise ValueError("Critério não suportado")
        if tool == "save_note":
            if path != "new": raise ValueError("Exige nova nota")
        else:
            target=PureWindowsPath(path)
            if target.anchor or ":" in path or ".." in target.parts or "\x00" in path:
                raise ValueError("Fora de escopo")
        return cls(**item, precondition=rules[tool][1])

    def step(self):
        step=asdict(self)
        step.update(status="pending",note="")
        return step


def binding(plan):
    index=plan["current_step"]
    return digest([plan["id"],plan["goal"],plan.get("revision",0),
                   plan["updated"],index,plan["steps"][index]])


def observe_resource(reg, step, args, data):
    tool=step["tool"]
    if tool=="save_note":
        if data.get("confirmado") is not True or args.get("text")!=step["expected"]:
            return None
        path=data["arquivo"]
    else:
        path=step["resource"]
        if args.get("path")!=path or data.get("path")!=path: return None
    snapshot=reg.snapshot(tool,path)
    if tool=="list_files":
        if data["truncated"] or step["expected"] not in data["entries"]: return None
        if snapshot["hash"]!=digest(sorted(data["entries"])): return None
    else:
        text=args["text"] if tool=="save_note" else data["text"]
        if snapshot["hash"]!=digest(text): return None
        if step["criterion"]=="equals" and text!=step["expected"]: return None
        if step["criterion"]=="contains" and step["expected"] not in text: return None
    return path,snapshot


@dataclass(frozen=True)
class Receipt:
    uid: str
    scope: str
    revision: int
    step: int
    tool: str
    kind: str
    resource: str
    observation: dict
    issued: float

    @classmethod
    def issue(cls,reg,plan,name,kind,args,data):
        idx=plan["current_step"]
        step=plan["steps"][idx]
        if step.get("tool")!=name or "criterion" not in step: return None
        observed=observe_resource(reg,step,args,data)
        if not observed: return None
        path,snapshot=observed
        return cls(uuid4().hex,binding(plan),plan.get("revision",0),idx,
                   name,kind,path,snapshot,time.monotonic())

    def matches(self,reg,plan,index):
        return (index==self.step==plan["current_step"] and binding(plan)==self.scope
                and 0 <= time.monotonic()-self.issued <= 60
                and reg.snapshot(self.tool,self.resource)==self.observation)

    def record(self):
        fields=asdict(self)
        del fields["issued"]
        return fields
