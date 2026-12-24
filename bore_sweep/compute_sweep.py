#!/usr/bin/env python3
"""Compute the 12-panel sweep (6 configs x air/backed) and save fields to sweep_fields.npz + sweep_summary.json."""
import os, json, time
import numpy as np
from multiprocessing import Pool
from scipy.optimize import linprog
from bore_sweep import (build, constraint_system, coil_B_per_NI, image_of, NI_MAX, P_COIL, R_DC, I_RMS, NTURNS,
                         OD0, DIN0, D_YOKE, validate_model, verify_image_sign, OUT)

NG = 160

def lp_ni(resp, ffp, h):
    """Max-G quadrupole under |NI_i| <= NI_MAX: LP  min t  s.t. A u = b(unit G), |u_i| <= t."""
    A, b, w, R = constraint_system(resp, ffp, h); N = A.shape[1]
    Aw = A * w[:, None]; bw = b * w
    rs = np.abs(Aw).max(axis=1); Aw = Aw / rs[:, None]; bw = bw / rs
    cs = np.abs(Aw).max(axis=0); cs[cs == 0] = 1
    c = np.zeros(N + 1); c[-1] = 1
    A_ub = np.vstack([np.hstack([np.diag(1/cs), -np.ones((N, 1))]), np.hstack([-np.diag(1/cs), -np.ones((N, 1))])])
    res = linprog(c, A_ub=A_ub, b_ub=np.zeros(2*N), A_eq=np.hstack([Aw/cs, np.zeros((12, 1))]), b_eq=bw,
                  bounds=[(None, None)]*N + [(0, None)], method='highs')
    assert res.success, res.message
    u = res.x[:N] / cs
    G = NI_MAX / np.abs(u).max()
    ni = u * G
    resid = float(np.abs(A @ ni / G - b).max())
    return ni, G, resid

def tik_ni(resp, ffp, h):
    A, b, w, R = constraint_system(resp, ffp, h)
    Aw = A * w[:, None]; bw = b * w
    u = np.linalg.lstsq(Aw, bw, rcond=None)[0]
    G = NI_MAX / np.abs(u).max()
    return u * G, G

def _chunk(args):
    coils, ni, scale, backing, obs = args
    B = np.zeros_like(obs)
    for i, (cc, nn) in enumerate(coils):
        Bi = coil_B_per_NI(obs, cc, nn, scale)
        if backing:
            Bi = Bi + coil_B_per_NI(obs, image_of(cc, nn), nn, scale)
        B += ni[i] * Bi
    return B

def field_slice(coils, ni, scale, backing, L, ng=NG, nproc=8):
    g = np.linspace(-0.485*L, 0.485*L, ng)
    X, Z = np.meshgrid(g, g)
    obs = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    chunks = np.array_split(obs, nproc * 2)
    with Pool(nproc) as pool:
        Bs = pool.map(_chunk, [(coils, ni, scale, backing, ch) for ch in chunks])
    B = np.vstack(Bs)
    return g, B.reshape(ng, ng, 3)

def metrics(g, B, ffp, L, G):
    Bm = np.linalg.norm(B, axis=2) * 1e3
    # null quality: radius (in bore fraction) of the |B| = 0.05*G*L/2 ... use fixed |B| thresholds
    from scipy.ndimage import minimum_filter, label
    # local minima below 0.3 mT
    mn = (Bm == minimum_filter(Bm, size=5)) & (Bm < 0.3)
    lab, nlab = label(mn)
    # secondary nulls: local minima farther than 0.08 L from the FFP
    sec = 0
    for k in range(1, nlab + 1):
        zz, xx = np.nonzero(lab == k)
        d = np.hypot(g[xx] - ffp[0], g[zz] - ffp[2]).min()
        if d > 0.08 * L:
            sec += 1
    dx = g[1] - g[0]
    res = dict(Bmax_slice_mT=float(Bm.max()))
    for thr in (0.5, 1.0):
        area = float(np.sum(Bm < thr) * dx * dx * 1e6)
        res[f'area_below_{thr}mT_mm2'] = area
        res[f'equiv_radius_below_{thr}mT_mm'] = float(np.sqrt(area / np.pi))
    # gradient-normalised null size: area where |B| < 0.1 * G * (L/2)  (field relative to wall-distance scale)
    thr_rel = 0.1 * G * (L / 2) * 1e3
    area = float(np.sum(Bm < thr_rel) * dx * dx * 1e6)
    res['rel_threshold_mT'] = float(thr_rel)
    res['equiv_radius_rel_mm'] = float(np.sqrt(area / np.pi))
    res['equiv_radius_rel_frac_L'] = float(np.sqrt(area / np.pi) / (L * 1e3))
    res['secondary_nulls_below_0p3mT'] = int(sec)
    imax = np.unravel_index(np.argmax(Bm), Bm.shape)
    res['Bmax_location_mm'] = [float(g[imax[1]] * 1e3), float(g[imax[0]] * 1e3)]
    return res, Bm

