# Own checker for PC-90254 (acoustic-bandgap-cloak-v1). Applies every rule in CLAUDE.md and prints the margins.
# Usage: python3 -I src/verify.py INSTANCES.json SUBMISSION.json
# Exit status 0 only if every tier in the submission passes every rule.
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eta import eta

REFLECTIONS = {  # the four D4 mirror lines
    "x=0": np.array([[-1.0, 0.0], [0.0, 1.0]]),
    "y=0": np.array([[1.0, 0.0], [0.0, -1.0]]),
    "y=x": np.array([[0.0, 1.0], [1.0, 0.0]]),
    "y=-x": np.array([[0.0, -1.0], [-1.0, 0.0]]),
}


def d4_error(P):
    """Largest distance from a reflected point to its nearest original point, over the four mirrors."""
    worst = 0.0
    for R in REFLECTIONS.values():
        Q = P @ R.T
        D = np.sqrt(np.sum((Q[:, None, :] - P[None, :, :]) ** 2, -1))
        worst = max(worst, float(D.min(axis=1).max()))
    return worst


def check(inst, sol, tol):
    out, ok = [], True
    N, M = inst["N"], inst["multipole_order_M"]
    P = np.asarray(sol["coordinates"], float)
    rep = float(sol["reported_eta"])
    rec, base = inst["record_eta"], inst["baseline_concentric_eta"]

    def rule(name, passed, detail):
        nonlocal ok
        ok &= bool(passed)
        out.append(f"  {'PASS' if passed else 'FAIL'}  {name}: {detail}")

    rule("shape", P.shape == (N, 2) and np.all(np.isfinite(P)), f"{P.shape}, expected ({N}, 2), all finite")
    r = np.hypot(P[:, 0], P[:, 1])
    tg = tol["tol_geom"]
    rule("inner radius", r.min() >= inst["R_in"] - tg,
         f"min |x| = {r.min():.15f}, R_in = {inst['R_in']}, min |x| - R_in = {r.min() - inst['R_in']:.3e}")
    rule("outer radius", r.max() <= inst["R_out"] + tg,
         f"max |x| = {r.max():.15f}, R_out = {inst['R_out']}, R_out - max |x| = {inst['R_out'] - r.max():.3e}")
    iu = np.triu_indices(N, 1)
    dp = np.sqrt(np.sum((P[:, None] - P[None]) ** 2, -1))[iu]
    rule("pair distance", dp.min() >= inst["d_min"] - tg,
         f"min pair = {dp.min():.15f}, d_min = {inst['d_min']}, min pair - d_min = {dp.min() - inst['d_min']:.3e}")
    e4 = d4_error(P)
    rule("D4 symmetry", e4 <= tol["tol_d4_symmetry"], f"largest mirror error = {e4:.3e} (limit {tol['tol_d4_symmetry']:.0e})")

    eM = eta(P, inst, M=M)
    eM2 = eta(P, inst, M=M + 2)
    eM4 = eta(P, inst, M=M + 4)
    conv = abs(eM2 - eM) / max(1e-15, abs(eM2))
    out.append(f"  info  eta(M={M}) = {eM:.12f}, eta(M+2) = {eM2:.12f}, eta(M+4) = {eM4:.12f}")
    out.append(f"  info  relative change M+2 to M+4 = {abs(eM4 - eM2) / eM4:.3e}")
    rule("multipole convergence", conv <= tol["multipole_convergence_rel_tol"],
         f"|eta(M+2) - eta(M)| / eta(M+2) = {conv:.3e} (limit {tol['multipole_convergence_rel_tol']:.0e})")
    rrel = abs(rep - eM) / max(1e-15, abs(eM))
    rule("reported eta", np.isfinite(rep) and rep >= 0 and rrel <= tol["reported_eta_rel_tol"],
         f"reported {rep:.10f}, relative difference {rrel:.3e} (limit {tol['reported_eta_rel_tol']:.0e})")
    rule("beats record", eM < rec, f"eta = {eM:.12f}, record = {rec:.10f}, margin = {rec - eM:.6e} ({100 * (rec - eM) / rec:.3f} %)")

    e16 = eta(P, inst, M=M, angles=np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False))
    lim16 = min(1.0, base)
    rule("eta_16 below min(1, baseline)", e16 < lim16,
         f"eta_16 = {e16:.10f}, baseline = {base:.10f}, margin = {lim16 - e16:.6e}")
    epi2 = eta(P, inst, M=M, angles=[0.5 * np.pi])
    limp = min(1.0, base)
    rule("eta(pi/2) below bare core and baseline", epi2 < limp,
         f"eta(pi/2) = {epi2:.10f}, margin = {limp - epi2:.6e}")
    return ok, out, dict(eta=eM, eta_M2=eM2, eta_M4=eM4, conv=conv, eta16=e16, eta_pi2=epi2, d4=e4,
                         min_pair_minus_dmin=float(dp.min() - inst["d_min"]), rmin=float(r.min()), rmax=float(r.max()))


def main():
    idoc = json.load(open(sys.argv[1]))
    sdoc = json.load(open(sys.argv[2]))
    insts = {i["id"]: i for i in idoc["instances"]}
    tol = idoc["tolerances"]
    all_ok = sdoc.get("benchmark_id") == idoc["benchmark_id"]
    print(f"benchmark_id: {sdoc.get('benchmark_id')} ({'PASS' if all_ok else 'FAIL'})")
    for iid, sol in sdoc["solutions"].items():
        inst = insts[iid]
        ok, lines, _ = check(inst, sol, tol)
        all_ok &= ok
        print(f"\n[{inst['tier']}] {iid}: {'ALL RULES PASS' if ok else 'FAILED'}")
        print("\n".join(lines))
    missing = [i for i in insts if i not in sdoc["solutions"]]
    if missing:
        print("\ntiers not in the submission:", ", ".join(missing))
    print("\nOVERALL:", "PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
