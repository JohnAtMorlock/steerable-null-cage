#!/usr/bin/env python3
"""12-panel bore / coil-count / backing sweep for the 4-wall steerable-null cage.
Biot-Savart (elliptic-integral circular loops, 3 rings per planar spiral), method-of-images
soft-magnetic backing, per-coil peak-power-capped minimum-power FFP steering."""
import os, sys, json, time
import numpy as np
from scipy.optimize import lsq_linear
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loops import loop_B, seg_B, MU0

OUT = os.path.dirname(os.path.abspath(__file__))
t_start = time.time()

# ---------------- baseline coil (validated 6L 2 oz, 200 mm bore, 4x4 wall) ----------------
P0 = 0.050            # baseline pitch
OD0, DIN0 = 0.048, 0.0135
NTURNS = 60
R_DC = 1.235          # ohm @ 25 C
P_COIL = 11.1         # W per coil budget
I_RMS = np.sqrt(P_COIL / R_DC)
NI_MAX = NTURNS * I_RMS
R_OUT0, R_IN0 = OD0/2, DIN0/2
NRING = 3
NSEG = 96
D_YOKE = 0.002        # backing plane 2 mm behind coil midplane -> image 4 mm behind

def ring_radii(scale):
    # equal-turn bands of a uniform-pitch spiral: area-weighted mean radius per band
    edges = np.linspace(R_IN0*scale, R_OUT0*scale, NRING+1)
    return np.sqrt(0.5*(edges[:-1]**2 + edges[1:]**2))

def square_spiral_segments(center, normal, scale, n_turns=10, layers=6, n_per_side=24):
    """Square spiral, n_turns per layer, 'layers' identical layers; returns pts, dl per 1 A (x layers/turnweight)."""
    ro, ri = R_OUT0*scale, R_IN0*scale
    P, D = [], []
    total_turns = n_turns*layers
    for k in range(n_turns):
        h = ro - (k + 0.5) * (ro - ri) / n_turns   # half side
        corners = [(h, -h), (h, h), (-h, h), (-h, -h), (h, -h)]
        for (u0, v0), (u1, v1) in zip(corners[:-1], corners[1:]):
            s = (np.arange(n_per_side) + 0.5) / n_per_side
            u = u0 + (u1-u0)*s; v = v0 + (v1-v0)*s
            du = (u1-u0)/n_per_side; dv = (v1-v0)/n_per_side
            if normal == 'z':
                P.append(np.stack([u, v, np.zeros_like(u)], 1)); D.append(np.stack([np.full_like(u, du), np.full_like(u, dv), np.zeros_like(u)], 1))
            else:
                P.append(np.stack([np.zeros_like(u), u, v], 1)); D.append(np.stack([np.zeros_like(u), np.full_like(u, du), np.full_like(u, dv)], 1))
    P = np.vstack(P) + np.asarray(center); D = np.vstack(D) * (layers / 1.0) / 1.0
    # each layer carries 1 A -> NI = layers * n_turns; normalise to NI = 1 later
    return P, D, total_turns

def bs_segments(obs, pts, dl):
    out = np.zeros_like(obs)
    for k in range(0, len(obs), 2000):
        o = obs[k:k+2000]
        R = o[:, None, :] - pts[None, :, :]
        r3 = np.linalg.norm(R, axis=2)**3
        out[k:k+2000] = MU0/(4*np.pi) * np.sum(np.cross(dl[None], R)/r3[:, :, None], axis=1)
    return out

_SEG_CACHE = {}
def square_segments_unit(scale, center, normal):
    """Endpoints of the 40 straight sides of the 10-turn/layer square spiral (layers identical)."""
    key = round(scale, 12)
    if key not in _SEG_CACHE:
        P1, D1, tot = square_spiral_segments((0, 0, 0), 'z', scale, n_per_side=1)
        side = D1 / 6.0
        _SEG_CACHE[key] = (P1 - side/2, P1 + side/2, tot)
    a0, b0, tot = _SEG_CACHE[key]
    c = np.asarray(center, float)
    if normal == 'z':
        return a0 + c, b0 + c, tot
    # rotate z-normal spiral into x-normal: (u, v, 0) -> (0, u, v)
    rot = lambda q: np.stack([q[:, 2], q[:, 0], q[:, 1]], 1)
    return rot(a0) + c, rot(b0) + c, tot

