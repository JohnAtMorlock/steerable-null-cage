#!/usr/bin/env python3
"""Compute the 12-panel hot-spot sweep and save hotspot_fields.npz + hotspot_summary.json."""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hotspot_sweep import *
from scipy.ndimage import maximum_filter, minimum_filter

def metrics_lines(g, Bm, r0):
    iz = np.argmin(abs(g - r0[2])); ix = np.argmin(abs(g - r0[0]))
    return Bm[iz], Bm[:, ix]

def interior_extrema(Bm, g, r0, L):
    mx = (Bm == maximum_filter(Bm, size=7))
    mn = (Bm == minimum_filter(Bm, size=7))
    # interior: exclude outer 6% of slice
    lim = 0.44 * L
    Gx, Gz = np.meshgrid(g, g)
    inside = (abs(Gx) < lim) & (abs(Gz) < lim)
    return int(np.sum(mx & inside)), int(np.sum(mn & inside))

def main():
    t0 = time.time()
    summary = dict(objective="Maximise |B(r0)| at r0 = (+0.20 L, 0, +0.125 L) subject to |NI_i| <= NI_MAX. "
                   "|B(r0)|^2 is convex in NI, so the optimum is a vertex: every coil at +/-NI_MAX, polarity "
                   "NI_i = NI_MAX*sign(g_i . u) with u the optimal field direction (found by dense directional search + local refinement).",
                   NI_max_At=float(NI_MAX), P_coil_cap_W=P_COIL, cases=[], contrast_comparison=[])
    store = {}
    for L in (0.200, 0.100):
        for n in (4, 8, 16):
            for backing in (False, True):
                tc = time.time()
                coils, resp, p, scale = build(L, n, backing, 'square')
                r0 = np.array([0.2*L, 0.0, 0.125*L])
                Gm = coil_columns(coils, scale, backing, r0[None])[0]
                ni, B0, u = optimise_direction(Gm)
                # check against pure Bz maximisation
                niz = NI_MAX*np.sign(Gm[2])
                g, C = slice_columns(coils, scale, backing, L)
                B = (C @ ni).reshape(NG, NG, 3)
                Bm = np.linalg.norm(B, axis=2) * 1e3
                Bt = float(np.linalg.norm(B0) * 1e3)
                imax = np.unravel_index(np.argmax(Bm), Bm.shape)
                Pi = P_COIL * (ni / NI_MAX)**2
                nmax, nmin = interior_extrema(Bm, g, r0, L)
                # local behaviour at r0: is r0 a local max along x or z?
                lx, lz = metrics_lines(g, Bm, r0)
                case = dict(bore_mm=L*1e3, grid=f"{n}x{n}", nside=n, coils_per_wall=n*n, total_coils=len(coils), backing=backing,
                            pitch_mm=p*1e3, target_mm=(r0*1e3).tolist(),
                            B_target_mT=Bt, B_target_vec_mT=(B0*1e3).tolist(), opt_direction_u=u.tolist(),
                            B_target_pureBz_mT=float(np.linalg.norm(Gm @ niz)*1e3),
                            B_wall_slice_max_mT=float(Bm.max()), B_wall_location_mm=[float(g[imax[1]]*1e3), float(g[imax[0]]*1e3)],
                            ratio_target_to_wall=float(Bt / Bm.max()),
                            peak_NI_At=float(np.abs(ni).max()), coils_at_cap=int(np.sum(np.abs(ni) > 0.999*NI_MAX)),
                            P_total_actual_W=float(Pi.sum()), P_budget_W=float(P_COIL*len(coils)),
                            heat_flux_cap_W_cm2=float(P_COIL / (p*100)**2),
                            interior_local_maxima=nmax, interior_local_minima=nmin)
                # contrast comparison
                rings = np.vstack([ring_points(r0, f*L) for f in (0.10, 0.18)])
                Gr = coil_columns(coils, scale, backing, rings)
                for lam in (1e3, 1e4, 1e5):
                    x = contrast_solution(Gm, Gr, B0/np.linalg.norm(B0), lam)
                    Bc = (C @ x).reshape(NG, NG, 3); Bcm = np.linalg.norm(Bc, axis=2)*1e3
                    b0c = float(np.linalg.norm(Gm @ x)*1e3)
                    ring = float(np.sqrt(np.mean(np.linalg.norm(Gr @ x, axis=1)**2))*1e3)
                    ring0 = float(np.sqrt(np.mean(np.linalg.norm(Gr @ ni, axis=1)**2))*1e3)
                    nmx, nmn = interior_extrema(Bcm, g, r0, L)
                    summary['contrast_comparison'].append(dict(bore_mm=L*1e3, grid=f"{n}x{n}", backing=backing, lam=lam,
                        B_target_mT=b0c, ring_rms_mT=ring, pure_ring_rms_mT=ring0, contrast_ratio=b0c/ring,
                        pure_contrast_ratio=Bt/ring0, B_wall_mT=float(Bcm.max()), P_W=float(P_COIL*np.sum((x/NI_MAX)**2)),
                        interior_local_maxima=nmx))
                    store[f"L{int(L*1000)}_n{n}_{'back' if backing else 'air'}_contrast{lam:g}"] = Bcm
                summary['cases'].append(case)
                key = f"L{int(L*1000)}_n{n}_{'back' if backing else 'air'}"
                store[key+'_B'] = Bm; store[key+'_g'] = g; store[key+'_NI'] = ni
                print(key, json.dumps({k: case[k] for k in ('B_target_mT','B_target_pureBz_mT','B_wall_slice_max_mT','ratio_target_to_wall','P_total_actual_W','interior_local_maxima','interior_local_minima')}), 'sec', round(time.time()-tc,1), flush=True)
    for c in summary['cases']:
        if c['backing']:
            a = [x for x in summary['cases'] if x['bore_mm']==c['bore_mm'] and x['nside']==c['nside'] and not x['backing']][0]
            c['backing_gain_target'] = c['B_target_mT'] / a['B_target_mT']
            c['backing_gain_wall'] = c['B_wall_slice_max_mT'] / a['B_wall_slice_max_mT']
    np.savez_compressed(os.path.join(OUT, 'hotspot_fields.npz'), **store)
    json.dump(summary, open(os.path.join(OUT, 'hotspot_summary.json'), 'w'), indent=1)
    print('done', round(time.time()-t0, 1))

if __name__ == '__main__':
    main()
