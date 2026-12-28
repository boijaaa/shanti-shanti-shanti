"""Final synthetic experiment: bounded retained information and structure.

The externally supplied input unit is a three-rule chapter. All encoders see
the same chapter. Only persistent serialized payload bytes are budgeted;
immutable algorithm code, common task header, and current chapter are excluded.
No human/LLM cognitive measurement or automatic natural-language extraction.
"""
from dataclasses import dataclass
import hashlib
from itertools import combinations
import numpy as np

N_MODULES=32
N_TARGET=24
RAW_BYTES=12
COMPACT_BYTES=2
MODULE_BYTES=4
DICT_BYTES=8
AND=0
OR=1
ASSIGNMENTS=np.array([[(i>>j)&1 for j in range(4)] for i in range(16)],dtype=np.int8)
FLIPS=np.array([[i^(1<<j) for j in range(4)] for i in range(16)])
REDUNDANCY=("high","medium","low")
BUDGETS=(24,48,96,192)
POLICIES=("raw_random","raw_recent","raw_relevant","compact_random","compact_recent",
          "compact_relevant","flattened_compact","packed_module","packed_blind","abstract_module","abstract_blind","flattened_abstract")
# Raw full is outside budget; codec selection may choose only budgeted methods.

@dataclass(frozen=True)
class Rule:
    module:int
    gate:int  # 0,1,2 maps to nodes 4,5,6
    left:int
    right:int
    op:int

    def __post_init__(self):
        if not (0<=self.module<32 and 0<=self.gate<3 and
                0<=self.left<self.right<4+self.gate and self.op in (AND,OR)):
            raise ValueError("invalid DAG rule")

def raw(rule,target,filler):
    if len(filler)!=6:raise ValueError("expected 6 style bytes")
    return bytes([rule.module,rule.gate,rule.left,rule.right,rule.op,int(target)])+filler

def unraw(b):
    if len(b)!=RAW_BYTES:raise ValueError("raw length")
    return Rule(*b[:5])

def pack_rule(r):
    n=r.module | r.gate<<5 | r.left<<7 | r.right<<10 | r.op<<13
    return n.to_bytes(2,"little")

def unpack_rule(b):
    if len(b)!=2:raise ValueError("compact length")
    n=int.from_bytes(b,"little")
    if n>>14:raise ValueError("reserved bits")
    return Rule(n&31,(n>>5)&3,(n>>7)&7,(n>>10)&7,(n>>13)&1)

def signature(rules):
    """Exact three-gate motif, including two operands and connective per gate."""
    rs=sorted(rules,key=lambda r:r.gate)
    if len(rs)!=3 or [r.gate for r in rs]!=[0,1,2] or len(set(r.module for r in rs))!=1:
        raise ValueError("incomplete chapter")
    v=0
    for r in rs:
        v|=(r.left | r.right<<3 | r.op<<6)<<(r.gate*7)
    return v.to_bytes(3,"little")

def expand(module,sig):
    n=int.from_bytes(sig,"little")
    if n>>21:raise ValueError("reserved bits")
    return tuple(Rule(module,g,(n>>(7*g))&7,(n>>(7*g+3))&7,(n>>(7*g+6))&1) for g in range(3))

def flatten(r):
    """Control intervention: conflate conjunction with disjunction."""
    return Rule(r.module,r.gate,r.left,r.right,OR)

def infer(rules):
    """Three-valued logic: -1 unknown, 0 false, 1 true. Missing != false."""
    vals=np.full((7,16),-1,dtype=np.int8)
    vals[:4]=ASSIGNMENTS.T
    for g in range(3):
        r=rules.get(g)
        if r is None:continue
        a=vals[r.left];b=vals[r.right]
        if r.op==AND:
            vals[4+g]=np.where((a==0)|(b==0),0,np.where((a==1)&(b==1),1,-1))
        else:
            vals[4+g]=np.where((a==1)|(b==1),1,np.where((a==0)&(b==0),0,-1))
    return vals[6]

def motif(rng):
    l0,r0=sorted(rng.choice(4,2,replace=False))
    l1,r1=sorted(rng.choice(5,2,replace=False))
    # Canonical local slot schema supplied to all codecs; not learned isomorphism.
    op=rng.integers(0,2,3)
    rs=(Rule(0,0,int(l0),int(r0),int(op[0])),
        Rule(0,1,int(l1),int(r1),int(op[1])),
        Rule(0,2,4,5,int(op[2])))
    return signature(rs)

@dataclass(frozen=True)
class Case:
    seed:int
    family:str
    chapters:tuple
    target_modules:tuple
    truth:dict

