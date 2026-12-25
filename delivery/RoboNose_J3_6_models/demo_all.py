"""Run every installed RoboNose model on synthetic inputs."""
from importlib import import_module
import json

for folder in ('robonose_j3_120', 'robonose_j3_55', 'robonose_align', 'robonose_motion', 'robonose_contrast', 'robonose_onset'):
    api=import_module(folder)
    api.verify()
    result=api.demo()
    if result["correct"]!=result["total"]:
        raise RuntimeError(api.MODEL)
    print(json.dumps({k:result[k] for k in ("model","mode","correct","total")}))