def coil_B_per_NI(obs, center, normal, scale, model='square'):
    if model == 'rings':
        B = np.zeros_like(obs)
        for a in ring_radii(scale):
            B += loop_B(obs, center, a, normal) / NRING
        return B
    a, b, tot = square_segments_unit(scale, center, normal)
    return seg_B(obs, a, b) * 6.0 / tot   # 6 identical layers, tot = 60 turns

def image_of(center, normal):
    c = list(center)
    ax = 2 if normal == 'z' else 0
    s = np.sign(c[ax])
    c[ax] = c[ax] + s * 2 * D_YOKE
    return tuple(c)

def build(L, nside, backing, model='rings'):
    p = L / nside
    scale = p / P0
    coords = (np.arange(nside) - (nside-1)/2) * p
    coils = []
    for z in (-L/2, L/2):
        for x in coords:
            for y in coords:
                coils.append(((x, y, z), 'z'))
    for x in (-L/2, L/2):
        for z in coords:
            for y in coords:
                coils.append(((x, y, z), 'x'))
    def resp(obs):
        cols = []
        for c, n in coils:
            B = coil_B_per_NI(obs, c, n, scale, model)
            if backing:
                B = B + coil_B_per_NI(obs, image_of(c, n), n, scale, model)
            cols.append(B)
        return np.stack(cols, axis=2)   # (M,3,N)
    return coils, resp, p, scale

def steer(resp, L, ffp, h):
    x0, y0, z0 = ffp
    pts = np.array([[x0, y0, z0],
                    [x0+h, y0, z0], [x0-h, y0, z0],
                    [x0, y0+h, z0], [x0, y0-h, z0],
                    [x0, y0, z0+h], [x0, y0, z0-h]])
    R = resp(pts)                     # (7,3,N)
    N = R.shape[2]
    def comp(k, ax): return R[k, ax]
    def d(kp, km, ax): return (R[kp, ax] - R[km, ax]) / (2*h)
    rows, b, w = [], [], []
    # B = 0 at FFP (weight high)
    for ax in range(3):
        rows.append(comp(0, ax)); b.append(0.0); w.append(1.0)
    # gradient targets for unit G
    grad = [(d(6,5,2), +1.0),   # dBz/dz = +G   (z+ is k=5, z- is k=6)
            (d(1,2,0), -0.5),   # dBx/dx = -G/2
            (d(3,4,1), -0.5)]   # dBy/dy = -G/2
    for g, t in grad:
        rows.append(g); b.append(t); w.append(h)   # weight gradient rows by h -> equivalent field units
    off = [d(3,4,0), d(5,6,0), d(1,2,1), d(5,6,1), d(1,2,2), d(3,4,2)]
    for g in off:
        rows.append(g); b.append(0.0); w.append(h)
    A = np.array(rows); b = np.array(b); w = np.array(w)
    Aw = A * w[:, None]; bw = b * w
    # unit-G minimum-norm solution (Tikhonov tiny, for reference), then exact peak-capped minimum-power
    U, S, Vt = np.linalg.svd(Aw, full_matrices=False)
    lam = 1e-6 * S[0]
    ni_tik = Vt.T @ (S / (S**2 + lam**2) * (U.T @ bw))
    # bounded linear least squares: |NI_i| <= NI_MAX, minimise ||Aw NI - bw||
    res = lsq_linear(Aw, bw, bounds=(-NI_MAX, NI_MAX), tol=1e-14, max_iter=500)
    ni = res.x
    # achieved gradient (least-squares projection of achieved gradients onto the quadrupole pattern)
    g_ach = np.array([d(6,5,2) @ ni, d(1,2,0) @ ni, d(3,4,1) @ ni])
    G = np.dot(g_ach, [1.0, -0.5, -0.5]) / 1.5
    g_tik = np.array([d(6,5,2) @ ni_tik, d(1,2,0) @ ni_tik, d(3,4,1) @ ni_tik])
    G_tik_unit = np.dot(g_tik, [1.0, -0.5, -0.5]) / 1.5
    # scale Tikhonov unit solution to peak cap
    ni_tik_scaled = ni_tik * NI_MAX / np.abs(ni_tik).max()
    G_tik_peak = G_tik_unit * NI_MAX / np.abs(ni_tik).max()
    B0 = R[0] @ ni
    return dict(ni=ni, G=G, B0=B0, g_components=g_ach, ni_tik_scaled=ni_tik_scaled, G_tik_peak=G_tik_peak,
                cost=res.cost, status=res.status)

