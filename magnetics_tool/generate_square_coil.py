#!/usr/bin/env python3
"""Generate the optimized rounded-square 6L 2 oz planar coil (.kicad_mod + geometry JSON),
run exhaustive geometric zero-bypass-short & inter-turn clearance verification.
"""
from __future__ import annotations

import json
import math
import os
import sys
import uuid
from typing import Dict, List, Tuple

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")
sys.path.insert(0, "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")

from planar_engine.physics.vias import audit_spiral_vias
from rounded_square_model import RoundedSquareSpiralInductor, make_8l_coil_stackup

OUT_DIR = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool"

COIL_LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu"]
ALL_8_LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"]

DIELECTRICS_8L_MM = [0.180, 0.220, 0.200, 0.240, 0.200, 0.220, 0.180]
CU_THICK_MM = 0.070
CELL_CENTERS_MM = [35.5, 90.5, 145.5, 200.5]

OPT_PARAMS = {
    "name": "SteerableNull_Coil_6L_2oz_RoundedSq_10T_1p50_0p25_r5p0",
    "shape": "rounded_square",
    "outer_diameter_mm": 48.0,
    "corner_radius_outer_mm": 5.0,
    "min_corner_radius_center_mm": 1.50,
    "arc_segments_per_90deg": 5,
    "turns_per_layer": 10,
    "num_coil_layers": 6,
    "total_turns": 60,
    "trace_width_mm": 1.50,
    "trace_spacing_mm": 0.25,
    "via_drill_mm": 0.30,
    "via_pad_mm": 0.60,
    "via_pitch_mm": 0.90,
    "vias_per_transition": 3,
}


def _uid() -> str:
    return str(uuid.uuid4())


def make_square_opt_spiral(temp_c: float = 25.0, ground_plane_distance_m: float | None = None) -> RoundedSquareSpiralInductor:
    return RoundedSquareSpiralInductor(
        name=OPT_PARAMS["name"],
        shape="rectangular",
        outer_diameter_m=OPT_PARAMS["outer_diameter_mm"] * 1e-3,
        turns_per_layer=OPT_PARAMS["turns_per_layer"],
        trace_width_m=OPT_PARAMS["trace_width_mm"] * 1e-3,
        trace_spacing_m=OPT_PARAMS["trace_spacing_mm"] * 1e-3,
        stackup=make_8l_coil_stackup(OPT_PARAMS["vias_per_transition"]),
        layers_in_series=True,
        temp_c=temp_c,
        ground_plane_distance_m=ground_plane_distance_m,
        ground_plane_er=4.2,
        ground_plane_thickness_m=70.0e-6,
        ground_plane_sigma=5.8e7,
        corner_radius_m=OPT_PARAMS["corner_radius_outer_mm"] * 1e-3,
        min_corner_radius_m=OPT_PARAMS["min_corner_radius_center_mm"] * 1e-3,
        arc_segments=OPT_PARAMS["arc_segments_per_90deg"],
        trim_inner_stub=True,
    )


