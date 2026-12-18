# Optimiser for PC-90254: SLSQP over D4 orbit parameters with strict feasibility margins.
# Same orbit parametrisation as probe.py. Every constraint carries a margin MARG (default 1e-10), so the final
# layout is strictly inside R_in <= |x| <= R_out and pair distance >= d_min.
#
# Usage:
#   search: python3 -I src/opt.py search INSTANCES TIER_ID SPEC RESTARTS WORKERS OUT.jsonl SEED0 [RADIUS_BIAS]
#           SPEC is n8,nax,ndg (for example 4,0,1) or "all".
#   polish: python3 -I src/opt.py polish INSTANCES TIER_ID IN.json OUT.jsonl
#           IN.json is a list of {"spec": [..], "u": [..]} starting points.
import os, sys, json, time
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eta_fast import eta

MARG = 1e-10      # margin that the final layout must keep on every constraint
MARG_OPT = 4e-10  # larger margin used inside SLSQP, so small constraint violations at convergence stay feasible


def expand(u, spec):
    n8, nax, ndg = spec
    P = []
    for i in range(n8):
        r, f = u[i], u[n8 + i]
        x, y = r * np.cos(f), r * np.sin(f)
        P += [(x, y), (y, x), (-x, y), (-y, x), (x, -y), (y, -x), (-x, -y), (-y, -x)]
    o = 2 * n8
    for r in u[o:o + nax]:
        P += [(r, 0.0), (-r, 0.0), (0.0, r), (0.0, -r)]
    for r in u[o + nax:o + nax + ndg]:
        s = r / np.sqrt(2.0)
        P += [(s, s), (-s, s), (s, -s), (-s, -s)]
    return np.array(P, float)


