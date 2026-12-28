"""M2, casos fictícios isolados. O oráculo não é entregue ao algoritmo."""
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns
from itertools import permutations
import json
import platform
import random
import sys

from .world_lab import World, Fact, KINDS, HYPOTHESES, INPUTS, learn, challenge


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def world_case(rng,size,round_id):
    kinds=sorted(KINDS)
    edges=[[] if i<5 else rng.sample(range(i),rng.randint(1,3)) for i in range(size)]
    # Oráculo independente por recomputação integral de valores.
    def recompute(changed):
        values=[]
        for i,parents in enumerate(edges):
            values.append(digest([i,i==changed,[values[j] for j in parents]]))
        return values
    key=rng.randrange(size//2)
    gold={str(i) for i,(a,b) in enumerate(zip(recompute(None),recompute(key))) if a!=b}
    items=[Fact(str(i),kinds[i%len(kinds)],str(i),tuple(map(str,ps))) for i,ps in enumerate(edges)]
    row=dict(n=size,changed=key,edges=edges,gold=sorted(gold),suffix_extra=size-key-len(gold))
    for indexed in (bool(round_id%2),not bool(round_id%2)):
        start=perf_counter_ns()
        world=World(items,indexed)
        built=perf_counter_ns()
        answer=world.impacted(str(key))
        end=perf_counter_ns()
        queue=world.revise(str(key),"novo")
        row["indexed" if indexed else "flat"]=dict(build_ns=built-start,query_ns=end-built,
            exact=answer==gold and queue==sorted(gold-{str(key)},key=int))
    return row


def causal_case(rng,truth,order):
    permutation=rng.choice(list(permutations(range(3)))[1:])
    # Uma interface nova expõe papéis estáveis em posições diferentes.
    def physical(i):
        return INPUTS.index(tuple(INPUTS[i][j] for j in permutation))
    interface={physical(i):truth[i] for i in range(8)}
    def probe(i):
        return interface[physical(i)]
    hypothesis,trace,_=learn(probe,4)
    control,control_trace,_=learn(probe,4,order)
    # A pista vem de uma experiência anterior completa no layout canônico.
    previous,training,_=learn(truth.__getitem__,5)
    transfer,checks,_=learn(probe,2,prior=previous)
    blind=tuple(previous[physical(i)] for i in range(8))
    changed=rng.choice([t for t in HYPOTHESES if t!=truth])
    revised,events,rejected=learn(changed.__getitem__,5,prior=previous)
    # Uma lei ternária fica fora do espaço de hipóteses. Medir falsa confiança.
    # Casos reservados distam um bit da hipótese anterior, sem escolher
    # o bit pelo resultado da busca. Não pertencem à família treinada.
    flip=rng.randrange(8)
    unknown=tuple(v ^ int(i==flip) for i,v in enumerate(previous))
    assert unknown not in HYPOTHESES
    guess,unknown_log,_=learn(unknown.__getitem__,5,prior=previous)
    partial,partial_log=challenge(guess,unknown_log,unknown.__getitem__,1)
    checked,verification=challenge(guess,unknown_log,unknown.__getitem__,8)
    stable,stable_log=challenge(previous,training,probe,8)
    return dict(unknown=unknown,one_abstained=partial is None,one_trace=partial_log,
        checked_abstained=checked is None,verification=verification,stable_exact=stable==truth,
        stable_log=stable_log,table=truth,order=order,layout=permutation,active_trace=trace,random_trace=control_trace,
        active_exact=hypothesis==truth,random_exact=control==truth,training=training,
        transferred=transfer==truth,checks=checks,positional_exact=blind==truth,
        changed=changed,abandoned=rejected,changed_exact=revised==changed,change_trace=events,
        unseen_abstained=guess is None,unseen_trace=unknown_log)


def run(seed):
    rng=random.Random(seed)
    # Cenários de desenvolvimento não participam dos agregados reservados.
    development=[world_case(rng,12,i) for i in range(3)]
    worlds=[world_case(rng,n,i) for n in (32,128,512) for i in range(20)]
    causal=[causal_case(rng,truth,rng.sample(range(8),8)) for truth in HYPOTHESES for _ in range(4)]
    summary={field:sum(r[field] for r in causal) for field in
             ("active_exact","random_exact","transferred","positional_exact",
              "abandoned","changed_exact","unseen_abstained","one_abstained","checked_abstained","stable_exact")}
    for n in (32,128,512):
        group=[r for r in worlds if r["n"]==n]
        stats=dict(suffix_extra=sum(r["suffix_extra"] for r in group))
        for arm in ("flat","indexed"):
            rows=[r[arm] for r in group]
            stats[arm]={"exact":sum(r["exact"] for r in rows)}
            for field in ("build_ns","query_ns"):
                times=sorted(r[field] for r in rows)
                stats[arm][field]=[times[9],times[18]]
        summary[n]=stats
    hashes={f:sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()
            for f in ("m2_trials.py","world_lab.py")}
    return dict(seed=seed,mode="synthetic_no_llm",python=platform.python_version(),
        os=platform.system(),cpu="Ryzen 5 5500",files=hashes,summary=summary,
        development=development,worlds=worlds,causal=causal)


if __name__=="__main__":
    seed=int(sys.argv[1])
    data=run(seed)
    path=Path(__file__).resolve().parents[1]/"results"/f"world-{seed}.json"
    with path.open("x",encoding="utf8") as f: json.dump(data,f,separators=(",",":"))
    print(data["summary"])