def make_case(seed,family):
    if family not in REDUNDANCY:raise ValueError("unknown family")
    rng=np.random.default_rng(seed)
    num={"high":3,"medium":8,"low":32}[family]
    patterns=[]
    while len(patterns)<num:
        sig=motif(rng)
        if sig not in patterns:patterns.append(sig)
    # Allocate patterns to modules; high/medium have repeated motifs, low all unique.
    assignments=np.resize(np.arange(num),N_MODULES)
    rng.shuffle(assignments)
    order=rng.permutation(N_MODULES)
    target=tuple(sorted(map(int,rng.choice(N_MODULES,N_TARGET,replace=False))))
    targetset=set(target)
    truth={};chapters=[]
    for m in order:
        m=int(m)
        rules=expand(m,patterns[int(assignments[m])])
        truth[m]={r.gate:r for r in rules}
        # Arbitrary nuisance tokens, never used by true inference.
        chapter=tuple(raw(r,m in targetset,rng.bytes(6)) for r in rules)
        chapters.append(chapter)
    return Case(seed,family,tuple(chapters),target,truth)

def key_for(rule,seed):
    # Stable content-independent selection by module/gate identifier.
    return hashlib.blake2b(bytes([rule.module,rule.gate])+int(seed).to_bytes(8,"little"),
                           digest_size=8).digest()

