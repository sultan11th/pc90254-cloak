# Build results/submission.json from chosen orbit parameters, with eta from eta.py (the original implementation).
# Usage: python3 -I src/make_submission.py INSTANCES.json CHOSEN.json OUT.json
# CHOSEN.json: {"<instance id>": {"spec": [n8, nax, ndg], "u": [...]}, ...}
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eta import eta
from opt import expand

CREDIT = ("Y. Sultan Abylkairov | Astana IT University | "
          "https://scholar.google.com/citations?hl=en&user=ouH-a6UAAAAJ&view_op=list_works&sortby=pubdate | sultan11th")

insts = {i["id"]: i for i in json.load(open(sys.argv[1]))["instances"]}
chosen = json.load(open(sys.argv[2]))
sols = {}
for iid, c in chosen.items():
    inst = insts[iid]
    P = expand(np.asarray(c["u"], float), tuple(c["spec"]))
    e = float(eta(P, inst))
    if not e < inst["record_eta"]:
        print(f"{iid}: eta {e:.12f} does not beat the record {inst['record_eta']}, left out")
        continue
    r = np.hypot(P[:, 0], P[:, 1])
    iu = np.triu_indices(len(P), 1)
    d = np.sqrt(np.sum((P[:, None] - P[None]) ** 2, -1))[iu]
    sols[iid] = {"coordinates": P.tolist(), "reported_eta": e,
                 "metrics": {"min_radius": float(r.min()), "max_radius": float(r.max()), "min_pair_dist": float(d.min())}}
    print(f"{iid}: eta {e:.12f}, record {inst['record_eta']}, spec {c['spec']}")
doc = {"benchmark_id": "acoustic-bandgap-cloak-v1", "solver_name": "d4-orbit-slsqp-multistart",
       "attribution": CREDIT, "solutions": sols}
json.dump(doc, open(sys.argv[3], "w"), indent=1)
