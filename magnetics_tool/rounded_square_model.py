#!/usr/bin/env python3
"""Rounded-square 6L planar spiral inductor model extending planar_engine.PlanarSpiralInductor.

Maintains exact concentric turn-by-turn fillets (r_k = max(r_min, r_0 - k * p)) so adjacent turns
preserve constant spacing >= s everywhere around every corner, discretized into smooth tangent
polyline segments compatible with KiCad 10 DRC, FastHenry 3.0.1, planar_engine 3D Neumann/Greenhouse,
and kicad-current-density 2.5D FVM.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")

from planar_engine.models.geometry import PCBStackup, PlanarSpiralInductor

MU_0 = 4.0e-7 * math.pi
COIL_DIELECTRICS_M = [0.180e-3, 0.220e-3, 0.200e-3, 0.240e-3, 0.200e-3]
D_L6_L7_M = 0.220e-3


def make_8l_coil_stackup(vias_per_transition: int = 3) -> PCBStackup:
    return PCBStackup(
        num_layers=6,
        copper_oz=2.0,
        dielectric_thickness_m=0.208e-3,
        layer_dielectric_m=list(COIL_DIELECTRICS_M),
        dielectric_er=4.2,
        dielectric_material="FR4-TG170",
        dielectric_loss_tangent=0.018,
        solder_mask_er=3.5,
        via_drill_m=0.30e-3,
        via_pad_m=0.60e-3,
        via_plating_m=25.0e-6,
        vias_per_transition=vias_per_transition,
        via_clearance_m=0.20e-3,
        via_min_annular_ring_m=0.10e-3,
        via_type="through",
        surface_finish="enig",
    )


def _arc_points(cx: float, cy: float, r: float, a0: float, a1: float, n_seg: int) -> List[Tuple[float, float]]:
    if r <= 1e-9 or n_seg <= 0:
        return [(cx, cy)]
    pts = []
    for i in range(n_seg + 1):
        ang = a0 + (a1 - a0) * (i / n_seg)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


@dataclass
class RoundedSquareSpiralInductor(PlanarSpiralInductor):
    """Planar spiral with concentric rounded corners (outer copper edge corner radius = corner_radius_m)."""

    corner_radius_m: float = 5.0e-3  # outer copper edge corner radius [m]
    min_corner_radius_m: float = 1.0e-3  # minimum centerline corner radius on inner turns [m]
    arc_segments: int = 5  # polyline segments per 90-deg corner arc
    trim_inner_stub: bool = True

    def centerline_segments_2d(self, layer_idx: int = 0) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """Return ordered 2D centerline segments [m] for layer_idx.

        Even layers wind CW inward; odd layers mirror x -> -x and reverse order so all 6 layers
        carry CW series-aiding current (identical convention to planar_engine rectangular spirals).
        """
        w = self.trace_width_m
        p = self.pitch_m
        n = int(self.turns_per_layer)
        rx0 = 0.5 * self.outer_diameter_m - 0.5 * w
        ry0 = 0.5 * (self.outer_height_m if self.outer_height_m is not None else self.outer_diameter_m) - 0.5 * w
        r_c0 = max(0.0, self.corner_radius_m - 0.5 * w)
        r_min = max(0.5 * w, self.min_corner_radius_m)
        n_arc = max(1, int(self.arc_segments))

        def r_for_turn(k: int) -> float:
            rk_x = rx0 - k * p
            rk_y = ry0 - k * p
            r_raw = max(r_min, r_c0 - k * p) if r_c0 > 0 else 0.0
            # Cap so every straight side keeps positive length
            r_cap = max(0.0, min(rk_x, rk_y) - 0.5 * p)
            return min(r_raw, r_cap)

        pts: List[Tuple[float, float]] = []

        def append_pt(pt: Tuple[float, float]) -> None:
            if not pts or math.hypot(pt[0] - pts[-1][0], pt[1] - pts[-1][1]) > 1e-9:
                pts.append(pt)

        def append_arc(cx: float, cy: float, r: float, a0: float, a1: float) -> None:
            for pt in _arc_points(cx, cy, r, a0, a1, n_arc):
                append_pt(pt)

        # Start at top-left tangent of outermost turn k=0
        r0 = r_for_turn(0)
        append_pt((-rx0 + r0, -ry0))

        for k in range(n):
            rx = rx0 - k * p
            ry = ry0 - k * p
            rk = r_for_turn(k)

            # Top edge -> Top-Right arc (-pi/2 -> 0)
            append_pt((rx - rk, -ry))
            append_arc(rx - rk, -ry + rk, rk, -0.5 * math.pi, 0.0)

            # Right edge -> Bottom-Right arc (0 -> +pi/2)
            append_pt((rx, ry - rk))
            append_arc(rx - rk, ry - rk, rk, 0.0, 0.5 * math.pi)

            # Bottom edge -> Bottom-Left arc (+pi/2 -> +pi)
            append_pt((-rx + rk, ry))
            append_arc(-rx + rk, ry - rk, rk, 0.5 * math.pi, math.pi)

            if k < n - 1:
                ry_next = ry0 - (k + 1) * p
                rk_next = r_for_turn(k + 1)
                # Left edge up to Top-Left step-in arc (+pi -> +3pi/2)
                append_pt((-rx, -ry_next + rk_next))
                append_arc(-rx + rk_next, -ry_next + rk_next, rk_next, math.pi, 1.5 * math.pi)
            else:
                # Innermost left vertical stub: stop with full s clearance below innermost top edge (-ry)
                if self.trim_inner_stub:
                    y_stop = -(ry - p)
                else:
                    y_stop = -(ry - 0.5 * p)
                # Ensure y_stop <= ry - rk
                y_stop = min(y_stop, ry - rk)
                append_pt((-rx, y_stop))

        segs: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
        for a, b in zip(pts[:-1], pts[1:]):
            if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-9:
                segs.append((a, b))

        if layer_idx % 2 == 1:
            # Mirror x -> -x and reverse so current still flows CW (now outward)
            segs = [((-b[0], b[1]), (-a[0], a[1])) for a, b in reversed(segs)]

        return segs


def exact_biot_savart_bz_per_amp(spiral: PlanarSpiralInductor, z_eval_m: float = 0.110) -> Tuple[float, float]:
    """Exact 3D Biot-Savart B_z(0, 0, z_eval_m) [T/A] and magnetic moment m [A*m^2/A] on actual segments."""
    z_layers = spiral.stackup.layer_z_centers_m()
    bz_total = 0.0
    m_total = 0.0
    for li, z_l in enumerate(z_layers):
        segs = spiral.centerline_segments_2d(li)
        a = np.array([s[0] for s in segs], dtype=float)
        b = np.array([s[1] for s in segs], dtype=float)
        dl = b - a
        mid = 0.5 * (a + b)
        m_layer = 0.5 * np.sum(mid[:, 0] * dl[:, 1] - mid[:, 1] * dl[:, 0])
        m_total += abs(float(m_layer))
        dz = z_eval_m + z_l
        r1x, r1y, r1z = -a[:, 0], -a[:, 1], np.full(len(a), -dz)
        r2x, r2y, r2z = -b[:, 0], -b[:, 1], np.full(len(b), -dz)
        r1 = np.sqrt(r1x**2 + r1y**2 + r1z**2)
        r2 = np.sqrt(r2x**2 + r2y**2 + r2z**2)
        cz = r1x * r2y - r1y * r2x
        dot12 = r1x * r2x + r1y * r2y + r1z * r2z
        denom = r1 * r2 * (r1 * r2 + dot12)
        mask = denom > 1e-30
        bz_seg = (MU_0 / (4.0 * math.pi)) * (r1[mask] + r2[mask]) * cz[mask] / denom[mask]
        bz_total += abs(float(np.sum(bz_seg)))
    return bz_total, m_total