def validate_model():
    out = {}
    rng = np.random.default_rng(1)
    for L, nside in [(0.2, 4), (0.1, 16)]:
        p = L/nside; scale = p/P0
        # observation points in front of a coil at distances 0.05p .. 3p
        pts = []
        for _ in range(400):
            pts.append([rng.uniform(-1.5, 1.5)*p, rng.uniform(-1.5, 1.5)*p, -rng.uniform(0.05, 3.0)*p])
        pts = np.array(pts)
        Br = coil_B_per_NI(pts, (0, 0, 0), 'z', scale, 'rings')
        Bsq = coil_B_per_NI(pts, (0, 0, 0), 'z', scale, 'square')
        # 10-turn square spiral reference vs 3-ring model, magnitude-weighted error
        err = np.linalg.norm(Br - Bsq, axis=1) / np.linalg.norm(Bsq, axis=1)
        wavg = np.linalg.norm(Br - Bsq) / np.linalg.norm(Bsq)
        # on-axis comparison
        ax = np.array([[0, 0, -0.5*p], [0, 0, -1.0*p], [0, 0, -2.0*p]])
        onax = coil_B_per_NI(ax, (0,0,0), 'z', scale, 'rings')[:, 2] / coil_B_per_NI(ax, (0,0,0), 'z', scale, 'square')[:, 2] - 1
        out[f"L{int(L*1000)}_n{nside}"] = dict(median_rel_err=float(np.median(err)), p90_rel_err=float(np.percentile(err, 90)),
                                               norm_rel_err=float(wavg), onaxis_rel_err=[float(v) for v in onax])
    return out

def verify_image_sign():
    """Single coil at z=0; backing at z=+2 mm (outside, +z side); bore is z<0.
    Correct (same-polarity) image at z=+4 mm must INCREASE |Bn| on the bore side and
    drive tangential B toward zero at the backing plane. Wrong sign would decrease Bn."""
    scale = 1.0
    bore = np.array([[0, 0, -0.002], [0, 0, -0.010], [0, 0, -0.050], [0, 0, -0.100], [0.03, 0, -0.05]])
    Br = coil_B_per_NI(bore, (0, 0, 0), 'z', scale)
    Bi = coil_B_per_NI(bore, (0, 0, +2*D_YOKE), 'z', scale)
    gain_same = np.linalg.norm(Br + Bi, axis=1) / np.linalg.norm(Br, axis=1)
    gain_opp = np.linalg.norm(Br - Bi, axis=1) / np.linalg.norm(Br, axis=1)
    # tangential field at backing plane z = +2 mm, off axis
    pl = np.array([[0.010, 0, D_YOKE], [0.020, 0, D_YOKE], [0.030, 0, D_YOKE]])
    tr = coil_B_per_NI(pl, (0, 0, 0), 'z', scale)[:, 0]
    ti = coil_B_per_NI(pl, (0, 0, +2*D_YOKE), 'z', scale)[:, 0]
    return dict(bore_points_mm=(bore*1e3).tolist(),
                Bn_gain_same_polarity_image=[float(v) for v in gain_same],
                Bn_gain_opposite_polarity_image=[float(v) for v in gain_opp],
                tangential_B_ratio_with_same_image=[float(v) for v in (tr + ti)/tr],
                tangential_B_ratio_with_opposite_image=[float(v) for v in (tr - ti)/tr])