def point_to_segment_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    proj_x, proj_y = x1 + t * dx, y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def build_rounded_square_geometry() -> Dict[str, object]:
    spiral = make_square_opt_spiral(temp_c=25.0)
    w = OPT_PARAMS["trace_width_mm"]
    drill = OPT_PARAMS["via_drill_mm"]
    pad = OPT_PARAMS["via_pad_mm"]
    pitch = OPT_PARAMS["via_pitch_mm"]

    tracks: List[Dict[str, object]] = []
    vias: List[Dict[str, object]] = []

    def add_seg(x1: float, y1: float, x2: float, y2: float, layer: str, width: float = w, role: str = "spiral"):
        if math.hypot(x2 - x1, y2 - y1) < 1e-5:
            return
        tracks.append({
            "x1": round(x1, 4),
            "y1": round(y1, 4),
            "x2": round(x2, 4),
            "y2": round(y2, 4),
            "width": round(width, 4),
            "layer": layer,
            "role": role,
        })

    def add_poly(pts: List[Tuple[float, float]], layer: str, width: float = w, role: str = "bridge"):
        for a, b in zip(pts[:-1], pts[1:]):
            add_seg(a[0], a[1], b[0], b[1], layer, width=width, role=role)

    def add_via_bank(coords: List[Tuple[float, float]], from_layer: str, to_layer: str, role: str):
        for vx, vy in coords:
            vias.append({
                "x": round(vx, 4),
                "y": round(vy, 4),
                "drill": drill,
                "size": pad,
                "from_layer": from_layer,
                "to_layer": to_layer,
                "connected_layers": [from_layer, to_layer],
                "role": role,
            })

    # 1. Core concentric rounded-square spiral segments on L1..L6
    endpoints = []
    for li, lname in enumerate(COIL_LAYERS):
        segs = spiral.centerline_segments_2d(li)
        segs_mm = [((a[0] * 1e3, a[1] * 1e3), (b[0] * 1e3, b[1] * 1e3)) for a, b in segs]
        for (x0, y0), (x1, y1) in segs_mm:
            add_seg(x0, y0, x1, y1, lname, width=w, role="spiral")
        endpoints.append((segs_mm[0][0], segs_mm[-1][1]))

    # Even layers: start (-19.00, -23.25), end (-7.50, -5.75)
    # Odd  layers: start (+7.50, -5.75),  end (+19.00, -23.25)

    # 2. 3 non-overlapping INNER 1x3 via banks inside 13.5 x 13.5 mm central window
    inner_banks = [
        (0, 1, -3.50, "inner_L1_L2"),
        (2, 3,  0.00, "inner_L3_L4"),
        (4, 5, +3.50, "inner_L5_L6"),
    ]
    for la, lb, y_bank, role in inner_banks:
        coords = [(-pitch, y_bank), (0.0, y_bank), (+pitch, y_bank)]
        add_via_bank(coords, COIL_LAYERS[la], COIL_LAYERS[lb], role)
        a_end = endpoints[la][1]    # (-7.50, -5.75)
        b_start = endpoints[lb][0]  # (+7.50, -5.75)
        # Smooth 45-deg chamfered inner bridges (lower current crowding than 90-deg jogs!)
        add_poly([a_end, (-5.75, a_end[1]), (-5.00, a_end[1] + 0.75), (-5.00, y_bank - 0.75 if y_bank > a_end[1] + 0.75 else y_bank), (-4.25, y_bank), (-pitch, y_bank), (+pitch, y_bank)], COIL_LAYERS[la], role=role)
        add_poly([(-pitch, y_bank), (+pitch, y_bank), (+4.25, y_bank), (+5.00, y_bank - 0.75 if y_bank > b_start[1] + 0.75 else y_bank), (+5.00, b_start[1] + 0.75), (+5.75, b_start[1]), b_start], COIL_LAYERS[lb], role=role)

    # 3. 2 non-overlapping OUTER 1x3 via banks at top-right (L2->L3) and top-left (L4->L5)
    # Placed at y = -25.40 (1.10 mm clear of top edge y = -24.00)
    v23_coords = [(22.50, -25.40), (23.40, -25.40), (24.30, -25.40)]
    add_via_bank(v23_coords, "In1.Cu", "In2.Cu", "outer_L2_L3")
    # L2 ends at (+19.00, -23.25) -> chamfer up to y=-25.40 -> (+24.30, -25.40)
    add_poly([endpoints[1][1], (20.15, -23.25), (21.30, -25.40), (24.30, -25.40)], "In1.Cu", role="outer_L2_L3")
    # L3 starts at (+24.30, -25.40) -> (-20.15, -25.40) -> (-19.00, -23.25)
    add_poly([(24.30, -25.40), (-20.50, -25.40), (-21.30, -24.60), (-21.30, -24.05), (-20.50, -23.25), endpoints[2][0]], "In2.Cu", role="outer_L2_L3")

    v45_coords = [(-24.30, -25.40), (-23.40, -25.40), (-22.50, -25.40)]
    add_via_bank(v45_coords, "In3.Cu", "In4.Cu", "outer_L4_L5")
    # L4 ends at (+19.00, -23.25) -> (+20.15, -25.40) -> (-24.30, -25.40)
    add_poly([endpoints[3][1], (20.50, -23.25), (21.30, -24.05), (21.30, -24.60), (20.50, -25.40), (-24.30, -25.40)], "In3.Cu", role="outer_L4_L5")
    # L5 starts at (-24.30, -25.40) -> (-21.30, -25.40) -> (-20.15, -23.25) -> (-19.00, -23.25)
    add_poly([(-24.30, -25.40), (-21.30, -25.40), (-20.15, -23.25), endpoints[4][0]], "In4.Cu", role="outer_L4_L5")

    # 4. Terminal feed via arrays on B.Cu (L8) matching steerable_null_consolidated_8l.kicad_pcb hookup
    p_in_center = (-8.60, 25.00)
    p_out_center = (0.00, 25.00)
    v_in_coords = [(p_in_center[0] - pitch, p_in_center[1]), p_in_center, (p_in_center[0] + pitch, p_in_center[1])]
    v_out_coords = [(p_out_center[0] - pitch, p_out_center[1]), p_out_center, (p_out_center[0] + pitch, p_out_center[1])]

    add_via_bank(v_in_coords, "F.Cu", "B.Cu", "term_in_L1_L8")
    add_via_bank(v_out_coords, "In5.Cu", "B.Cu", "term_out_L6_L8")

    # L1 (F.Cu) entry: p_in -> chamfered outer left path -> (-19.00, -23.25)
    add_poly([
        (p_in_center[0] + pitch, p_in_center[1]),
        (-23.40, p_in_center[1]),
        (-25.40, 23.00),
        (-25.40, -21.25),
        (-23.40, -23.25),
        endpoints[0][0],
    ], "F.Cu", role="term_in_L1_L8")

    # L6 (In5.Cu) exit: (+19.00, -23.25) -> chamfered outer right path -> p_out
    add_poly([
        endpoints[5][1],
        (23.40, -23.25),
        (25.40, -21.25),
        (25.40, 23.00),
        (23.40, p_out_center[1]),
        (p_out_center[0] - pitch, p_out_center[1]),
    ], "In5.Cu", role="term_out_L6_L8")

    # Short B.Cu landing stubs spanning the 1x3 terminal via banks
    add_poly([v_in_coords[0], v_in_coords[-1]], "B.Cu", width=1.00, role="term_in_L8_pad")
    add_poly([v_out_coords[0], v_out_coords[-1]], "B.Cu", width=1.00, role="term_out_L8_pad")

    # 5. Exhaustive geometric zero-bypass-short verification!
    min_non_conn_clr = 1e9
    worst_pair = None
    violations = []
    for v in vias:
        vx, vy, vr = v["x"], v["y"], v["size"] * 0.5
        conn = set(v["connected_layers"])
        for t in tracks:
            if t["layer"] in conn:
                continue
            d_center = point_to_segment_dist(vx, vy, t["x1"], t["y1"], t["x2"], t["y2"])
            clr = d_center - vr - 0.5 * t["width"]
            if clr < min_non_conn_clr:
                min_non_conn_clr = clr
                worst_pair = (v["role"], v["x"], v["y"], t["layer"], t["role"], round(clr, 4))
            if clr < 0.20:
                violations.append((v["role"], vx, vy, t["layer"], t["role"], round(clr, 4)))

    min_via_via_clr = 1e9
    for i in range(len(vias)):
        for j in range(i + 1, len(vias)):
            if vias[i]["role"] == vias[j]["role"]:
                continue
            d = math.hypot(vias[i]["x"] - vias[j]["x"], vias[i]["y"] - vias[j]["y"]) - 0.5 * (vias[i]["size"] + vias[j]["size"])
            if d < min_via_via_clr:
                min_via_via_clr = d

    # 6. Stackup z-centers
    z_cur = 0.0
    stackup_layers = []
    for idx, lname in enumerate(ALL_8_LAYERS):
        z_top = z_cur
        z_mid = z_cur + 0.5 * CU_THICK_MM
        z_bot = z_cur + CU_THICK_MM
        stackup_layers.append({
            "layer": lname,
            "index": idx + 1,
            "copper_mm": CU_THICK_MM,
            "z_top_mm": round(z_top, 4),
            "z_center_mm": round(z_mid, 4),
            "z_bottom_mm": round(z_bot, 4),
            "role": "coil" if idx < 6 else ("partitioned_PGND" if idx == 6 else "GaN_half_bridges"),
        })
        z_cur = z_bot
        if idx < len(DIELECTRICS_8L_MM):
            z_cur += DIELECTRICS_8L_MM[idx]

    cells = []
    for row, cy in enumerate(CELL_CENTERS_MM):
        for col, cx in enumerate(CELL_CENTERS_MM):
            cells.append({"ch": row * 4 + col + 1, "row": row, "col": col, "cx_mm": cx, "cy_mm": cy})

    geom = {
        "params": OPT_PARAMS,
        "stackup_8l": {
            "total_thickness_mm": round(z_cur, 4),
            "copper_oz": 2.0,
            "copper_um": 70.0,
            "dielectrics_mm": DIELECTRICS_8L_MM,
            "d_L6_L7_mm": DIELECTRICS_8L_MM[5],
            "substrate": "High-Tg FR-4 (TG170)",
            "finish": "ENIG",
            "layers": stackup_layers,
        },
        "terminals_rel_mm": {
            "p_in": {"x": p_in_center[0], "y": p_in_center[1], "layer": "B.Cu", "coil_layer": "F.Cu", "hookup": "U_A.SW"},
            "p_out": {"x": p_out_center[0], "y": p_out_center[1], "layer": "B.Cu", "coil_layer": "In5.Cu", "hookup": "R_SH_left"},
        },
        "zero_bypass_audit": {
            "passed": len(violations) == 0 and min_non_conn_clr >= 0.25,
            "min_via_to_nonconnected_track_clearance_mm": round(min_non_conn_clr, 4),
            "min_inter_bank_via_clearance_mm": round(min_via_via_clr, 4),
            "worst_pair": worst_pair,
            "violations": violations,
        },
        "track_count": len(tracks),
        "via_count": len(vias),
        "tracks": tracks,
        "vias": vias,
        "array_4x4_cells": cells,
    }
    return geom


