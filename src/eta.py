# Own implementation of the PC-90254 objective (Foldy-Lax multipole, sound-hard cylinders), from the stated formulas.
import numpy as np
from scipy.special import hankel1, h1vp, jvp
from scipy.linalg import lu_factor, lu_solve
def tdiag(k, r, M):
    n = np.arange(-M, M + 1)
    return -jvp(n, k * r, 1) / h1vp(n, k * r, 1)
def eta(coords, inst, M=None, angles=None):
    M = M or inst["multipole_order_M"]; R0, a = inst["R_0"], inst["a"]
    ang = np.asarray(inst["incident_angles_rad"] if angles is None else angles, float)
    C = np.vstack([[0.0, 0.0], np.asarray(coords, float)]); J = len(C); O = 2 * M + 1
    n = np.arange(-M, M + 1); nu = np.arange(-2 * M, 2 * M + 1); idx = (n[None, :] - n[:, None]) + 2 * M
    dx = C[:, None, 0] - C[None, :, 0]; dy = C[:, None, 1] - C[None, :, 1]
    dist = np.hypot(dx, dy); phi = np.arctan2(dy, dx)
    tot = 0.0
    for k in inst["wavenumbers"]:
        T = np.vstack([tdiag(k, R0, M)] + [tdiag(k, a, M)] * (J - 1))
        s = np.sqrt(np.abs(T))
        A = np.zeros((J, O, J, O), complex)
        for j in range(J):
            for l in range(J):
                if j == l: continue
                h = hankel1(nu, k * dist[j, l]) * np.exp(1j * nu * phi[j, l])
                A[j, :, l, :] = -(T[j] / s[j])[:, None] * h[idx] * s[l][None, :]
        A = A.reshape(J * O, J * O) + np.eye(J * O)
        dh = np.stack([np.cos(ang), np.sin(ang)])
        B = ((T / s)[:, :, None] * np.exp(1j * k * (C @ dh))[:, None, :] * ((1j) ** n * np.exp(-1j * np.outer(n, ang)).T).T[None]).reshape(J * O, -1)
        X = (s.reshape(-1)[:, None]) * lu_solve(lu_factor(A), B)
        rmax = np.max(np.hypot(C[:, 0], C[:, 1]))
        nq = max(256, int(2 ** np.ceil(np.log2(max(64, 16 * (k * rmax + M + 4))))))
        th = np.linspace(0, 2 * np.pi, nq, endpoint=False)
        pm = ((-1j) ** n)[:, None] * np.exp(1j * np.outer(n, th))
        sp = np.exp(-1j * k * (C[:, :1] * np.cos(th) + C[:, 1:] * np.sin(th)))
        far = np.einsum("joa,ot,jt->at", X.reshape(J, O, -1), pm, sp)
        sig = (2 * np.pi / nq) * (2 / (np.pi * k)) * np.sum(np.abs(far) ** 2, axis=1)
        bare = (4 / k) * np.sum(np.abs(tdiag(k, R0, M)) ** 2)
        tot += np.sum(sig) / bare
    return tot / (len(inst["wavenumbers"]) * len(ang))
if __name__ == "__main__":
    import json, sys
    inst = {i["id"]: i for i in json.load(open(sys.argv[1]))["instances"]}
    sub = json.load(open(sys.argv[2]))
    for iid, s in sub["solutions"].items():
        i = inst[iid]
        e = eta(s["coordinates"], i); e2 = eta(s["coordinates"], i, M=i["multipole_order_M"] + 2)
        e16 = eta(s["coordinates"], i, angles=np.linspace(0, 2 * np.pi, 16, endpoint=False))
        print(i["id"], "eta %.10f" % e, "record %.10f" % i["record_eta"], "M+2 rel %.1e" % (abs(e2 - e) / e2), "eta16 %.6f" % e16)
