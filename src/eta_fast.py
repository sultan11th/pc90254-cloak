# Vectorised version of eta.py (same formulas, same quadrature), used inside the optimiser for speed.
# verify.py uses eta.py, so every reported number comes from the original implementation.
import numpy as np
from scipy.special import hankel1, h1vp, jvp
from scipy.linalg import lu_factor, lu_solve


def tdiag(k, r, M):
    n = np.arange(-M, M + 1)
    return -jvp(n, k * r, 1) / h1vp(n, k * r, 1)


def eta(coords, inst, M=None, angles=None):
    M = M or inst["multipole_order_M"]
    R0, a = inst["R_0"], inst["a"]
    ang = np.asarray(inst["incident_angles_rad"] if angles is None else angles, float)
    C = np.vstack([[0.0, 0.0], np.asarray(coords, float)])
    J = len(C); O = 2 * M + 1
    n = np.arange(-M, M + 1); nu = np.arange(-2 * M, 2 * M + 1)
    idx = (n[None, :] - n[:, None]) + 2 * M          # idx[p, q] = m_q - n_p + 2M
    dx = C[:, None, 0] - C[None, :, 0]; dy = C[:, None, 1] - C[None, :, 1]
    dist = np.hypot(dx, dy); phi = np.arctan2(dy, dx)
    off = ~np.eye(J, dtype=bool)
    rmax = np.max(np.hypot(C[:, 0], C[:, 1]))
    dh = np.stack([np.cos(ang), np.sin(ang)])
    tot = 0.0
    for k in inst["wavenumbers"]:
        T = np.vstack([tdiag(k, R0, M)] + [tdiag(k, a, M)] * (J - 1))
        s = np.sqrt(np.abs(T))
        H = np.zeros((J, J, 4 * M + 1), complex)
        H[off] = hankel1(nu[None, :], k * dist[off][:, None]) * np.exp(1j * nu[None, :] * phi[off][:, None])
        # A[j, p, l, q] = -(T_j,p / s_j,p) * H[j, l, idx[p, q]] * s_l,q
        A = -(T / s)[:, None, :, None] * H[:, :, idx] * s[None, :, None, :]
        A = A.transpose(0, 2, 1, 3).reshape(J * O, J * O) + np.eye(J * O)
        Bm = ((T / s)[:, :, None] * np.exp(1j * k * (C @ dh))[:, None, :]
              * ((1j) ** n[:, None] * np.exp(-1j * np.outer(n, ang)))[None]).reshape(J * O, -1)
        X = s.reshape(-1)[:, None] * lu_solve(lu_factor(A), Bm)
        nq = max(256, int(2 ** np.ceil(np.log2(max(64, 16 * (k * rmax + M + 4))))))
        th = np.linspace(0, 2 * np.pi, nq, endpoint=False)
        pm = ((-1j) ** n)[:, None] * np.exp(1j * np.outer(n, th))
        sp = np.exp(-1j * k * (C[:, :1] * np.cos(th) + C[:, 1:] * np.sin(th)))
        far = np.einsum("joa,ot,jt->at", X.reshape(J, O, -1), pm, sp)
        sig = (2 * np.pi / nq) * (2 / (np.pi * k)) * np.sum(np.abs(far) ** 2, axis=1)
        bare = (4 / k) * np.sum(np.abs(tdiag(k, R0, M)) ** 2)
        tot += np.sum(sig) / bare
    return tot / (len(inst["wavenumbers"]) * len(ang))