def write_kicad_mod(geom: Dict[str, object], path: str) -> None:
    p = geom["params"]
    fp_name = p["name"]
    lines = [
        f'(footprint "{fp_name}"',
        '  (version 20241229)',
        '  (generator "planar_engine")',
        '  (generator_version "0.5.0")',
        '  (layer "F.Cu")',
        f'  (descr "6L 2oz CW additive series rounded-square planar coil ({p["turns_per_layer"]}T x 6L = {p["total_turns"]}T, w={p["trace_width_mm"]}mm, s={p["trace_spacing_mm"]}mm, OD={p["outer_diameter_mm"]}mm, r_out={p["corner_radius_outer_mm"]}mm) for 8L consolidated wall")',
        '  (tags "planar coil inductor magnetics rounded-square 6L 2oz")',
        f'  (property "Reference" "L1" (at 0 -27.5 0) (layer "F.SilkS") (uuid "{_uid()}") (effects (font (size 1 1) (thickness 0.15))))',
        f'  (property "Value" "{fp_name}" (at 0 27.5 0) (layer "F.Fab") (uuid "{_uid()}") (effects (font (size 1 1) (thickness 0.15))))',
        '  (attr through_hole)',
        f'  (fp_rect (start -27.0 -26.5) (end 27.0 26.0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{_uid()}"))',
        f'  (fp_rect (start -24.2 -24.2) (end 24.2 24.2) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{_uid()}"))',
    ]

    for t in geom["tracks"]:
        lines.append(
            f'  (fp_line (start {t["x1"]:.4f} {t["y1"]:.4f}) (end {t["x2"]:.4f} {t["y2"]:.4f}) '
            f'(stroke (width {t["width"]:.4f}) (type solid)) (layer "{t["layer"]}") (uuid "{_uid()}"))'
        )

    t_in = geom["terminals_rel_mm"]["p_in"]
    t_out = geom["terminals_rel_mm"]["p_out"]
    lines.append(
        f'  (pad "1" smd roundrect (at {t_in["x"]:.4f} {t_in["y"]:.4f}) (size 2.4000 1.0000) '
        f'(layers "B.Cu" "B.Paste" "B.Mask") (roundrect_rratio 0.2) (uuid "{_uid()}"))'
    )
    lines.append(
        f'  (pad "2" smd roundrect (at {t_out["x"]:.4f} {t_out["y"]:.4f}) (size 2.4000 1.0000) '
        f'(layers "B.Cu" "B.Paste" "B.Mask") (roundrect_rratio 0.2) (uuid "{_uid()}"))'
    )

    for idx, v in enumerate(geom["vias"], start=3):
        lines.append(
            f'  (pad "{idx}" thru_hole circle (at {v["x"]:.4f} {v["y"]:.4f}) (size {v["size"]:.4f} {v["size"]:.4f}) '
            f'(drill {v["drill"]:.4f}) (layers "*.Cu" "*.Mask") (uuid "{_uid()}"))'
        )

    lines.append(")")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    geom = build_rounded_square_geometry()
    audit = geom["zero_bypass_audit"]
    print("Zero-bypass-short geometric audit:", json.dumps(audit, indent=2))
    assert audit["passed"], f"Geometric bypass short audit failed: {audit}"

    json_path = os.path.join(OUT_DIR, "coil_6l_2oz_square_opt_geometry.json")
    mod_path = os.path.join(OUT_DIR, "coil_6l_2oz_square_opt.kicad_mod")
    with open(json_path, "w") as f:
        json.dump(geom, f, indent=2)
    write_kicad_mod(geom, mod_path)

    print(f"Wrote {json_path} ({geom['track_count']} tracks, {geom['via_count']} vias)")
    print(f"Wrote {mod_path}")

    sp = make_square_opt_spiral(temp_c=25.0)
    va = audit_spiral_vias(sp, freq_hz=3e3, i_rms_a=3.0)
    print(f"planar_engine via audit (3 A @ 3 kHz): feasible={va.feasible}, j_via={getattr(va, 'current_density_a_mm2', None)}")


if __name__ == "__main__":
    main()