if __name__ == "__main__":
    print("NI_MAX", NI_MAX, "I_rms", I_RMS)
    v = validate_model(); print(json.dumps(v, indent=1))
    s = verify_image_sign(); print(json.dumps(s, indent=1))

def run_case(L, nside, backing, ngrid=160, verbose=True):
    coils, resp, p, scale = build(L, nside, backing)
    ffp = np.array([0.20*L, 0.0, 0.125*L])
    h = 0.01 * L
    st = steer(resp, L, ffp, h)
    ni = st['ni']
    g = np.linspace(-0.485*L, 0.485*L, ngrid)
    X, Z = np.meshgrid(g, g)
    obs = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    B = np.zeros_like(obs)
    for i, (c, n) in enumerate(coils):
        if abs(ni[i]) < 1e-9:
            continue
        Bi = coil_B_per_NI(obs, c, n, scale)
        if backing:
            Bi = Bi + coil_B_per_NI(obs, image_of(c, n), n, scale)
        B += ni[i] * Bi
    Bm = np.linalg.norm(B, axis=1).reshape(ngrid, ngrid) * 1e3  # mT
    # refined gradient at FFP from the slice itself (central difference, fine h)
    hh = 0.002 * L
    pts = np.array([ffp, ffp+[0,0,hh], ffp-[0,0,hh], ffp+[hh,0,0], ffp-[hh,0,0], ffp+[0,hh,0], ffp-[0,hh,0]])
    Bf = resp(pts) @ ni
    Gz = (Bf[1, 2] - Bf[2, 2]) / (2*hh)
    Gx = -(Bf[3, 0] - Bf[4, 0]) / (2*hh) * 2
    Gy = -(Bf[5, 1] - Bf[6, 1]) / (2*hh) * 2
    Bres = np.linalg.norm(Bf[0])
    P_i = P_COIL * (ni / NI_MAX)**2
    out = dict(L_mm=L*1e3, nside=nside, coils_per_wall=nside**2, total_coils=len(coils), backing=backing,
               pitch_mm=p*1e3, coil_od_mm=OD0*scale*1e3,
               ffp_mm=(ffp*1e3).tolist(),
               G_mT_per_m=float(Gz*1e3), G_components_mT_per_m=[float(Gx*1e3), float(Gy*1e3), float(Gz*1e3)],
               B_residual_at_ffp_uT=float(Bres*1e6),
               G_tikhonov_peakscaled_mT_per_m=float(st['G_tik_peak']*1e3),
               Bmax_slice_mT=float(Bm.max()),
               peak_coil_NI_At=float(np.abs(ni).max()), n_coils_at_cap=int(np.sum(np.abs(ni) > 0.999*NI_MAX)),
               P_peak_coil_W=float(P_i.max()), P_mean_per_coil_W=float(P_i.mean()),
               P_total_actual_W=float(P_i.sum()), P_budget_all_coils_W=float(P_COIL*len(coils)),
               heat_flux_cap_W_cm2=float(P_COIL / (p*100)**2),
               heat_flux_actual_peak_W_cm2=float(P_i.max() / (p*100)**2),
               NI=ni.tolist())
    if verbose:
        print({k: v for k, v in out.items() if k != 'NI'}, flush=True)
    return out, Bm, g, ni, coils

from scipy.optimize import linprog

