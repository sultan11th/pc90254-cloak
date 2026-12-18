# Probe: multi-start SLSQP over D4 orbit structures for one PC-90254 tier.
import numpy as np, json, sys, itertools, time
from scipy.optimize import minimize
from multiprocessing import Pool
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from eta import eta
def expand(u, spec):
    n8, nax, ndg = spec; P = []
    for i in range(n8):
        r, f = u[i], u[n8 + i]; x, y = r * np.cos(f), r * np.sin(f)
        P += [(x, y), (y, x), (-x, y), (-y, x), (x, -y), (y, -x), (-x, -y), (-y, -x)]
    o = 2 * n8
    for r in u[o:o + nax]: P += [(r, 0), (-r, 0), (0, r), (0, -r)]
    for r in u[o + nax:o + nax + ndg]:
        s = r / np.sqrt(2); P += [(s, s), (-s, s), (s, -s), (-s, -s)]
    return np.array(P, float)
def specs(N):
    return [(a, b, c) for a in range(N // 8 + 1) for b in range(N // 4 + 1) for c in range(N // 4 + 1) if 8 * a + 4 * b + 4 * c == N]
BIAS = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
def run(args):
    inst, spec, seed = args
    rng = np.random.default_rng(seed); n8, nax, ndg = spec
    Ri, Ro, dm = inst["R_in"], inst["R_out"], inst["d_min"]
    iu = np.triu_indices(inst["N"], 1)
    for _ in range(200000):
        if BIAS:
            rad = lambda m: np.minimum(Ro, Ri + rng.exponential(BIAS, m))
        else:
            rad = lambda m: rng.uniform(Ri, Ro, m)
        u0 = np.concatenate([rad(n8), rng.uniform(0.0, np.pi / 4, n8), rad(nax + ndg)])
        P = expand(u0, spec)
        if np.sum((P[:, None] - P[None]) ** 2, -1)[iu].min() >= dm ** 2: break
    else:
        return spec, seed, 9.0, False, u0.tolist(), 0.0
    bnds = [(Ri, Ro)] * n8 + [(0, np.pi / 4)] * n8 + [(Ri, Ro)] * (nax + ndg)
    iu = np.triu_indices(inst["N"], 1)
    def sep(u):
        P = expand(u, spec); D = P[:, None, :] - P[None, :, :]
        return (np.sum(D ** 2, -1))[iu] - dm ** 2
    def f(u):
        P = expand(u, spec); D = np.sum((P[:, None] - P[None]) ** 2, -1)[iu]
        if D.min() < 1e-8: return 10.0
        try: return eta(P, inst)
        except ValueError: return 10.0
    t = time.time()
    u = u0
    for it in range(4):
        r = minimize(f, u, method="SLSQP", bounds=bnds,
                     constraints=[{"type": "ineq", "fun": sep}], options={"maxiter": 300, "ftol": 1e-13})
        if sep(r.x).min() >= -1e-10 and f(r.x) <= f(u) + 1e-15: u = r.x
        else: break
        if r.nit < 5: break
    ok = sep(u).min() >= -1e-10
    return spec, seed, float(eta(expand(u, spec), inst)), bool(ok), u.tolist(), time.time() - t
if __name__ == "__main__":
    insts = {i["id"]: i for i in json.load(open(sys.argv[1]))["instances"]}
    inst = insts[sys.argv[2]]; nper, w, out = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    jobs = [(inst, sp, int(sys.argv[6]) + 1000 * k + i) for k, sp in enumerate(specs(inst["N"])) for i in range(nper)]
    print("specs", specs(inst["N"]), "jobs", len(jobs), "record", inst["record_eta"], flush=True)
    with Pool(w) as p, open(out, "w") as f:
        for res in p.imap_unordered(run, jobs):
            f.write(json.dumps(res) + "\n"); f.flush()
            if res[3] and res[2] < inst["record_eta"]: print("BEATS", res[0], res[1], "%.10f" % res[2], flush=True)