def specs(N):
    return [(a, b, c) for a in range(N // 8 + 1) for b in range(N // 4 + 1) for c in range(N // 4 + 1)
            if 8 * a + 4 * b + 4 * c == N]


def feasible(inst, spec, u):
    P = expand(u, spec)
    r = np.hypot(P[:, 0], P[:, 1])
    iu = np.triu_indices(inst["N"], 1)
    d = np.sqrt(np.sum((P[:, None] - P[None]) ** 2, -1))[iu]
    return (r.min() >= inst["R_in"] + MARG and r.max() <= inst["R_out"] - MARG and d.min() >= inst["d_min"] + MARG)


def problem(inst, spec):
    n8, nax, ndg = spec
    Ri, Ro, dm = inst["R_in"] + MARG_OPT, inst["R_out"] - MARG_OPT, inst["d_min"] + MARG_OPT
    iu = np.triu_indices(inst["N"], 1)
    bnds = [(Ri, Ro)] * n8 + [(0.0, np.pi / 4)] * n8 + [(Ri, Ro)] * (nax + ndg)

    def sep(u):
        P = expand(u, spec)
        return np.sum((P[:, None] - P[None]) ** 2, -1)[iu] - dm ** 2

    def f(u):
        P = expand(u, spec)
        if np.sum((P[:, None] - P[None]) ** 2, -1)[iu].min() < 1e-8:
            return 10.0
        try:
            return eta(P, inst)
        except (ValueError, np.linalg.LinAlgError):
            return 10.0
    return bnds, sep, f


def repair(inst, spec, u0, iters=20):
    """Small move from u0 to a point that keeps every constraint with margin MARG_OPT.
    Minimum-norm Gauss-Newton steps on the violated pair constraints (pseudo-inverse, since D4 copies of one
    pair give repeated rows), radii clipped to the margined bounds."""
    bnds, sep, _ = problem(inst, spec)
    lo = np.array([b[0] for b in bnds]); hi = np.array([b[1] for b in bnds])
    u = np.clip(np.asarray(u0, float), lo, hi)
    for _ in range(iters):
        g = sep(u)
        act = g < 1e-9
        if g.min() >= 0:
            break
        h = 1e-7
        Jm = np.array([(sep(u + h * e)[act] - sep(u - h * e)[act]) / (2 * h) for e in np.eye(len(u))]).T
        target = np.maximum(0.0, -g[act]) + 1e-10       # push violated rows a little past the margined limit
        du = np.linalg.pinv(Jm, rcond=1e-10) @ np.where(g[act] < 0, target, 0.0)
        u = np.clip(u + du, lo, hi)
    return u


def local(inst, spec, u0, rounds=6):
    bnds, sep, f = problem(inst, spec)
    lo = np.array([b[0] for b in bnds]); hi = np.array([b[1] for b in bnds])
    u = repair(inst, spec, u0)
    fu = f(u) if feasible(inst, spec, u) else np.inf
    for _ in range(rounds):
        r = minimize(f, u, method="SLSQP", bounds=bnds, constraints=[{"type": "ineq", "fun": sep}],
                     options={"maxiter": 400, "ftol": 1e-14, "eps": 1e-8})
        x = np.clip(r.x, lo, hi)
        if feasible(inst, spec, x) and f(x) < fu:
            u, fu = x, f(x)
        else:
            break
        if r.nit < 3:
            break
    return u, fu


def run_search(args):
    inst, spec, seed, bias = args
    rng = np.random.default_rng(seed)
    n8, nax, ndg = spec
    Ri, Ro, dm = inst["R_in"], inst["R_out"], inst["d_min"]
    iu = np.triu_indices(inst["N"], 1)
    for _ in range(200000):
        rad = (lambda m: np.minimum(Ro, Ri + rng.exponential(bias, m))) if bias else (lambda m: rng.uniform(Ri, Ro, m))
        u0 = np.concatenate([rad(n8), rng.uniform(0.0, np.pi / 4, n8), rad(nax + ndg)])
        P = expand(u0, spec)
        if np.sum((P[:, None] - P[None]) ** 2, -1)[iu].min() >= (dm + 1e-6) ** 2:
            break
    else:
        return list(spec), seed, None, u0.tolist(), 0.0
    t = time.time()
    u, fu = local(inst, spec, u0)
    return list(spec), seed, (None if not np.isfinite(fu) else float(fu)), u.tolist(), time.time() - t


def run_polish(args):
    inst, spec, u0 = args
    t = time.time()
    u, fu = local(inst, tuple(spec), u0, rounds=10)
    return list(spec), -1, (None if not np.isfinite(fu) else float(fu)), u.tolist(), time.time() - t


if __name__ == "__main__":
    from multiprocessing import Pool
    mode = sys.argv[1]
    insts = {i["id"]: i for i in json.load(open(sys.argv[2]))["instances"]}
    inst = insts[sys.argv[3]]
    if mode == "search":
        sp_arg, nper, w, out, seed0 = sys.argv[4], int(sys.argv[5]), int(sys.argv[6]), sys.argv[7], int(sys.argv[8])
        bias = float(sys.argv[9]) if len(sys.argv) > 9 else 0.0
        sps = specs(inst["N"]) if sp_arg == "all" else [tuple(int(v) for v in sp_arg.split(","))]
        jobs = [(inst, sp, seed0 + 1000 * k + i, bias) for k, sp in enumerate(sps) for i in range(nper)]
        fn = run_search
    else:
        starts = json.load(open(sys.argv[4]))
        out, w = sys.argv[5], min(2, len(starts))
        jobs = [(inst, s["spec"], s["u"]) for s in starts]
        fn = run_polish
    print("jobs", len(jobs), "record", inst["record_eta"], flush=True)
    best = np.inf
    with Pool(w) as p, open(out, "w") as fo:
        for res in p.imap_unordered(fn, jobs):
            fo.write(json.dumps(res) + "\n"); fo.flush()
            if res[2] is not None and res[2] < best:
                best = res[2]
                print("best", res[0], res[1], "%.10f" % res[2], "%.0fs" % res[4], flush=True)
