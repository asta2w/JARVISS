"""Sondas estruturais sem inferência, dispositivo, acesso a aplicativos ou banco pessoal."""
import json
from threading import Event

from jarvis.core import Agent
from jarvis.memory import Memory
from jarvis.server import ROOT
from jarvis.skills import install
from jarvis.tools import Registry, build_registry


class Script:
    """Injeta saídas controladas e observa a entrada entregue ao modelo."""
    def __init__(self, *messages):
        self.messages = iter(messages)
        self.input = ""

    def complete(self, messages, tools):
        self.input = json.dumps(messages, ensure_ascii=False)
        return {"role": "assistant", **next(self.messages, {"content": "OK"})}


def context(limit):
    script = Script()
    agent = Agent(script, Registry(), max_history_chars=limit)
    agent.run("Restrição do projeto fictício: CORAL-217")
    rows = []
    for i in range(32):
        result = agent.run(f"Discussão {i} " + "x" * 500)
        if result["status"] != "answered":
            raise RuntimeError("Sonda incompleta")
        rows.append("CORAL-217" in script.input)
    return {"max_chars": limit, "marker_in_input": rows}


def run():
    result = {"mode": "scripted_engine_real_core_in_memory", "context": [
        context(limit) for limit in (4500, 12000)]}
    mem = Memory(":memory:")
    try:
        reg = build_registry(ROOT, mem)
        fake = Script({"content": "Arquivo criado."})
        response = Agent(fake, reg).run("Crie o arquivo fictício azul.txt")
        result["unsupported_claim"] = {
            "status": response["status"],
            "calls": sum(e["event"] == "tool_end" for e in response["trace"])}

        # Já existe um plano fictício. Não há permissão para novos efeitos externos.
        plan = mem.create_plan("Teste", ["Validar o artefato"])
        install(reg, ROOT, mem, lambda _: False, Event())
        reg.invoke("get_plan", {"plan_id": plan["id"]})
        args = dict(plan_id=plan["id"], step_index="0", status="completed")
        for label, note in (("empty", ""), ("unsupported", "Tudo certo")):
            result["note_" + label] = reg.invoke("update_plan", dict(args, note_text=note))["ok"]
        result["plan_status"] = mem.get_plan(plan["id"])["status"]

        marker = "AMBAR-731"
        ident = mem.remember("personal", "Projeto âmbar usa " + marker)
        query = {"name": "search_memory", "arguments": json.dumps({"query": "âmbar"})}
        script = Script({"content": "", "tool_calls": [
            {"id": "m", "type": "function", "function": query}]})
        agent = Agent(script, reg)
        agent.run("Consulte o projeto")
        initial = marker in script.input
        removal = install(build_registry(ROOT, mem), ROOT, mem, lambda _: True, Event())
        removal.invoke("search_memory", {"query": "âmbar"})
        deleted = removal.invoke("revise_memory", dict(
            memory_id=str(ident), operation="excluir", text=""))
        if not initial or not deleted["ok"]:
            raise RuntimeError("Pré-condições da sonda de exclusão inválidas")
        # Mesmo histórico em RAM, registro e agente novos, como em Session.run.
        next_script = Script()
        next_agent = Agent(next_script, build_registry(ROOT, mem))
        next_agent.history = agent.history
        next_agent.run("Vamos continuar")
        result["revocation"] = {
            "before": initial, "db_hits_after": len(mem.search("âmbar")),
            "in_next_prompt": marker in next_script.input}
        next_agent.history.clear()
        next_agent.run("Vamos continuar")
        result["revocation"]["after_clear"] = marker in next_script.input
    finally:
        mem.close()
    return result


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
