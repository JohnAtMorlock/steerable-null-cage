#!/usr/bin/env python3
"""12-panel hot-spot (peak |B| focus) equivalent of fig14.
Same four-wall cage, same exact square-spiral Biot-Savart model (bore_sweep.coil_B_per_NI), same
method-of-images backing, same per-coil cap |NI_i| <= 179.88 A-t.

Objective: maximise the field magnitude |B| at r0 = (+0.20 L, 0, +0.125 L).
|B(r0)|^2 = NI^T M NI is convex, so its maximum over the box |NI_i| <= NI_MAX lies at a vertex
NI_i = +/- NI_MAX: every coil at the cap, each with the polarity that reinforces the field at r0
along the optimal field direction u:  NI_i = NI_MAX * sign(g_i . u)."""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bore_sweep import build, coil_B_per_NI, image_of, NI_MAX, P_COIL, OD0, D_YOKE, OUT

NG = 160

def coil_columns(coils, scale, backing, obs):
    cols = []
    for c, n in coils:
        B = coil_B_per_NI(obs, c, n, scale, 'square')
        if backing:
            B = B + coil_B_per_NI(obs, image_of(c, n), n, scale, 'square')
        cols.append(B)
    return np.stack(cols, axis=2)   # (M,3,N)

def _chunk(args):
    coils, scale, backing, obs = args
    return coil_columns(coils, scale, backing, obs)

def slice_columns(coils, scale, backing, L, ng=NG, nproc=8):
    g = np.linspace(-0.485*L, 0.485*L, ng)
    X, Z = np.meshgrid(g, g)
    obs = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    chunks = np.array_split(obs, nproc * 2)
    with Pool(nproc) as pool:
        Cs = pool.map(_chunk, [(coils, scale, backing, ch) for ch in chunks])
    return g, np.concatenate(Cs, axis=0)   # (ng*ng, 3, N)

def fib_sphere(n):
    i = np.arange(n) + 0.5
    z = 1 - 2*i/n
    r = np.sqrt(1 - z*z)
    phi = i * np.pi * (3 - np.sqrt(5))
    return np.stack([r*np.cos(phi), r*np.sin(phi), z], 1)

def optimise_direction(Gm, n_seed=4000, n_refine=6):
    """Gm: (3,N) response at r0. Maximise f(u) = NI_MAX * sum_i |g_i . u| = |B(r0)| for NI = NI_MAX sign(G^T u)."""
    U = fib_sphere(n_seed)
    U = np.vstack([U, np.eye(3), -np.eye(3)])
    f = NI_MAX * np.sum(np.abs(U @ Gm), axis=1)
    best = []
    for k in np.argsort(-f)[:12]:
        u = U[k].copy(); step = 0.05
        for _ in range(n_refine * 40):
            cand = u + step * np.random.default_rng(k).normal(size=(200, 3))
            cand /= np.linalg.norm(cand, axis=1)[:, None]
            fc = NI_MAX * np.sum(np.abs(cand @ Gm), axis=1)
            j = np.argmax(fc)
            if fc[j] > NI_MAX * np.sum(np.abs(u @ Gm)):
                u = cand[j]
            else:
                step *= 0.7
        best.append((NI_MAX * np.sum(np.abs(u @ Gm)), u))
    best.sort(key=lambda t: -t[0])
    u = best[0][1]
    ni = NI_MAX * np.sign(u @ Gm)
    ni[ni == 0] = NI_MAX
    B0 = Gm @ ni
    # self-consistency: optimal u is parallel to B0
    return ni, B0, u

def ring_points(r0, rad, n=24):
    th = np.linspace(0, 2*np.pi, n, endpoint=False)
    return np.stack([r0[0] + rad*np.cos(th), np.zeros(n), r0[2] + rad*np.sin(th)], 1)

def contrast_solution(Gm, Gring, u, lam):
    """minimise lam*mean_ring |B|^2 - u.B(r0)  s.t. |NI_i| <= NI_MAX (convex QP via L-BFGS-B)."""
    from scipy.optimize import minimize
    N = Gm.shape[1]
    A = Gring.transpose(0, 2, 1).reshape(-1, N)   # (3M, N)
    H = 2*lam * (A.T @ A) / (Gring.shape[0])
    c = Gm.T @ u
    scale = np.abs(H).max()
    f = lambda x: 0.5 * x @ H @ x - c @ x
    gfun = lambda x: H @ x - c
    res = minimize(f, NI_MAX*np.sign(c), jac=gfun, bounds=[(-NI_MAX, NI_MAX)]*N, method='L-BFGS-B',
                   options=dict(maxiter=5000, ftol=1e-15, gtol=1e-12*max(scale, 1)))
    return res.x
