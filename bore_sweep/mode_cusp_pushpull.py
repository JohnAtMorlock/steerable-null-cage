#!/usr/bin/env python3
"""4-wall cage: all-inward cusp (Mode 1) vs left-to-right push-pull (Mode 2).
Exact square-spiral Biot-Savart from bore_sweep.coil_B_per_NI, air-backed, 55 mm pitch,
48 mm coils, coil midplanes on the 220 mm active-window / inner-face spacing (+/-110 mm)."""
import os, sys, json, time
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bore_sweep import coil_B_per_NI, NI_MAX, P_COIL, R_DC, NTURNS, OUT

PITCH = 0.055
SCALE = 1.0            # OD = 48 mm, ID = 13.5 mm, 60 turns (hardware coil, unscaled)
WALL = 0.110           # coil midplanes at +/-110 mm  (220 x 220 mm active window)
COORDS = (np.arange(4) - 1.5) * PITCH   # -82.5, -27.5, +27.5, +82.5 mm

def cage():
    coils = []   # (center, normal, wall_label)
    for z, lab in ((-WALL, '-Z'), (WALL, '+Z')):
        for x in COORDS:
            for y in COORDS:
                coils.append(((x, y, z), 'z', lab))
    for x, lab in ((-WALL, '-X'), (WALL, '+X')):
        for z in COORDS:
            for y in COORDS:
                coils.append(((x, y, z), 'x', lab))
    return coils

def drives(coils):
    m1, m2 = [], []
    for c, n, lab in coils:
        # positive NI gives +normal moment (verified): inward on -X/-Z walls, outward on +X/+Z walls
        m1.append(+NI_MAX if lab in ('-X', '-Z') else -NI_MAX)
        m2.append(+NI_MAX if lab in ('-X', '+X') else 0.0)
    return np.array(m1), np.array(m2)

def columns(coils, obs):
    return np.stack([coil_B_per_NI(obs, c, n, SCALE, 'square') for c, n, _ in coils], axis=2)

def _chunk(args):
    return columns(*args)

def field(coils, obs, nproc=8):
    chunks = np.array_split(obs, nproc * 3)
    with Pool(nproc) as pool:
        return np.concatenate(pool.map(_chunk, [(coils, ch) for ch in chunks]), axis=0)

def main():
    t0 = time.time()
    coils = cage()
    ni1, ni2 = drives(coils)
    gx = np.linspace(-0.097, 0.097, 195)           # 1.0 mm
    gy = np.linspace(-0.140, 0.140, 281)
    X, Z = np.meshgrid(gx, gx)
    obs1 = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    Xa, Ya = np.meshgrid(gx, gy)
    obs2 = np.stack([Xa.ravel(), Ya.ravel(), np.zeros(Xa.size)], 1)
    C1 = field(coils, obs1); C2 = field(coils, obs2)
    print('fields', round(time.time()-t0, 1), flush=True)
    # dense central probes
    h = 0.002
    probe = np.array([[0, 0, 0], [h, 0, 0], [-h, 0, 0], [0, h, 0], [0, -h, 0], [0, 0, h], [0, 0, -h]], float)
    Cp = columns(coils, probe)
    # central Ø80 mm zone, 3D ball
    rr = np.linspace(-0.040, 0.040, 41)
    bx, by, bz = np.meshgrid(rr, rr, rr, indexing='ij')
    ball = np.stack([bx.ravel(), by.ravel(), bz.ravel()], 1)
    ball = ball[np.linalg.norm(ball, axis=1) <= 0.040 + 1e-12]
    Cb = field(coils, ball)
    # central Ø80 mm disk in the X-Z plane and X-Y plane
    np.savez_compressed(os.path.join(OUT, 'cusp_pushpull_fields.npz'), gx=gx, gy=gy,
        C_xz=C1, C_xy=C2, ni_mode1=ni1, ni_mode2=ni2, probe=probe, Cp=Cp, ball=ball, Cb=Cb,
        coils=np.array([c for c, _, _ in coils]), normals=np.array([n for _, n, _ in coils]),
        walls=np.array([w for _, _, w in coils]))
    print('saved', round(time.time()-t0, 1))

if __name__ == '__main__':
    main()