def constraint_system(resp, ffp, h):
    x0, y0, z0 = ffp
    pts = np.array([[x0, y0, z0], [x0+h, y0, z0], [x0-h, y0, z0], [x0, y0+h, z0], [x0, y0-h, z0],
                    [x0, y0, z0+h], [x0, y0, z0-h]])
    R = resp(pts)
    def d(kp, km, ax): return (R[kp, ax] - R[km, ax]) / (2*h)
    rows = [R[0, 0], R[0, 1], R[0, 2], d(5, 6, 2), d(1, 2, 0), d(3, 4, 1),
            d(3, 4, 0), d(5, 6, 0), d(1, 2, 1), d(5, 6, 1), d(1, 2, 2), d(3, 4, 2)]
    A = np.array(rows)
    b = np.array([0, 0, 0, 1, -0.5, -0.5, 0, 0, 0, 0, 0, 0.])
    w = np.array([1, 1, 1] + [h]*9)     # gradient rows -> field-equivalent units
    return A, b, w, R

def steer_peak(resp, ffp, h):
    """Max quadrupole G s.t. |NI_i| <= NI_MAX, exact FFP + quadrupole-shape constraints.
    Equivalent LP: min t s.t. A u = b (unit G), |u_i| <= t; then NI = u * NI_MAX / t."""
    A, b, w, R = constraint_system(resp, ffp, h)
    N = A.shape[1]
    Aw = A * w[:, None]; bw = b * w
    # scale columns for conditioning
    c = np.zeros(N + 1); c[-1] = 1.0
    A_ub = np.vstack([np.hstack([np.eye(N), -np.ones((N, 1))]), np.hstack([-np.eye(N), -np.ones((N, 1))])])
    A_eq = np.hstack([Aw, np.zeros((Aw.shape[0], 1))])
    res = linprog(c, A_ub=A_ub, b_ub=np.zeros(2*N), A_eq=A_eq, b_eq=bw, bounds=[(None, None)]*N + [(0, None)], method='highs')
    assert res.success, res.message
    u = res.x[:N]; t = res.x[-1]
    # among (near-)optimal solutions prefer minimum total power: minimise ||u||^2 s.t. A u = b, |u_i| <= t*(1+1e-4)
    tt = t * (1 + 1e-4)
    # null-space parametrisation
    U, S, Vt = np.linalg.svd(Aw, full_matrices=True)
    rank = int(np.sum(S > 1e-12 * S[0]))
    u_p = np.linalg.lstsq(Aw, bw, rcond=1e-12)[0]
    Z = Vt[rank:].T
    from scipy.optimize import minimize
    def f(zv): v = u_p + Z @ zv; return v @ v, 2 * Z.T @ v
    m = minimize(lambda z: f(z)[0], np.zeros(Z.shape[1]), jac=lambda z: f(z)[1], method='SLSQP',
                 constraints=[dict(type='ineq', fun=lambda z: tt - (u_p + Z @ z)), dict(type='ineq', fun=lambda z: tt + (u_p + Z @ z))],
                 options=dict(maxiter=2000, ftol=1e-16))
    u2 = u_p + Z @ m.x
    if np.abs(u2).max() <= tt * (1 + 1e-6) and u2 @ u2 <= u @ u * (1 + 1e-9):
        u_use = u2
    else:
        u_use = u
    scale = NI_MAX / np.abs(u_use).max()
    ni = u_use * scale
    # Tikhonov reference (unit G), peak-scaled
    lam = 1e-6 * S[0]
    u_t = Vt[:rank].T @ ((S[:rank] / (S[:rank]**2 + lam**2)) * (U[:, :rank].T @ bw))
    return dict(ni=ni, u=u_use, G=scale, t=t, lp_u=u * NI_MAX / t, u_tik_peak=u_t * NI_MAX / np.abs(u_t).max(),
                G_tik=NI_MAX / np.abs(u_t).max(), ns_dim=Z.shape[1], smoothed=bool(u_use is u2), viol=float(np.abs(Aw @ u_use - bw).max() / max(np.abs(bw).max(), 1e-30)))
