#!/usr/bin/env python3
"""Standalone KiCad 10 importer for the optimized 6L 2 oz planar coil.

Supports:
  1. Direct pcbnew API (inside KiCad 10 / kpy) via add_coil_to_pcbnew_board(board, cx, cy, net_name, geom)
     and add_4x4_array_to_pcbnew_board(board, geom) to drop cleanly into steerable_null_consolidated_8l.kicad_pcb.
  2. Pure-Python KiCad 10 S-expression board builder (build_standalone_test_pcb) for standalone
     single-coil and 4x4 array verification + kicad-cli pcb drc --severity-all self-test.

Usage:
  /workspace/pcb-magnetics/bin/kpy import_coil_to_pcb.py --self-test
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_GEOM_JSON = SCRIPT_DIR / "coil_6l_2oz_opt_geometry.json"
DEFAULT_MOD_FILE = SCRIPT_DIR / "coil_6l_2oz_opt.kicad_mod"
KICAD_CLI = "/workspace/pcb-magnetics/bin/kicad-cli"

LAYER_NAME_TO_PCBNEW = {
    "F.Cu": "F_Cu",
    "In1.Cu": "In1_Cu",
    "In2.Cu": "In2_Cu",
    "In3.Cu": "In3_Cu",
    "In4.Cu": "In4_Cu",
    "In5.Cu": "In5_Cu",
    "In6.Cu": "In6_Cu",
    "B.Cu": "B_Cu",
}


def _uid() -> str:
    return str(uuid.uuid4())


def load_geometry(json_path: str | Path = DEFAULT_GEOM_JSON) -> Dict[str, object]:
    with open(json_path, "r") as f:
        return json.load(f)


def add_coil_to_pcbnew_board(
    board,
    cx_mm: float,
    cy_mm: float,
    net_name: str,
    geom: Optional[Dict[str, object]] = None,
) -> Dict[str, Tuple[float, float]]:
    """Drop a single optimized 6L 2 oz coil into an existing pcbnew.BOARD at (cx_mm, cy_mm).

    Returns the absolute (x, y) coordinates of the B.Cu terminal hookups {'p_in': ..., 'p_out': ...}.
    """
    import pcbnew

    if geom is None:
        geom = load_geometry()

    def MM(v: float) -> int:
        return int(round(v * 1e6))

    def P(x: float, y: float):
        return pcbnew.VECTOR2I(MM(x), MM(y))

    net = board.FindNet(net_name)
    if net is None:
        net = pcbnew.NETINFO_ITEM(board, net_name)
        board.Add(net)

    for t in geom["tracks"]:
        trk = pcbnew.PCB_TRACK(board)
        trk.SetStart(P(cx_mm + t["x1"], cy_mm + t["y1"]))
        trk.SetEnd(P(cx_mm + t["x2"], cy_mm + t["y2"]))
        trk.SetWidth(MM(t["width"]))
        trk.SetLayer(getattr(pcbnew, LAYER_NAME_TO_PCBNEW[t["layer"]]))
        trk.SetNet(net)
        board.Add(trk)

    for v in geom["vias"]:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(P(cx_mm + v["x"], cy_mm + v["y"]))
        via.SetWidth(pcbnew.F_Cu, MM(v["size"]))
        via.SetDrill(MM(v["drill"]))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNet(net)
        board.Add(via)

    t_in = geom["terminals_rel_mm"]["p_in"]
    t_out = geom["terminals_rel_mm"]["p_out"]
    return {
        "p_in": (round(cx_mm + t_in["x"], 4), round(cy_mm + t_in["y"], 4)),
        "p_out": (round(cx_mm + t_out["x"], 4), round(cy_mm + t_out["y"], 4)),
    }


def add_4x4_array_to_pcbnew_board(
    board,
    geom: Optional[Dict[str, object]] = None,
    net_prefix: str = "CH",
    net_suffix: str = "_COIL",
) -> List[Dict[str, object]]:
    """Drop the full 4x4 array (16 coils) into a pcbnew.BOARD at the exact consolidated 8L cell centers."""
    if geom is None:
        geom = load_geometry()
    placed = []
    for cell in geom["array_4x4_cells"]:
        ch = cell["ch"]
        net_name = f"{net_prefix}{ch:02d}{net_suffix}"
        terms = add_coil_to_pcbnew_board(board, cell["cx_mm"], cell["cy_mm"], net_name, geom)
        placed.append({"ch": ch, "net": net_name, **terms})
    return placed


def _terminal_fp_sexpr(ref: str, x_mm: float, y_mm: float, net_id: int, net_name: str) -> str:
    return "\n".join([
        f'  (footprint "Coil_Term_Pad" (layer "B.Cu") (at {x_mm:.4f} {y_mm:.4f}) (uuid "{_uid()}")',
        f'    (property "Reference" "{ref}" (at 0 -1.5 0) (layer "B.SilkS") (hide yes) (uuid "{_uid()}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'    (property "Value" "TERM" (at 0 1.5 0) (layer "B.Fab") (hide yes) (uuid "{_uid()}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '    (attr smd)',
        f'    (pad "1" smd roundrect (at 0 0) (size 2.4000 1.0000) (layers "B.Cu" "B.Paste" "B.Mask") (roundrect_rratio 0.2) (net {net_id} "{net_name}") (uuid "{_uid()}"))',
        '  )',
    ])


def _stackup_8l_sexpr(geom: Dict[str, object]) -> List[str]:
    st = geom["stackup_8l"]
    diels = st["dielectrics_mm"]
    cu_names = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "In6.Cu", "B.Cu"]
    lines = [
        '    (stackup',
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Paste" (type "Top Solder Paste"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.015))',
    ]
    for i, lname in enumerate(cu_names):
        lines.append(f'      (layer "{lname}" (type "copper") (thickness 0.07))')
        if i < len(diels):
            mat_type = "prepreg" if (i % 2 == 0) else "core"
            lines.append(
                f'      (layer "dielectric {i+1}" (type "{mat_type}") (thickness {diels[i]:.4f}) '
                f'(material "FR4") (epsilon_r 4.2) (loss_tangent 0.018))'
            )
    lines.extend([
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.015))',
        '      (layer "B.Paste" (type "Bottom Solder Paste"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        '      (dielectric_constraints no)',
        '    )',
    ])
    return lines


def build_standalone_test_pcb(
    geom: Dict[str, object],
    out_pcb_path: str | Path,
    mode: str = "single",
) -> Path:
    """Write a complete KiCad 10 8-layer 2.0 mm 2 oz .kicad_pcb for DRC & 2.5D FVM verification."""
    out_pcb_path = Path(out_pcb_path)
    out_pro_path = out_pcb_path.with_suffix(".kicad_pro")

    if mode == "single":
        bw, bh = 70.0, 70.0
        placements = [(1, "CH01_COIL", 35.0, 35.0)]
    elif mode == "array":
        bw, bh = 280.0, 238.0
        placements = [(c["ch"], f"CH{c['ch']:02d}_COIL", c["cx_mm"], c["cy_mm"]) for c in geom["array_4x4_cells"]]
    else:
        raise ValueError(f"Unknown mode: {mode}")

    lines = [
        '(kicad_pcb',
        '  (version 20241229)',
        '  (generator "planar_engine")',
        '  (generator_version "0.5.0")',
        '  (general (thickness 2.0) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (4 "In1.Cu" signal)',
        '    (6 "In2.Cu" signal)',
        '    (8 "In3.Cu" signal)',
        '    (10 "In4.Cu" signal)',
        '    (12 "In5.Cu" signal)',
        '    (14 "In6.Cu" signal)',
        '    (2 "B.Cu" signal)',
        '    (9 "F.Adhes" user "F.Adhesive")',
        '    (11 "B.Adhes" user "B.Adhesive")',
        '    (13 "F.Paste" user)',
        '    (15 "B.Paste" user)',
        '    (5 "F.SilkS" user "F.Silkscreen")',
        '    (7 "B.SilkS" user "B.Silkscreen")',
        '    (1 "F.Mask" user)',
        '    (3 "B.Mask" user)',
        '    (25 "Edge.Cuts" user)',
        '    (31 "F.CrtYd" user "F.Courtyard")',
        '    (29 "B.CrtYd" user "B.Courtyard")',
        '    (35 "F.Fab" user)',
        '    (33 "B.Fab" user)',
        '  )',
        '  (setup',
    ]
    lines.extend(_stackup_8l_sexpr(geom))
    lines.extend([
        '    (pad_to_mask_clearance 0.04)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
        '  (net 0 "")',
    ])

    for net_id, net_name, _, _ in placements:
        lines.append(f'  (net {net_id} "{net_name}")')

    lines.append(
        f'  (gr_rect (start 0 0) (end {bw:.4f} {bh:.4f}) '
        f'(stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{_uid()}"))'
    )

    t_in = geom["terminals_rel_mm"]["p_in"]
    t_out = geom["terminals_rel_mm"]["p_out"]

    for net_id, net_name, cx, cy in placements:
        lines.append(_terminal_fp_sexpr(f"J{net_id}_IN", cx + t_in["x"], cy + t_in["y"], net_id, net_name))
        lines.append(_terminal_fp_sexpr(f"J{net_id}_OUT", cx + t_out["x"], cy + t_out["y"], net_id, net_name))

        for t in geom["tracks"]:
            lines.append(
                f'  (segment (start {cx + t["x1"]:.4f} {cy + t["y1"]:.4f}) '
                f'(end {cx + t["x2"]:.4f} {cy + t["y2"]:.4f}) '
                f'(width {t["width"]:.4f}) (layer "{t["layer"]}") (net {net_id}) (uuid "{_uid()}"))'
            )

        for v in geom["vias"]:
            lines.append(
                f'  (via (at {cx + v["x"]:.4f} {cy + v["y"]:.4f}) (size {v["size"]:.4f}) (drill {v["drill"]:.4f}) '
                f'(layers "F.Cu" "B.Cu") (net {net_id}) (uuid "{_uid()}"))'
            )

    lines.append(")")
    out_pcb_path.write_text("\n".join(lines) + "\n")

    pro_data = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.2,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.2,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.4,
                    "min_through_hole_diameter": 0.2,
                }
            }
        },
        "meta": {"filename": out_pro_path.name, "version": 3},
    }
    out_pro_path.write_text(json.dumps(pro_data, indent=2) + "\n")
    return out_pcb_path


def run_kicad_drc(pcb_path: Path) -> Dict[str, object]:
    drc_json = pcb_path.with_name(pcb_path.stem + "_drc.json")
    cmd = [
        KICAD_CLI, "pcb", "drc",
        "--severity-all",
        "--format", "json",
        "--output", str(drc_json),
        str(pcb_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    report = json.loads(drc_json.read_text()) if drc_json.exists() else {}
    violations = report.get("violations", [])
    unconnected = report.get("unconnected_items", [])
    errors = [v for v in violations if v.get("severity") == "error"]
    warnings = [v for v in violations if v.get("severity") == "warning"]
    return {
        "pcb": str(pcb_path),
        "drc_json": str(drc_json),
        "returncode": res.returncode,
        "errors": len(errors),
        "warnings": len(warnings),
        "unconnected": len(unconnected),
        "sample_violations": violations[:5],
    }


def self_test() -> None:
    geom = load_geometry()

    try:
        import pcbnew
        fp = pcbnew.FootprintLoad(str(SCRIPT_DIR), DEFAULT_MOD_FILE.stem)
        assert fp is not None, f"Failed to load {DEFAULT_MOD_FILE}"
        print(f"pcbnew.FootprintLoad OK: {fp.GetFPIDAsString()}, pads={fp.GetPadCount()}, graphics={len(list(fp.GraphicalItems()))}")
    except ImportError:
        print("Note: pcbnew not available in this interpreter; skipping FootprintLoad check.")

    single_pcb = build_standalone_test_pcb(geom, SCRIPT_DIR / "test_single_coil.kicad_pcb", mode="single")
    drc_single = run_kicad_drc(single_pcb)
    print("DRC single coil:", json.dumps(drc_single, indent=2))

    array_pcb = build_standalone_test_pcb(geom, SCRIPT_DIR / "test_4x4_array.kicad_pcb", mode="array")
    drc_array = run_kicad_drc(array_pcb)
    print("DRC 4x4 array:", json.dumps(drc_array, indent=2))

    assert drc_single["errors"] == 0 and drc_single["unconnected"] == 0, f"Single-coil DRC failed: {drc_single}"
    assert drc_array["errors"] == 0 and drc_array["unconnected"] == 0, f"4x4 array DRC failed: {drc_array}"
    print("ALL DRC SELF-TESTS PASSED (0 errors, 0 unconnected)!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import optimized 6L 2 oz coil into KiCad 10 PCB")
    parser.add_argument("--self-test", action="store_true", help="Build test boards and run kicad-cli DRC")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        parser.print_help()
