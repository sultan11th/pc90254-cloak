# Independent recheck of a PC-90254 submission with the screening-stage eta.py (written before the final stage).
# It recomputes every rule, checks D4 with all 8 group elements, and compares eta(M) and eta(M+2) with verify.py's output.
# usage: python3 -I src/recheck.py ETA_DIR INSTANCES.json SUBMISSION.json VERIFY_OUTPUT.txt
#   ETA_DIR is the folder that holds eta.py (src).
import sys, json, re, numpy as np
sys.path.insert(0, sys.argv[1])
from eta import eta
idoc = json.load(open(sys.argv[2])); I = {i["id"]: i for i in idoc["instances"]}; tol = idoc["tolerances"]
S = json.load(open(sys.argv[3]))
vo = open(sys.argv[4]).read()
print("benchmark_id", S["benchmark_id"] == idoc["benchmark_id"], "| tolerances", tol)
for k, sol in S["solutions"].items():
    inst = I[k]; P = np.array(sol["coordinates"], float); N = inst["N"]; M = inst["multipole_order_M"]
    r = np.hypot(*P.T); D = np.sqrt(((P[:, None] - P[None]) ** 2).sum(-1))[np.triu_indices(N, 1)]
    # D4: for each of the 8 group elements, every image must match some point
    G = [np.array(g, float) for g in ([[1,0],[0,1]], [[0,-1],[1,0]], [[-1,0],[0,-1]], [[0,1],[-1,0]],
                                      [[1,0],[0,-1]], [[-1,0],[0,1]], [[0,1],[1,0]], [[0,-1],[-1,0]])]
    d4 = max(np.sqrt((((P @ g.T)[:, None] - P[None]) ** 2).sum(-1)).min(1).max() for g in G)
    e = eta(P, inst); e2 = eta(P, inst, M=M + 2)
    e16 = eta(P, inst, angles=np.linspace(0, 2 * np.pi, 16, endpoint=False)); e90 = eta(P, inst, angles=[np.pi / 2])
    rep = float(sol["reported_eta"])
    m = re.search(r"\] %s.*?eta\(M=\d+\) = ([0-9.]+), eta\(M\+2\) = ([0-9.]+)" % k, vo, re.S)
    mac = (float(m.group(1)), float(m.group(2)))
    print(f"\n{k}: N {P.shape} (need {N})")
    print(f"  eta {e:.12f}  M+2 {e2:.12f}  rel {abs(e2-e)/e2:.3e} (<= {tol['multipole_convergence_rel_tol']})")
    print(f"  Mac verify_output: eta {mac[0]:.12f} M+2 {mac[1]:.12f}  rel diff {abs(mac[0]-e)/e:.1e}, {abs(mac[1]-e2)/e2:.1e}")
    print(f"  reported {rep!r} rel {abs(rep-e)/e:.1e} (<= {tol['reported_eta_rel_tol']})")
    print(f"  record {inst['record_eta']}  beats {e < inst['record_eta']}  margin {inst['record_eta']-e:.6e}")
    print(f"  eta16 {e16:.10f}  eta(pi/2) {e90:.10f}  baseline {inst['baseline_concentric_eta']:.6f}  both < min(1,base): {max(e16,e90) < min(1, inst['baseline_concentric_eta'])}")
    print(f"  r-Rin {r.min()-inst['R_in']:.3e}  Rout-r {inst['R_out']-r.max():.3e}  pair-dmin {D.min()-inst['d_min']:.3e}  d4 err {d4:.2e}")
missing = [i for i in I if i not in S["solutions"]]; print("\nmissing tiers:", missing)
