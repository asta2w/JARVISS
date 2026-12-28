"""M2 isolado. Nenhum acesso ao ambiente, ao modelo ou ao banco pessoal."""
from dataclasses import dataclass, field, replace
from itertools import combinations, product
from statistics import median

KINDS={"objective","subgoal","constraint","decision","hypothesis","confirmed",
       "uncertain","causal_dependency","resource","capability","evidence","expected"}


@dataclass(frozen=True)
class Fact:
    key: str
    kind: str
    value: str
    parents: tuple=()
    revision: int=0
    stale: bool=False


class World:
    """A lista é topológica. 'parents' significa dependência, não causalidade inferida."""
    def __init__(self, items, indexed=False):
        self.rows={}
        self.children={} if indexed else None
        for item in items:
            if item.kind not in KINDS or item.key in self.rows or any(k not in self.rows for k in item.parents):
                raise ValueError("Entidade ou dependência inválida")
            self.rows[item.key]=item
            if indexed:
                for parent in item.parents:
                    self.children.setdefault(parent,[]).append(item.key)

    def impacted(self,key):
        if key not in self.rows: raise KeyError(key)
        affected={key}
        if self.children is None:
            for row in self.rows.values():
                if any(parent in affected for parent in row.parents):
                    affected.add(row.key)
        else:
            stack=[key]
            while stack:
                for child in self.children.get(stack.pop(),()):
                    if child not in affected:
                        affected.add(child)
                        stack.append(child)
        return affected

    def revise(self,key,value):
        old=self.rows[key]
        if old.stale: raise ValueError("Primeiro reconcilie a versão pendente")
        if old.value==value: return []
        self.rows[key]=replace(old,value=value,revision=old.revision+1,stale=False)
        affected=self.impacted(key)-{key}
        for child in affected:
            self.rows[child]=replace(self.rows[child],stale=True,revision=self.rows[child].revision+1)
        return [k for k,row in self.rows.items() if row.stale]

    def confirm(self,key,value,revision):
        row=self.rows[key]
        if not row.stale or row.revision!=revision or any(self.rows[p].stale for p in row.parents):
            raise ValueError("Dependências pendentes ou versão vencida")
        self.rows[key]=replace(row,value=value,revision=revision+1,stale=False)


@dataclass(frozen=True)
class Trial:
    case: str
    version: str
    ok: bool
    independent: bool
    cost_ms: float
    evidence: str


@dataclass
class Capability:
    contract: str
    version: str
    dependencies: frozenset
    conditions: frozenset
    limits: tuple
    trials: list=field(default_factory=list)

    def describe(self,available):
        current=[t for t in self.trials if t.version==self.version]
        eligible=[t for t in current if t.independent and t.evidence]
        cases={t.case for t in eligible}
        missing=(self.dependencies|self.conditions)-set(available)
        return dict(available=not missing,missing=sorted(missing),executions=len(current),
                    distinct_cases=len(cases),failures=sum(not t.ok for t in current),
                    median_ms=median(t.cost_ms for t in current) if current else None,
                    supported=(not missing and len(cases)>=3 and len({t.evidence for t in eligible})>=3
                               and all(t.ok for t in current)))


def truth_tables():
    # Família de mecanismos binários sobre pares de três intervenções.
    for a,b in combinations(range(3),2):
        for rule in (1,6,7,8,9,14):
            yield tuple((rule >> (2*x[a]+x[b])) & 1 for x in INPUTS)


INPUTS=list(product((0,1),repeat=3))
HYPOTHESES=tuple(truth_tables())


def learn(environment,budget,order=None,prior=None):
    """O ambiente só é consultado após registrar a previsão da hipótese."""
    pool=list(HYPOTHESES)
    log=[]
    rejected=False
    for _ in range(budget):
        if len(pool)<2: break
        candidates=[i for i in range(8) if all(r[0]!=i for r in log)]
        def balance(i):
            return abs(2*sum(h[i] for h in pool)-len(pool))
        idx=min(candidates,key=balance) if order is None else order[len(log)]
        before=len(pool)
        predicted=(prior if prior in pool else pool[0])[idx]
        observed=environment(idx)
        log.append((idx,predicted,observed,before))
        if prior and prior[idx]!=observed: rejected=True
        pool=[h for h in pool if h[idx]==observed]
    choice=prior if prior in pool else pool[0] if len(pool)==1 else None
    return choice,log,rejected

def challenge(guess,history,probe,limit):
    """Falsificação fora da amostra de ajuste. Evitar repetir intervenções."""
    if guess is None: return None,[]
    past={r[0] for r in history}
    checks=[]
    # Priorizar entradas mais distantes das observadas.
    while len(checks)<limit and len(past)<len(INPUTS):
        i=max((k for k in range(len(INPUTS)) if k not in past),
              key=lambda k:min(((j^k).bit_count() for j in past),default=0))
        predicted=guess[i]
        actual=probe(i)
        checks.append((i,predicted,actual))
        if predicted!=actual: return None,checks
        past.add(i)
    return guess,checks


def effort(*,conflict=False,unverified=False,external_gap=False,alternative_supported=False):
    """Política experimental sobre sinais estruturados, sem classificação de frases."""
    if external_gap: return "research_if_authorized"
    if conflict and alternative_supported: return "independent_model"
    if conflict or unverified: return "verify"
    return "direct"