def main():
    t0 = time.time()
    summary = dict(baseline=dict(pitch_mm=50.0, coil_od_mm=OD0*1e3, coil_id_mm=DIN0*1e3, turns=NTURNS, R_dc_25C_ohm=R_DC,
                                 P_coil_budget_W=P_COIL, I_rms_A=float(I_RMS), NI_max_At=float(NI_MAX),
                                 backing_offset_mm=D_YOKE*1e3, image_offset_mm=2*D_YOKE*1e3),
                   normalization="Per-coil peak power cap: |NI_i| <= 179.88 A-t (I_rms = sqrt(11.1 W / 1.235 ohm) = 2.998 A x 60 turns). "
                                 "Currents = solution of the LP that maximises the quadrupole gradient G subject to B=0 at the FFP, "
                                 "dBz/dz = G, dBx/dx = dBy/dy = -G/2, all off-diagonal derivatives 0, and |NI_i| <= NI_max. "
                                 "The peak coil therefore dissipates exactly 11.1 W; other coils dissipate <= 11.1 W.",
                   model_validation=validate_model(), image_sign_check=verify_image_sign(), cases=[])
    # model validation for the exact square-segment model vs dense spiral
    store = {}
    for L in (0.200, 0.100):
        for n in (4, 8, 16):
            for backing in (False, True):
                tc = time.time()
                coils, resp, p, scale = build(L, n, backing)
                ffp = np.array([0.2*L, 0.0, 0.125*L]); h = 0.01 * L
                ni, G, resid = lp_ni(resp, ffp, h)
                _, G_tik = tik_ni(resp, ffp, h)
                g, B = field_slice(coils, ni, scale, backing, L)
                m, Bm = metrics(g, B, ffp, L, G)
                # check FFP and gradient from response
                hh = 0.002 * L
                pts = np.array([ffp, ffp+[0,0,hh], ffp-[0,0,hh], ffp+[hh,0,0], ffp-[hh,0,0], ffp+[0,hh,0], ffp-[0,hh,0]])
                Bf = resp(pts) @ ni
                Gz = (Bf[1, 2] - Bf[2, 2]) / (2*hh); Gx = -(Bf[3, 0] - Bf[4, 0]) / (2*hh) * 2; Gy = -(Bf[5, 1] - Bf[6, 1]) / (2*hh) * 2
                Pi = P_COIL * (ni / NI_MAX)**2
                case = dict(bore_mm=L*1e3, grid=f"{n}x{n}", nside=n, coils_per_wall=n*n, total_coils=len(coils), backing=backing,
                            pitch_mm=p*1e3, coil_od_mm=OD0*scale*1e3, trace_w_mm=1.5*scale, trace_gap_mm=0.25*scale,
                            ffp_mm=(ffp*1e3).tolist(), G_mT_per_m=float(Gz*1e3),
                            G_components_mT_per_m=[float(Gx*1e3), float(Gy*1e3), float(Gz*1e3)],
                            B_at_ffp_uT=float(np.linalg.norm(Bf[0])*1e6), constraint_residual_rel=resid,
                            G_minnorm_peakscaled_mT_per_m=float(G_tik*1e3),
                            peak_NI_At=float(np.abs(ni).max()), coils_at_cap=int(np.sum(np.abs(ni) > 0.999*NI_MAX)),
                            P_peak_coil_W=float(Pi.max()), P_mean_coil_W=float(Pi.mean()), P_total_actual_W=float(Pi.sum()),
                            P_total_budget_W=float(P_COIL*len(coils)),
                            heat_flux_cap_W_cm2=float(P_COIL / (p*100)**2),
                            heat_flux_mean_actual_W_cm2=float(Pi.mean() / (p*100)**2))
                case.update(m)
                summary['cases'].append(case)
                key = f"L{int(L*1000)}_n{n}_{'back' if backing else 'air'}"
                store[key + '_B'] = Bm; store[key + '_g'] = g; store[key + '_NI'] = ni
                print(key, json.dumps({k: case[k] for k in ('G_mT_per_m', 'Bmax_slice_mT', 'P_total_actual_W', 'secondary_nulls_below_0p3mT', 'B_at_ffp_uT')}), 'sec', round(time.time()-tc, 1), flush=True)
    # backing gains
    for c in summary['cases']:
        if c['backing']:
            a = [x for x in summary['cases'] if x['bore_mm'] == c['bore_mm'] and x['nside'] == c['nside'] and not x['backing']][0]
            c['backing_gain_G'] = c['G_mT_per_m'] / a['G_mT_per_m']
            c['backing_gain_Bmax'] = c['Bmax_slice_mT'] / a['Bmax_slice_mT']
    np.savez_compressed(os.path.join(OUT, 'sweep_fields.npz'), **store)
    json.dump(summary, open(os.path.join(OUT, 'sweep_summary.json'), 'w'), indent=1)
    print('done', round(time.time()-t0, 1))

if __name__ == '__main__':
    main()
