"""Provas técnicas por turno. Nunca classifica o texto da pessoa ou guarda conteúdo."""
from .procedures import valid


def proof(name, data):
    if valid(name, data):
        return "read"
    if not isinstance(data, dict):
        return None
    if name in ("inspect_window", "attach_window") and isinstance(data.get("controles"), list):
        return "read"
    if name == "observe_screen" and any(data.get(k) for k in ("controles","ocr","atual","agora")):
        return "read"
    fields = {"save_note": ("confirmado",), "remember": ("gravada",),
              "revise_memory": ("excluida","corrigida"), "activate_app": ("em_foco","janela_visivel"),
              "change_control": ("verified",), "append_text": ("verified",),
              "point_control": ("ponteiro_confirmado",)}
    if any(data.get(k) is True for k in fields.get(name, ())):
        return "effect"
    return None


class Evidence:
    def __init__(self):
        self.ticket = None
        self.reads = self.effects = self.failures = 0

    def observe(self, plan, name, result, reg=None, args=None, before=None):
        if not result.get("ok"):
            self.ticket = None
            self.failures += 1
            return
        if name in ("get_plan","start_plan","revise_plan","update_plan"):
            self.ticket = None
            return
        kind = proof(name, result["evidence"])
        if not kind:
            self.ticket=None
            return
        self.reads += kind == "read"
        self.effects += kind == "effect"
        self.ticket = None
        if reg and plan and plan["status"] == "active":
            from .completion import Receipt
            try:
                self.ticket=Receipt.issue(reg,plan,name,kind,args,result["evidence"])
                if self.ticket and kind=="read" and before!=self.ticket.observation:
                    self.ticket=None
            except (OSError,ValueError,KeyError,TypeError):
                pass

    def consume(self, reg, plan, index):
        ticket,self.ticket=self.ticket,None
        try:
            if ticket and ticket.matches(reg,plan,index):
                return ticket
        except (OSError,ValueError,KeyError,IndexError):
            pass
        return None

    def summary(self):
        return dict(reads=self.reads, effects=self.effects, failures=self.failures)