def record_memory(case,budget,policy):
    is_raw=policy.startswith("raw_")
    size=RAW_BYTES if is_raw else COMPACT_BYTES
    retain=[]
    for chapter in case.chapters:
        for b in chapter:
            relevant=bool(b[5])
            if policy in ("raw_relevant","compact_relevant","flattened_compact") and not relevant:continue
            r=unraw(b)
            if policy=="flattened_compact":r=flatten(r)
            mem=b if is_raw else pack_rule(r)
            retain.append(mem)
            if policy.endswith("random"):
                getter=unraw if is_raw else unpack_rule
                retain.sort(key=lambda v:key_for(getter(v),case.seed))
                retain=retain[:budget//size]
            elif len(retain)*size>budget:
                retain.pop(0)
    blob=b"".join(retain)
    if len(blob)>budget:raise AssertionError("budget")
    getter=unraw if is_raw else unpack_rule
    return blob,[getter(blob[i:i+size]) for i in range(0,len(blob),size)]

def _entry_decode(blob):
    """Literal entry: 1-byte module tag + 3-byte motif.
    Template entry: 1-byte tag + 3-byte motif + 4-byte membership bitmask.
    Entries are serialized in oldest-to-newest touch order (no hidden timestamps).
    """
    out=[];i=0
    while i<len(blob):
        tag=blob[i];sig=blob[i+1:i+4]
        if tag<32:
            out.append((sig,1<<tag,False));i+=MODULE_BYTES
        elif tag==128:
            mask=int.from_bytes(blob[i+4:i+8],"little")
            if mask==0:raise ValueError("empty template")
            out.append((sig,mask,True));i+=DICT_BYTES
        else:raise ValueError("invalid tag")
    if i!=len(blob):raise ValueError("truncated state")
    return out

def _entry_encode(entries):
    out=bytearray()
    for sig,mask,is_dict in entries:
        if len(sig)!=3:raise ValueError("motif")
        if is_dict:
            out.extend(bytes([128])+sig+mask.to_bytes(4,"little"))
        else:
            if mask.bit_count()!=1:raise ValueError("literal mask")
            out.extend(bytes([mask.bit_length()-1])+sig)
    return bytes(out)

def chapter_memory(case,budget,policy):
    blob=b""
    for chapter in case.chapters:
        if policy not in ("packed_blind","abstract_blind") and not chapter[0][5]:continue
        rs=[unraw(b) for b in chapter]
        if policy=="flattened_abstract":rs=[flatten(r) for r in rs]
        m=rs[0].module;sig=signature(rs)
        entries=_entry_decode(blob)
        if policy in ("packed_module","packed_blind"):
            entries.append((sig,1<<m,False))
        else:
            same=[i for i,e in enumerate(entries) if e[0]==sig]
            template=next((i for i in same if entries[i][2]),None)
            if template is not None or len(same)>=2:
                # Form an exact shared schema only after observing repetitions.
                # 3 literals cost 12 B; 1 template representing them costs 8 B.
                mask=1<<m
                for i in same:mask|=entries[i][1]
                entries=[e for i,e in enumerate(entries) if i not in same]
                entries.append((sig,mask,True))
            else:
                entries.append((sig,1<<m,False))
        blob=_entry_encode(entries)
        while len(blob)>budget and entries:
            entries.pop(0);blob=_entry_encode(entries)
        if len(blob)>budget:raise AssertionError("budget")
    rules=[]
    for sig,mask,_ in _entry_decode(blob):
        for m in range(N_MODULES):
            if mask&(1<<m):rules.extend(expand(m,sig))
    return blob,rules

def encode(case,budget,policy):
    if policy=="raw_full":
        blob=b"".join(b for ch in case.chapters for b in ch)
        rs=[unraw(blob[i:i+RAW_BYTES]) for i in range(0,len(blob),RAW_BYTES)]
    elif policy in ("packed_module","packed_blind","abstract_module","abstract_blind","flattened_abstract"):
        blob,rs=chapter_memory(case,budget,policy)
    elif policy in POLICIES:
        blob,rs=record_memory(case,budget,policy)
    else:raise ValueError("unknown policy")
    return blob,rs

def true_outputs(case):
    return np.stack([infer(case.truth[m]) for m in case.target_modules])

def metrics(case,blob,retained,truth_outputs=None):
    index={(r.module,r.gate):r for r in retained}
    known=correct=wrong=topology=0
    for m in case.target_modules:
        for g,r in case.truth[m].items():
            q=index.get((m,g))
            if q is not None:
                known+=1
                if (q.left,q.right)==(r.left,r.right):topology+=1
                if q==r:correct+=1
                else:wrong+=1
    y=true_outputs(case) if truth_outputs is None else truth_outputs
    pred=np.stack([infer({g:index[m,g] for g in range(3) if (m,g) in index})
                   for m in case.target_modules])
    target=1-y # Desired output is explicitly supplied in the query.
    actual_choices=y[:,FLIPS]==target[:,:,None]
    pred_values=pred[:,FLIPS]
    valid=pred_values==target[:,:,None]
    # Choose a known candidate if available, else explicit none if all known,
    # else abstain. Any equally valid single-bit intervention gets credit.
    chosen=np.where(valid.any(-1),valid.argmax(-1),np.where((pred_values<0).any(-1),-2,-1))
    any_actual=actual_choices.any(-1)
    chosen_true=np.take_along_axis(actual_choices,np.maximum(chosen,0)[...,None],axis=2)[...,0]
    success=((chosen>=0)&chosen_true)|((chosen==-1)&~any_actual)
    total=N_TARGET*3
    return {"bytes":len(blob),"rule_recall":correct/total,"rule_wrong":wrong/total,
            "rule_missing":(total-known)/total,"topology_recall":topology/total,
            "rule_fidelity_given_known":correct/max(known,1),
            "output_accuracy":float((pred==y).mean()),"output_abstain":float((pred<0).mean()),
            "intervention_success":float(success.mean()),
            "feasible_success":float(success[any_actual].mean()) if any_actual.any() else None,
            "none_accuracy":float(success[~any_actual].mean()) if (~any_actual).any() else None,
            "intervention_abstain":float((chosen==-2).mean()),
            "wrong_confident":float((~success&(chosen!=-2)).mean())}

def evaluate_case(case,budgets=BUDGETS):
    from types import SimpleNamespace
    rows=[];y=true_outputs(case)
    stream=SimpleNamespace(seed=case.seed,chapters=case.chapters)
    blob,rs=encode(stream,0,"raw_full")
    full=metrics(case,blob,rs,y)
    for budget in budgets:
        rows.append(dict(seed=case.seed,family=case.family,budget=budget,policy="raw_full",**full))
        for p in POLICIES:
            blob,rs=encode(stream,budget,p)
            rows.append(dict(seed=case.seed,family=case.family,budget=budget,policy=p,
                             **metrics(case,blob,rs,y)))
    return rows

def noninjective_pair(seed,omit):
    """Same observed input for incompatible latent answers when connective omitted."""
    rng=np.random.default_rng(seed)
    a,b,c,d=map(int,rng.permutation(4))
    def build(op):
        # Gate0 distinguishes AND/OR; gate1 true; gate2 requires both.
        l,r=sorted((a,b));u,v=sorted((c,d))
        return (Rule(0,0,l,r,op),Rule(0,1,u,v,OR),Rule(0,2,4,5,AND))
    # Query with exactly one true operand for gate0 and gate1 true.
    assignment=(1<<a)|(1<<c)
    data=[]
    for op in (AND,OR):
        rs=build(op);sig=signature(rs)
        observed=bytes([rs[0].left,rs[0].right,255,rs[1].left,rs[1].right,OR,4,5,AND]) if omit else sig
        true=int(infer({r.gate:r for r in rs})[assignment])
        # Deterministic decoder defaults to OR if connective missing.
        reconstructed=build(OR) if omit else expand(0,observed)
        answer=int(infer({r.gate:r for r in reconstructed})[assignment])
        data.append((observed,assignment,true,answer))
    return data
