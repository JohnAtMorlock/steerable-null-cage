
import numpy as np
from scipy.special import ellipk, ellipe
MU0 = 4e-7*np.pi

def loop_B(obs, center, a, normal):
    """B per 1 A of a circular loop radius a. obs (M,3)."""
    d = obs - np.asarray(center)
    if normal == 'z':
        rho = np.hypot(d[:,0], d[:,1]); zz = d[:,2]
        er = np.stack([d[:,0], d[:,1], np.zeros(len(d))],1)
    else:  # normal x: loop in y-z plane
        rho = np.hypot(d[:,1], d[:,2]); zz = d[:,0]
        er = np.stack([np.zeros(len(d)), d[:,1], d[:,2]],1)
    rho_s = np.where(rho < 1e-12, 1e-12, rho)
    er = er / rho_s[:,None]
    Q = (a+rho)**2 + zz**2
    m = 4*a*rho/Q
    K = ellipk(m); E = ellipe(m)
    den = (a-rho)**2 + zz**2
    sq = np.sqrt(Q)
    Bz = MU0/(2*np.pi*sq) * (K + (a*a - rho*rho - zz*zz)/den * E)
    Br = MU0/(2*np.pi*sq) * (zz/rho_s) * (-K + (a*a + rho*rho + zz*zz)/den * E)
    Br = np.where(rho < 1e-12, 0.0, Br)
    B = Br[:,None]*er
    ax = 2 if normal=='z' else 0
    B[:,ax] += Bz
    return B

def seg_B(obs, a, b):
    """B per 1 A of straight segments a->b (S,3). obs (M,3). Returns (M,3)."""
    a = np.asarray(a); b = np.asarray(b)
    Ra = obs[:, None, :] - a[None]
    Rb = obs[:, None, :] - b[None]
    L = b - a
    Lh = L / np.linalg.norm(L, axis=1)[:, None]
    na = np.linalg.norm(Ra, axis=2); nb = np.linalg.norm(Rb, axis=2)
    cross = np.cross(Lh[None], Ra)
    c2 = np.sum(cross**2, axis=2)
    c2 = np.where(c2 < 1e-24, 1e-24, c2)
    factor = np.sum(Lh[None]*Ra, axis=2)/na - np.sum(Lh[None]*Rb, axis=2)/nb
    return MU0/(4*np.pi) * np.sum(cross * (factor/c2)[:, :, None], axis=1)
