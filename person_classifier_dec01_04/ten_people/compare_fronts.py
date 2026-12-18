"""Cross-check unmodified NumPy response() and light3 from the local repository."""
from pathlib import Path
import sys, ast, math, json
import numpy as np
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/"RoboNose_Delta/classifier"))
from dataset import dataset,read_trial,ROOT,save
from responses import response
from evaluate_external import cases

def reference(rel,names,constants,ns):
    path=base.parents[1]/rel
    tree=ast.parse(path.read_text(encoding="utf-8-sig"))
    tree.body=[node for node in tree.body if (isinstance(node,ast.FunctionDef) and node.name in names)
        or (isinstance(node,ast.Assign) and getattr(node.targets[0],"id","") in constants)]
    exec(compile(tree,str(path),"exec"),ns)
    return ns
v5=reference("scripts/benchmark_baseline_v5.py",{"response"},{"DISPERSION_FLOOR"},{"np":np,"GAS_INDEX":4})
v3=reference("models_v3/smoothing.py",{"smooth"},{"KERNELS"},{"math":math})
_,signals=dataset("all")
signals.extend(read_trial(p)[0] for p,t,g in cases(ROOT.parent/"TEST_18_12") if g!="demo")
def raw(v):
    x=v.copy()
    x[:,4]=np.exp(x[:,4])
    return x
errors={}
for signal in signals:
    b,e,p=map(raw,signal)
    for k,a,mode in [("PSTD",np.median(p,0),"std_base"),("PMAD",np.median(p,0),"mad_base"),
                     ("MSTD",np.median(b,0),"std_base"),("V1M",np.median(b[-30:],0),"mixed"),
                     ("L3F36",np.median(b[-30:],0),"mixed"),("LOG",b[-30:].mean(0),"log_a023")]:
        x=v5["response"](e.T[None],b.T[None],a[None,:,None],mode)[0]
        if k=="L3F36":x=np.asarray([v3["smooth"](c,"light3") for c in x])
        errors[k]=max(errors.get(k,0),float(np.max(np.abs(x.T-response(k,signal)))))
assert max(errors.values())<1e-8 and len(signals)==159
print(len(signals),errors)
save("results/reference_check.json",dict(trials=len(signals),max_abs_error=errors,
     sources=["scripts/benchmark_baseline_v5.py:response","models_v3/smoothing.py:smooth"]))
