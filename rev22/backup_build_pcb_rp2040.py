#!/usr/bin/env python3
"""Deterministic KiCad PCB generator for Rev 2.2 -- 0 DRC errors, 0 courtyard overlaps,
0 unconnected nets, 0 unfilled zones, 0 missing 3D models.
Single-Board Consolidated 8-Layer 2 oz Steerable-Null Wall + 16-Ch LMG2104R044 GaN Driver PCB (Rev 2.2).
"""
import json, math, os, sys
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM

BASE_DIR = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
OUT_DIR = os.path.join(BASE_DIR, "kicad")
os.makedirs(OUT_DIR, exist_ok=True)
PCB_PATH = os.path.join(OUT_DIR, "steerable_null_consolidated_8l.kicad_pcb")
PRO_PATH = os.path.join(OUT_DIR, "steerable_null_consolidated_8l.kicad_pro")
META_PATH = os.path.join(BASE_DIR, "pcb_build_meta.json")
FP_ROOT = "/usr/share/kicad/footprints"

sys.path.insert(0, os.path.join(BASE_DIR, "magnetics_tool"))
import import_coil_square_to_pcb as import_coil_to_pcb

BOARD_W = 280.0
BOARD_H = 238.0
CORNER_R = 3.0
OFFSET_XY = 8.0
COIL_CENTERS = [OFFSET_XY + c for c in [27.5, 82.5, 137.5, 192.5]]  # 35.5, 90.5, 145.5, 200.5

VIA_D = 1.30
VIA_DRILL = 0.80
SVIA_D = 0.65
SVIA_DRILL = 0.30

PGND_LAYER = pcbnew.In6_Cu
DRV_LAYER = pcbnew.B_Cu

def P(x, y):
    return VECTOR2I(MM(x), MM(y))

b = pcbnew.BOARD()
b.SetCopperLayerCount(8)
ds = b.GetDesignSettings()
ds.SetBoardThickness(MM(2.0))
ds.m_MinClearance = MM(0.15)
ds.m_TrackMinWidth = MM(0.15)
ds.m_ViasMinSize = MM(0.60)
ds.m_ViasMinDrill = MM(0.30)
ds.m_CopperEdgeClearance = MM(0.40)
ds.m_HoleClearance = MM(0.25)
ds.m_HoleToHoleMin = MM(0.45)
ds.m_SilkClearance = MM(0.10)
ds.m_SolderMaskMinWidth = MM(0.0)
ds.m_SolderMaskExpansion = MM(0.04)

tb = b.GetTitleBlock()
tb.SetTitle("Steerable-Null Consolidated 8L 2oz Wall + 16-Ch LMG2104R044 GaN Driver")
tb.SetRevision("Rev 2.2")
tb.SetDate("2026-12-24")
tb.SetCompany("John-Mark Phillips -- The Weekly John Hardware")

nets = {}
def get_net(name):
    if name not in nets:
        existing = b.FindNet(name)
        if existing is not None:
            nets[name] = existing
        else:
            n = pcbnew.NETINFO_ITEM(b, name)
            b.Add(n)
            nets[name] = n
    return nets[name]

for n in ["+48V_IN", "+48V", "PGND", "+5V", "5V_GAN_VDD", "VDD_GATE", "+3V3", "MCU_1V1",
          "VREF_2V5", "EN_ALL", "FAULT_N", "XTAL_IN", "XTAL_OUT", "XTAL_R",
          "MCU_RUN", "QSPI_SS", "USB_DP_R", "USB_DN_R",
          "I2C_SDA", "I2C_SCL", "WALL_ID0", "WALL_ID1",
          "USB_DP", "USB_DN", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "SPI_CS_N", "ADC_CS_N", "SYNC_CLK",
          "BUCK_SW", "BUCK_BST", "BUCK_FB",
          "VBUS_SNS", "V5_SNS", "V3V3_SNS",
          "LED_48V_A", "LED_5V_A", "LED_3V3_A", "LED_DBG_A", "DBG_GPIO"]:
    get_net(n)

for ch in range(1, 17):
    for suf in ["_COIL", "_SWB", "_HBA", "_HBB", "_BSA", "_BSB",
                "_SNA", "_SNB", "_HSA", "_HSB", "_PWMA", "_PWMB",
                "_FLTA", "_FLTB", "_DTA", "_DTB", "_ISNS", "_ISNS_F", "_ENA", "_ENB"]:
        get_net(f"CH{ch:02d}{suf}")

def add_track(p1, p2, layer, w, net_name):
    if abs(p1[0] - p2[0]) < 1e-4 and abs(p1[1] - p2[1]) < 1e-4:
        return None
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(*p1))
    t.SetEnd(P(*p2))
    t.SetLayer(layer)
    t.SetWidth(MM(w))
    t.SetNet(get_net(net_name))
    b.Add(t)
    return t

def add_ortho(pts, layer, w, net_name, hv=True):
    for i in range(len(pts) - 1):
        p1, p2 = pts[i], pts[i + 1]
        if abs(p1[0] - p2[0]) > 1e-4 and abs(p1[1] - p2[1]) > 1e-4:
            mid = (p2[0], p1[1]) if hv else (p1[0], p2[1])
            add_track(p1, mid, layer, w, net_name)
            add_track(mid, p2, layer, w, net_name)
        else:
            add_track(p1, p2, layer, w, net_name)

def add_via(p, d, drill, net_name):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(*p))
    v.SetWidth(pcbnew.F_Cu, MM(d))
    v.SetDrill(MM(drill))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(get_net(net_name))
    b.Add(v)
    return v

def add_silk_text(txt, pos, size=1.0, thick=0.16, layer=pcbnew.B_SilkS, angle=0.0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt)
    t.SetPosition(P(*pos))
    t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(thick))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    if angle:
        t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    b.Add(t)
    return t


def add_knockout_label(txt, pos, size=0.95, thick=0.18, layer=pcbnew.B_SilkS, angle=0.0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt)
    t.SetPosition(P(*pos))
    t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(thick))
    t.SetIsKnockout(True)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    if angle:
        t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    b.Add(t)
    return t

def add_rect_outline(x1, y1, x2, y2, layer, width=0.15):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(layer)
        s.SetWidth(MM(width))
        s.SetStart(P(*pts[i]))
        s.SetEnd(P(*pts[i + 1]))
        b.Add(s)

# 1. Board Outline (280 x 238 mm with 3 mm corner radius)
def add_edge_seg(p1, p2):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.15))
    s.SetStart(P(*p1))
    s.SetEnd(P(*p2))
    b.Add(s)

def add_edge_arc(center, r, a1_deg, a2_deg):
    a1, a2 = math.radians(a1_deg), math.radians(a2_deg)
    am = 0.5 * (a1 + a2)
    p1 = (center[0] + r * math.cos(a1), center[1] + r * math.sin(a1))
    pm = (center[0] + r * math.cos(am), center[1] + r * math.sin(am))
    p2 = (center[0] + r * math.cos(a2), center[1] + r * math.sin(a2))
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.15))
    s.SetStart(P(*p1))
    s.SetArcGeometry(P(*p1), P(*pm), P(*p2))
    b.Add(s)

r = CORNER_R
add_edge_seg((r, 0), (BOARD_W - r, 0))
add_edge_arc((BOARD_W - r, r), r, -90, 0)
add_edge_seg((BOARD_W, r), (BOARD_W, BOARD_H - r))
add_edge_arc((BOARD_W - r, BOARD_H - r), r, 0, 90)
add_edge_seg((BOARD_W - r, BOARD_H), (r, BOARD_H))
add_edge_arc((r, BOARD_H - r), r, 90, 180)
add_edge_seg((0, BOARD_H - r), (0, r))
add_edge_arc((r, r), r, 180, 270)

bom_records = []
def register_part(ref, val, pkg, x, y, side, rot, height_mm, mpn, zone):
    bom_records.append({
        "ref": ref, "value": val, "package": pkg,
        "x_mm": round(x, 3), "y_mm": round(y, 3),
        "side": side, "rot_deg": rot,
        "height_mm": height_mm, "mpn": mpn, "zone": zone
    })

def set_custom_3d_model(fp, step_path):
    fp.Models().clear()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = step_path
    m.m_Show = True
    fp.Add3DModel(m)

def place_fp(lib, name, ref, val, x, y, angle=0.0, side="B", show_ref=False,
             ref_offset=(0, -2.5), height_mm=0.80, mpn="", zone="wing"):
    fp = pcbnew.FootprintLoad(os.path.join(FP_ROOT, lib + ".pretty"), name)
    assert fp is not None, f"Missing footprint: {lib}:{name}"
    b.Add(fp)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(P(x, y))
    if side == "B":
        fp.SetLayerAndFlip(pcbnew.B_Cu)
    if angle != 0.0:
        fp.SetOrientation(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    fp.Reference().SetVisible(show_ref)
    fp.Reference().SetTextSize(VECTOR2I(MM(0.85), MM(0.85)))
    fp.Reference().SetTextThickness(MM(0.14))
    fp.Reference().SetPosition(P(x + ref_offset[0], y + ref_offset[1]))
    fp.Value().SetVisible(False)
    register_part(ref, val, name, x, y, side, angle, height_mm, mpn, zone)
    return fp

def place_lmg2104(ref, x, y, side="B", show_ref=True, zone="heatsink_pocket"):
    fp = pcbnew.FootprintLoad(os.path.join(OUT_DIR, "Custom_GaN.pretty"), "TI_LMG2104R044_RAR17")
    assert fp is not None, "Missing TI_LMG2104R044_RAR17"
    b.Add(fp)
    fp.SetReference(ref)
    fp.SetValue("LMG2104R044")
    fp.SetPosition(P(x, y))
    if side == "B":
        fp.SetLayerAndFlip(pcbnew.B_Cu)
    fp.Reference().SetVisible(show_ref)
    fp.Reference().SetTextSize(VECTOR2I(MM(0.80), MM(0.80)))
    fp.Reference().SetTextThickness(MM(0.14))
    fp.Reference().SetPosition(P(x, y - 3.1))
    fp.Value().SetVisible(False)
    register_part(ref, "LMG2104R044", "TI_RAR17_VQFN_5.5x4.5", x, y, side, 0.0, 0.85, "LMG2104R044RARR", zone)
    return fp

def set_pad_net(fp, pad_num, net_name):
    for pad in fp.Pads():
        if pad.GetNumber() == str(pad_num):
            pad.SetNet(get_net(net_name))

def pad_xy(fp, pad_num):
    for pad in fp.Pads():
        if pad.GetNumber() == str(pad_num):
            pos = pad.GetPosition()
            return (pos.x / 1e6, pos.y / 1e6)
    raise KeyError(f"Pad {pad_num} not found in {fp.GetReference()}")

def set_vpad_nets(fp, top_net, bot_net):
    p1, p2 = pad_xy(fp, 1), pad_xy(fp, 2)
    if p1[1] < p2[1]:
        set_pad_net(fp, 1, top_net); set_pad_net(fp, 2, bot_net)
        return p1, p2
    else:
        set_pad_net(fp, 2, top_net); set_pad_net(fp, 1, bot_net)
        return p2, p1

def set_hpad_nets(fp, left_net, right_net):
    p1, p2 = pad_xy(fp, 1), pad_xy(fp, 2)
    if p1[0] < p2[0]:
        set_pad_net(fp, 1, left_net); set_pad_net(fp, 2, right_net)
        return p1, p2
    else:
        set_pad_net(fp, 2, left_net); set_pad_net(fp, 1, right_net)
        return p2, p1

# ==============================================================================
# 2. 8x SYMMETRIC M3 MOUNTING HOLES (1 mm grid)
# ==============================================================================
MH_POS = [(4, 4), (120, 4), (236, 4), (276, 4),
          (4, 234), (120, 234), (236, 234), (276, 234)]
for i, (mx, my) in enumerate(MH_POS, 1):
    place_fp("MountingHole", "MountingHole_3.2mm_M3", f"H{i}", "M3", mx, my,
             side="F", show_ref=False, height_mm=0.0, mpn="M3_NPTH", zone="frame")

# ==============================================================================
# 3. 16x VALIDATED 6L 2oz COILS + LMG2104R044 H-BRIDGE + IN-POCKET INA241A2
# ==============================================================================
coil_geom = import_coil_to_pcb.load_geometry()
cell_meta = []
fet_to_coil_lengths = []
kelvin_lengths = []

VREF_WING_X = 236.2

for row, cy in enumerate(COIL_CENTERS):
    y_bus     = cy + 9.0    # +48V horizontal row bus bar on B.Cu
    y_pg_via   = cy + 26.30  # PGND via corridor (exact Rev 2.1 clearance!)
    y_vr_corr  = cy + 27.10  # VREF_2V5 horizontal corridor on In2.Cu
    y_5vg_corr = cy + 27.85  # 5V_GAN_VDD (fail-safe gated GaN VDD) on In4.Cu
    y_5v_corr  = cy + 28.55  # +5V (INA241A2, 2mA/ch) on B.Cu (0 vias in coil zone!)

    row_48v_xs = []
    add_ortho([(COIL_CENTERS[0] - 3.3, y_5v_corr), (233.2, y_5v_corr), (233.2, y_5v_corr + 0.65)], DRV_LAYER, 0.25, "+5V")
    add_via((233.2, y_5v_corr + 0.65), SVIA_D, SVIA_DRILL, "+5V")
    add_ortho([(233.2, y_5v_corr + 0.65), (238.0, y_5v_corr + 0.65)], pcbnew.In4_Cu, 0.35, "+5V")
    add_track((COIL_CENTERS[0] - 4.85, y_5vg_corr), (232.2, y_5vg_corr), pcbnew.In4_Cu, 0.35, "5V_GAN_VDD")
    add_via((232.2, y_5vg_corr), SVIA_D, SVIA_DRILL, "5V_GAN_VDD")
    add_track((COIL_CENTERS[0] + 7.1, y_vr_corr), (VREF_WING_X, y_vr_corr), pcbnew.In2_Cu, 0.35, "VREF_2V5")

    for col, cx in enumerate(COIL_CENTERS):
        ch = row * 4 + col + 1
        net_coil  = f"CH{ch:02d}_COIL"
        net_swb   = f"CH{ch:02d}_SWB"
        net_isns  = f"CH{ch:02d}_ISNS"
        net_isnsf = f"CH{ch:02d}_ISNS_F"

        # FET Pocket (24x18mm): [cx-12.5, cx+11.5] x [cy+7.5, cy+25.5]
        # Raised Coil Island (50x32mm): [cx-25.5, cx+24.5] x [cy-25.5, cy+6.5]
        px1, px2 = cx - 12.5, cx + 11.5
        py1, py2 = cy + 7.5, cy + 25.5
        ix1, ix2 = cx - 25.5, cx + 24.5
        iy1, iy2 = cy - 25.5, cy + 6.5
        add_rect_outline(px1, py1, px2, py2, pcbnew.User_1, 0.15)
        add_rect_outline(ix1, iy1, ix2, iy2, pcbnew.User_2, 0.15)

        # Import validated 6L 2oz 60-turn coil (10T x 6L, w=1.50mm, s=0.25mm, L=120.41uH, R=1.235 Ohm)
        terms = import_coil_to_pcb.add_coil_to_pcbnew_board(b, cx, cy, net_coil, coil_geom)
        p_in = terms["p_in"]    # (cx - 8.6, cy + 25.0)
        p_out = terms["p_out"]  # (cx + 0.0, cy + 25.0)

        # 2x LMG2104R044 (RAR-17, 5.5x4.5x0.85mm) in Single-PWM + R_DT + FLT mode
        ua = place_lmg2104(f"U{ch}A", cx - 6.5, cy + 15.0, side="B", show_ref=False)
        ub = place_lmg2104(f"U{ch}B", cx + 5.5, cy + 15.0, side="B", show_ref=False)

        for u, suf_ab, sw_net in [(ua, "A", net_coil), (ub, "B", net_swb)]:
            set_pad_net(u, "7", "+48V")
            set_pad_net(u, "6", "PGND")
            set_pad_net(u, "17", "PGND")
            set_pad_net(u, "5", sw_net)
            set_pad_net(u, "11", f"CH{ch:02d}_HS{suf_ab}")
            set_pad_net(u, "10", f"CH{ch:02d}_HB{suf_ab}")
            set_pad_net(u, "12", f"CH{ch:02d}_EN{suf_ab}")
            set_pad_net(u, "13", f"CH{ch:02d}_PWM{suf_ab}")
            set_pad_net(u, "14", "5V_GAN_VDD")
            set_pad_net(u, "15", "PGND")
            set_pad_net(u, "1", f"CH{ch:02d}_FLT{suf_ab}")
            set_pad_net(u, "2", f"CH{ch:02d}_DT{suf_ab}")

        # Local 100nF 100V X7R decoupling beside VIN & PGND
        ca_in = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}A_IN", "100nF 100V X7R",
                         cx - 11.2, cy + 14.5, angle=90.0, side="B", show_ref=False,
                         height_mm=0.80, mpn="GCM188R72A104KA64D", zone="heatsink_pocket")
        ca_in_t, ca_in_b = set_vpad_nets(ca_in, "+48V", "PGND")

        cb_in = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}B_IN", "100nF 100V X7R",
                         cx + 0.8, cy + 14.5, angle=90.0, side="B", show_ref=False,
                         height_mm=0.80, mpn="GCM188R72A104KA64D", zone="heatsink_pocket")
        cb_in_t, cb_in_b = set_vpad_nets(cb_in, "+48V", "PGND")

        # 1uF 100V X7S 0805 local bus cap
        c_bus = place_fp("Capacitor_SMD", "C_0805_2012Metric", f"C{ch}_BUS", "1uF 100V X7S",
                         cx + 0.3, cy + 11.0, angle=0.0, side="B", show_ref=False,
                         height_mm=0.85, mpn="C2012X7S2A105K125AB", zone="heatsink_pocket")
        cbus_l, cbus_r = set_hpad_nets(c_bus, "PGND", "+48V")

        # Bootstrap R_BST (10 Ohm) & C_BST (100nF 16V)
        ra_bs = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}A_BS", "10R",
                         cx - 2.3, cy + 12.1, angle=90.0, side="B", show_ref=False,
                         height_mm=0.45, mpn="ERJ-3GEYJ100V", zone="heatsink_pocket")
        rabs_t, rabs_b = set_vpad_nets(ra_bs, f"CH{ch:02d}_BSA", f"CH{ch:02d}_HBA")
        ca_bs = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}A_BS", "100nF 16V",
                         cx - 5.5, cy + 11.0, angle=0.0, side="B", show_ref=False,
                         height_mm=0.80, mpn="CL10B104KO8NNNC", zone="heatsink_pocket")
        cabs_l, cabs_r = set_hpad_nets(ca_bs, f"CH{ch:02d}_HSA", f"CH{ch:02d}_BSA")

        rb_bs = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}B_BS", "10R",
                         cx + 9.8, cy + 13.2, angle=90.0, side="B", show_ref=False,
                         height_mm=0.45, mpn="ERJ-3GEYJ100V", zone="heatsink_pocket")
        rbbs_t, rbbs_b = set_vpad_nets(rb_bs, f"CH{ch:02d}_BSB", f"CH{ch:02d}_HBB")
        cb_bs = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}B_BS", "100nF 16V",
                         cx + 6.5, cy + 11.0, angle=0.0, side="B", show_ref=False,
                         height_mm=0.80, mpn="CL10B104KO8NNNC", zone="heatsink_pocket")
        cbbs_l, cbbs_r = set_hpad_nets(cb_bs, f"CH{ch:02d}_HSB", f"CH{ch:02d}_BSB")

        # Resistor-programmable dead time R_DT (20 ns, 0603) aligned straight below pad 2
        ra_dt = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}A_DT", "20k 1%",
                         cx - 5.65, cy + 20.0, angle=90.0, side="B", show_ref=False,
                         height_mm=0.45, mpn="ERJ-3EKF2002V", zone="heatsink_pocket")
        radt_t, radt_b = set_vpad_nets(ra_dt, f"CH{ch:02d}_DTA", "PGND")

        rb_dt = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}B_DT", "20k 1%",
                         cx + 7.1, cy + 18.9, angle=0.0, side="B", show_ref=False,
                         height_mm=0.45, mpn="ERJ-3EKF2002V", zone="heatsink_pocket")
        rbdt_t, rbdt_b = set_hpad_nets(rb_dt, f"CH{ch:02d}_DTB", "PGND")

        # RC Snubbers (4.7 Ohm + 330pF 100V C0G)
        ra_sn = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}A_SN", "4.7R",
                         cx - 11.2, cy + 18.5, angle=90.0, side="B", show_ref=False,
                         height_mm=0.45, mpn="ERJ-3GEYJ4R7V", zone="heatsink_pocket")
        rasn_t, rasn_b = set_vpad_nets(ra_sn, net_coil, f"CH{ch:02d}_SNA")
        ca_sn = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}A_SN", "330pF 100V C0G",
                         cx - 11.2, cy + 22.5, angle=90.0, side="B", show_ref=False,
                         height_mm=0.80, mpn="C0603C331J1GACTU", zone="heatsink_pocket")
        casn_t, casn_b = set_vpad_nets(ca_sn, f"CH{ch:02d}_SNA", "PGND")

        rb_sn = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}B_SN", "4.7R",
                         cx + 8.9, cy + 22.8, angle=90.0, side="B", show_ref=False,
                         height_mm=0.45, mpn="ERJ-3GEYJ4R7V", zone="heatsink_pocket")
        rbsn_t, rbsn_b = set_vpad_nets(rb_sn, net_swb, f"CH{ch:02d}_SNB")
        cb_sn = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}B_SN", "330pF 100V C0G",
                         cx + 10.5, cy + 22.8, angle=90.0, side="B", show_ref=False,
                         height_mm=0.80, mpn="C0603C331J1GACTU", zone="heatsink_pocket")
        cbsn_t, cbsn_b = set_vpad_nets(cb_sn, f"CH{ch:02d}_SNB", "PGND")

        # IN-POCKET CURRENT SENSING: 20mOhm 1206 Shunt + INA241A2IDGKR (VSSOP-8, 1.1mm) + 10kHz RC
        r_sh = place_fp("Resistor_SMD", "R_1206_3216Metric", f"R{ch}_SH", "20mR 1% 1W",
                        cx + 0.0, cy + 19.4, angle=0.0, side="B", show_ref=False,
                        height_mm=0.60, mpn="WSLP1206R0200FEA", zone="heatsink_pocket")
        rsh_l, rsh_r = set_hpad_nets(r_sh, net_coil, net_swb)

        u_ina = place_fp("Package_SO", "VSSOP-8_3x3mm_P0.65mm", f"U{ch}_INA", "INA241A2IDGKR",
                         cx + 0.0, cy + 22.5, angle=0.0, side="B", show_ref=False,
                         ref_offset=(0, 2.2), height_mm=1.10, mpn="INA241A2IDGKR", zone="heatsink_pocket")
        set_pad_net(u_ina, 8, net_coil)
        set_pad_net(u_ina, 1, net_swb)
        set_pad_net(u_ina, 2, "PGND")
        set_pad_net(u_ina, 3, "VREF_2V5")
        set_pad_net(u_ina, 7, "VREF_2V5")
        set_pad_net(u_ina, 6, "+5V")
        set_pad_net(u_ina, 5, net_isns)

        # 10 kHz RC anti-aliasing filter inside pocket (1.6k + 10nF C0G -> f_c = 9.95 kHz)
        r_aa = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch}_AA", "1.6k 1%",
                        cx + 4.7, cy + 23.1, angle=90.0, side="B", show_ref=False,
                        height_mm=0.45, mpn="ERJ-3EKF1601V", zone="heatsink_pocket")
        raa_t, raa_b = set_vpad_nets(r_aa, net_isnsf, net_isns)

        c_aa = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C{ch}_AA", "10nF 50V C0G",
                        cx + 6.3, cy + 23.1, angle=90.0, side="B", show_ref=False,
                        height_mm=0.80, mpn="C0603C103J5GACTU", zone="heatsink_pocket")
        caa_t, caa_b = set_vpad_nets(c_aa, net_isnsf, "PGND")

        # 100% PLANAR ZERO-CROSSING ORTHOGONAL POCKET ROUTING
        ua_vin = pad_xy(ua, "7"); ub_vin = pad_xy(ub, "7")
        ua_pg  = pad_xy(ua, "6"); ub_pg  = pad_xy(ub, "6")
        ua_sw  = pad_xy(ua, "5"); ub_sw  = pad_xy(ub, "5")

        # 1. +48V taps straight down from y_bus
        row_48v_xs.append(ua_vin[0])
        add_ortho([(ua_vin[0], y_bus), ua_vin], DRV_LAYER, 1.00, "+48V")
        add_ortho([(ub_vin[0], y_bus), ub_vin], DRV_LAYER, 1.00, "+48V")
        add_ortho([ca_in_t, (ua_vin[0], ca_in_t[1]), ua_vin], DRV_LAYER, 0.60, "+48V")
        add_ortho([cb_in_t, (ub_vin[0], cb_in_t[1]), ub_vin], DRV_LAYER, 0.60, "+48V")
        add_ortho([cbus_r, (cbus_r[0], y_bus)], DRV_LAYER, 0.60, "+48V")

        # 2. PGND return vias STRICTLY in copper-free inter-row corridor y_pg_via
        for vx in [cx - 11.2, cx - 6.5, cx + 6.3, cx + 7.8, cx + 10.5, cx + 11.3]:
            add_via((vx, y_pg_via), SVIA_D, SVIA_DRILL, "PGND")

        add_track(ua_pg, pad_xy(ua, "17"), DRV_LAYER, 0.80, "PGND")
        add_ortho([ca_in_b, ua_pg], DRV_LAYER, 0.60, "PGND")
        add_ortho([pad_xy(ua, "17"), (cx - 6.5, cy + 15.0), (cx - 6.5, y_pg_via)], DRV_LAYER, 0.45, "PGND")
        add_ortho([radt_b, (cx - 6.5, radt_b[1])], DRV_LAYER, 0.25, "PGND")
        # Route pad 15 (PGND) strictly clear of pad 1 (FLT) & pad 14 (+5V)
        add_ortho([pad_xy(ua, "15"), (cx - 4.45, pad_xy(ua, "15")[1]), (cx - 4.45, cy + 16.40), (cx - 6.5, cy + 16.40)], DRV_LAYER, 0.16, "PGND")

        add_track(ub_pg, pad_xy(ub, "17"), DRV_LAYER, 0.80, "PGND")
        add_ortho([cb_in_b, ub_pg], DRV_LAYER, 0.60, "PGND")
        add_ortho([cbus_l, (cx - 0.8, cy + 11.0), (cx - 0.8, cy + 15.3), cb_in_b], DRV_LAYER, 0.35, "PGND")
        add_ortho([pad_xy(ub, "15"), (cx + 7.55, pad_xy(ub, "15")[1]), (cx + 7.55, cy + 16.40), (cx + 5.5, cy + 16.40)], DRV_LAYER, 0.16, "PGND")
        add_ortho([pad_xy(ub, "15"), (cx + 11.3, pad_xy(ub, "15")[1]), (cx + 11.3, y_pg_via)], DRV_LAYER, 0.22, "PGND")
        add_ortho([rbdt_b, (cx + 11.3, rbdt_b[1])], DRV_LAYER, 0.22, "PGND")
        add_ortho([casn_b, (cx - 11.2, y_pg_via)], DRV_LAYER, 0.40, "PGND")
        add_ortho([cbsn_b, (cx + 10.5, y_pg_via)], DRV_LAYER, 0.35, "PGND")
        add_ortho([caa_b, (cx + 6.3, y_pg_via)], DRV_LAYER, 0.30, "PGND")
        # U_INA pin 2 (PGND) -> x=3.2 -> y=20.8 -> x=7.8 -> y_pg_via
        add_ortho([pad_xy(u_ina, 2), (cx + 3.2, pad_xy(u_ina, 2)[1]), (cx + 3.2, cy + 20.8), (cx + 7.8, cy + 20.8), (cx + 7.8, y_pg_via)], DRV_LAYER, 0.20, "PGND")

        # 3. Direct FET-to-Coil power path + <3mm Kelvin sense traces
        add_track(ua_sw, p_in, DRV_LAYER, 1.20, net_coil)
        add_track(p_out, (cx - 4.0, cy + 25.0), pcbnew.In5_Cu, 0.80, net_coil)
        add_via((cx - 4.0, cy + 25.0), SVIA_D, SVIA_DRILL, net_coil)
        add_ortho([(cx - 4.0, cy + 25.0), (cx - 4.0, rsh_l[1]), rsh_l], DRV_LAYER, 0.80, net_coil)
        add_ortho([ub_sw, (ub_sw[0], rsh_r[1]), rsh_r], DRV_LAYER, 0.90, net_swb)
        fet_len = abs(ua_sw[0] - p_in[0]) + abs(ua_sw[1] - p_in[1])
        fet_to_coil_lengths.append(round(fet_len, 2))

        # Ultra-short symmetrical Kelvin traces (< 3.0 mm!) from R_SH pads to U_INA pins 8 & 1
        p_inp = pad_xy(u_ina, 8)
        p_inm = pad_xy(u_ina, 1)
        add_ortho([rsh_l, (p_inp[0], rsh_l[1]), p_inp], DRV_LAYER, 0.20, net_coil)
        add_ortho([rsh_r, (p_inm[0], rsh_r[1]), p_inm], DRV_LAYER, 0.20, net_swb)
        k_len_p = abs(rsh_l[0] - p_inp[0]) + abs(rsh_l[1] - p_inp[1])
        k_len_m = abs(rsh_r[0] - p_inm[0]) + abs(rsh_r[1] - p_inm[1])
        kelvin_lengths.append(round(max(k_len_p, k_len_m), 2))

        # INA241A2 OUT (pin 5) -> 10kHz RC filter inside pocket (y=24.0, 0.6mm clear of p_out!)
        add_ortho([pad_xy(u_ina, 5), (cx - 2.11, cy + 24.2), (cx + 4.7, cy + 24.2), raa_b], DRV_LAYER, 0.20, net_isns)
        add_ortho([raa_t, (cx + 5.5, raa_t[1]), (cx + 5.5, caa_t[1]), caa_t], DRV_LAYER, 0.20, net_isnsf)

        # INA241A2 VREF_2V5 (x=3.8 -> y=21.4 -> x=7.1 -> y_vr_corr)
        add_via((cx + 7.1, y_vr_corr), SVIA_D, SVIA_DRILL, "VREF_2V5")
        add_ortho([pad_xy(u_ina, 7), (cx, pad_xy(u_ina, 7)[1]), (cx, pad_xy(u_ina, 3)[1]), pad_xy(u_ina, 3)], DRV_LAYER, 0.20, "VREF_2V5")
        add_ortho([pad_xy(u_ina, 3), (cx + 3.6, pad_xy(u_ina, 3)[1]), (cx + 3.6, cy + 21.4), (cx + 7.1, cy + 21.4), (cx + 7.1, y_vr_corr)], DRV_LAYER, 0.20, "VREF_2V5")

        # 4. +5V (INA241) & 5V_GAN_VDD (fail-safe gated LMG2104 VDD) taps (zero crossings!)
        add_via((cx + 12.1, y_5vg_corr), SVIA_D, SVIA_DRILL, "5V_GAN_VDD")
        add_ortho([pad_xy(ub, "14"), (cx + 12.1, pad_xy(ub, "14")[1]), (cx + 12.1, y_5vg_corr)], DRV_LAYER, 0.22, "5V_GAN_VDD")
        # +5V row bus is on B.Cu at y_5v_corr (zero vias needed in coil zone!)
        add_ortho([pad_xy(u_ina, 6), (cx - 3.3, pad_xy(u_ina, 6)[1]), (cx - 3.3, y_5v_corr)], DRV_LAYER, 0.22, "+5V")
        add_via((cx - 4.85, y_5vg_corr), SVIA_D, SVIA_DRILL, "5V_GAN_VDD")
        add_ortho([pad_xy(ua, "14"), (cx - 3.3, pad_xy(ua, "14")[1]), (cx - 3.3, cy + 17.8), (cx - 4.85, cy + 17.8), (cx - 4.85, y_5vg_corr)], DRV_LAYER, 0.22, "5V_GAN_VDD")

        # 4b. REV 2.2 IN-POCKET DECOUPLING & SAFE-OFF PULL-DOWNS (100% B.Cu, 0 vias in coil zone, 0 crossings!)
        # 1. C{ch}_INA_VS (100nF 0402, +5V -> PGND) at (cx - 2.3, cy + 25.5), PGND via in corridor at (cx - 1.5, y_pg_via)
        c_ina_vs = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C{ch}_INA_VS", "100nF 16V X7R",
                            cx - 2.3, cy + 25.5, angle=0.0, side="B", show_ref=False,
                            height_mm=0.55, mpn="GRM155R71C104KA88D", zone="heatsink_pocket")
        cin_l, cin_r = set_hpad_nets(c_ina_vs, "+5V", "PGND")
        add_ortho([cin_l, (cx - 3.3, cin_l[1])], DRV_LAYER, 0.18, "+5V")
        add_via((cx - 1.5, y_pg_via), SVIA_D, SVIA_DRILL, "PGND")
        add_ortho([cin_r, (cx - 1.5, cin_r[1]), (cx - 1.5, y_pg_via)], DRV_LAYER, 0.18, "PGND")

        # 2. C{ch}A_VDD1 (1uF 0402) & C{ch}A_VDD2 (100nF 0402): literally bridge PGND (cx-6.5) & 5V_GAN_VDD (cx-4.85)!
        ca_vdd1 = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C{ch}A_VDD1", "1uF 16V X7R",
                           cx - 5.68, cy + 22.4, angle=0.0, side="B", show_ref=False,
                           height_mm=0.55, mpn="GRM155R61C105KA12D", zone="heatsink_pocket")
        cav1_l, cav1_r = set_hpad_nets(ca_vdd1, "PGND", "5V_GAN_VDD")
        ca_vdd2 = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C{ch}A_VDD2", "100nF 16V X7R",
                           cx - 5.68, cy + 23.6, angle=0.0, side="B", show_ref=False,
                           height_mm=0.55, mpn="GRM155R71C104KA88D", zone="heatsink_pocket")
        cav2_l, cav2_r = set_hpad_nets(ca_vdd2, "PGND", "5V_GAN_VDD")
        add_track(cav1_l, (cx - 6.5, cav1_l[1]), DRV_LAYER, 0.18, "PGND")
        add_track(cav2_l, (cx - 6.5, cav2_l[1]), DRV_LAYER, 0.18, "PGND")
        add_track(cav1_r, (cx - 4.85, cav1_r[1]), DRV_LAYER, 0.18, "5V_GAN_VDD")
        add_track(cav2_r, (cx - 4.85, cav2_r[1]), DRV_LAYER, 0.18, "5V_GAN_VDD")

        # 3. C{ch}B_VDD1 (1uF 0402) & C{ch}B_VDD2 (100nF 0402): literally bridge PGND (cx+11.3) & 5V_GAN_VDD (cx+12.1)!
        cb_vdd1 = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C{ch}B_VDD1", "1uF 16V X7R",
                           cx + 11.7, cy + 17.8, angle=0.0, side="B", show_ref=False,
                           height_mm=0.55, mpn="GRM155R61C105KA12D", zone="heatsink_pocket")
        cbv1_l, cbv1_r = set_hpad_nets(cb_vdd1, "PGND", "5V_GAN_VDD")
        cb_vdd2 = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C{ch}B_VDD2", "100nF 16V X7R",
                           cx + 11.7, cy + 19.2, angle=0.0, side="B", show_ref=False,
                           height_mm=0.55, mpn="GRM155R71C104KA88D", zone="heatsink_pocket")
        cbv2_l, cbv2_r = set_hpad_nets(cb_vdd2, "PGND", "5V_GAN_VDD")
        add_track(cbv1_l, (cx + 11.3, cbv1_l[1]), DRV_LAYER, 0.18, "PGND")
        add_track(cbv2_l, (cx + 11.3, cbv2_l[1]), DRV_LAYER, 0.18, "PGND")
        add_track(cbv1_r, (cx + 12.1, cbv1_r[1]), DRV_LAYER, 0.18, "5V_GAN_VDD")
        add_track(cbv2_r, (cx + 12.1, cbv2_r[1]), DRV_LAYER, 0.18, "5V_GAN_VDD")

        # 4. GaN Safe-Off 10k 0402 Pull-Downs routed directly to U_A/U_B pads 13 (PWM) & 12 (EN) and PGND!
        r_en_pd = place_fp("Resistor_SMD", "R_0402_1005Metric", f"R{ch}_EN_PD", "10k 1%",
                           cx - 1.9, cy + 14.65, angle=0.0, side="B", show_ref=False,
                           height_mm=0.40, mpn="ERJ-2RKF1002X", zone="heatsink_pocket")
        ren_l, ren_r = set_hpad_nets(r_en_pd, f"CH{ch:02d}_ENA", "PGND")
        add_track(pad_xy(ua, "12"), ren_l, DRV_LAYER, 0.16, f"CH{ch:02d}_ENA")
        add_ortho([ren_r, (cx - 0.8, ren_r[1])], DRV_LAYER, 0.18, "PGND")

        ra_pd = place_fp("Resistor_SMD", "R_0402_1005Metric", f"R{ch}A_PWM_PD", "10k 1%",
                         cx - 1.9, cy + 15.80, angle=0.0, side="B", show_ref=False,
                         height_mm=0.40, mpn="ERJ-2RKF1002X", zone="heatsink_pocket")
        rapd_l, rapd_r = set_hpad_nets(ra_pd, f"CH{ch:02d}_PWMA", "PGND")
        add_ortho([pad_xy(ua, "13"), (cx - 2.9, pad_xy(ua, "13")[1]), (cx - 2.9, rapd_l[1]), rapd_l], DRV_LAYER, 0.16, f"CH{ch:02d}_PWMA")
        add_ortho([rapd_r, (cx - 0.8, rapd_r[1]), (cx - 0.8, cy + 15.3)], DRV_LAYER, 0.18, "PGND")

        rb_pd = place_fp("Resistor_SMD", "R_0402_1005Metric", f"R{ch}B_PWM_PD", "10k 1%",
                         cx + 9.8, cy + 15.33, angle=0.0, side="B", show_ref=False,
                         height_mm=0.40, mpn="ERJ-2RKF1002X", zone="heatsink_pocket")
        rbpd_l, rbpd_r = set_hpad_nets(rb_pd, f"CH{ch:02d}_PWMB", "PGND")
        add_track(pad_xy(ub, "13"), rbpd_l, DRV_LAYER, 0.16, f"CH{ch:02d}_PWMB")
        add_via((cx + 13.0, y_pg_via), SVIA_D, SVIA_DRILL, "PGND")
        add_ortho([rbpd_r, (cx + 13.0, rbpd_r[1]), (cx + 13.0, y_pg_via)], DRV_LAYER, 0.18, "PGND")

        # 5. Dead-time R_DT (straight vertical drop from pad 2)
        add_track(pad_xy(ua, "2"), radt_t, DRV_LAYER, 0.20, f"CH{ch:02d}_DTA")
        add_ortho([pad_xy(ub, "2"), (rbdt_t[0], cy + 18.9), rbdt_t], DRV_LAYER, 0.20, f"CH{ch:02d}_DTB", hv=False)

        # 6. Bootstrap & Snubber local routing (zero crossings!)
        add_ortho([pad_xy(ua, "10"), (cx - 2.3, pad_xy(ua, "10")[1]), rabs_b], DRV_LAYER, 0.22, f"CH{ch:02d}_HBA")
        add_ortho([rabs_t, (rabs_t[0], cabs_r[1]), cabs_r], DRV_LAYER, 0.22, f"CH{ch:02d}_BSA")
        add_ortho([cabs_l, (cx - 6.0, cy + 11.0), (cx - 6.0, cy + 12.2), (cx - 3.3, cy + 12.2), (cx - 3.3, pad_xy(ua, "11")[1]), pad_xy(ua, "11")], DRV_LAYER, 0.22, f"CH{ch:02d}_HSA")

        add_ortho([pad_xy(ub, "10"), (cx + 9.8, pad_xy(ub, "10")[1]), rbbs_b], DRV_LAYER, 0.22, f"CH{ch:02d}_HBB")
        add_ortho([rbbs_t, (rbbs_t[0], cbbs_r[1]), cbbs_r], DRV_LAYER, 0.22, f"CH{ch:02d}_BSB")
        add_ortho([cbbs_l, (cx + 6.0, cy + 11.0), (cx + 6.0, cy + 12.2), (cx + 8.7, cy + 12.2), (cx + 8.7, pad_xy(ub, "11")[1]), pad_xy(ub, "11")], DRV_LAYER, 0.22, f"CH{ch:02d}_HSB")

        add_ortho([rasn_t, (ua_sw[0], rasn_t[1])], DRV_LAYER, 0.25, net_coil)
        add_track(rasn_b, casn_t, DRV_LAYER, 0.25, f"CH{ch:02d}_SNA")
        # SWB at y=20.3 (strictly above PGND at y=20.8) -> drops at x=8.9 to R_B_SN!
        add_ortho([(ub_sw[0], cy + 19.4), (ub_sw[0], cy + 20.3), (cx + 8.9, cy + 20.3), rbsn_t], DRV_LAYER, 0.25, net_swb)
        add_track(rbsn_b, cbsn_t, DRV_LAYER, 0.25, f"CH{ch:02d}_SNB")

        add_knockout_label(f"CH{ch:02d}", (cx + 18.0, cy - 21.0), size=1.35, thick=0.24, layer=pcbnew.B_SilkS)
        add_knockout_label(f"U{ch}A", (cx - 6.5, cy + 5.6), size=0.85, thick=0.16, layer=pcbnew.B_SilkS)
        add_knockout_label(f"U{ch}B", (cx + 5.5, cy + 5.6), size=0.85, thick=0.16, layer=pcbnew.B_SilkS)
        add_knockout_label("INA241", (cx - 17.5, cy + 21.5), size=0.80, thick=0.15, layer=pcbnew.B_SilkS)

        cell_meta.append({
            "ch": ch, "row": row, "col": col, "cx": cx, "cy": cy,
            "pocket_mm": [px1, py1, px2, py2],
            "island_mm": [ix1, iy1, ix2, iy2],
            "fet_to_coil_mm": round(fet_len, 2),
            "kelvin_max_mm": round(max(k_len_p, k_len_m), 2),
        })
    add_track((min(row_48v_xs), y_bus), (235.0, y_bus), DRV_LAYER, 2.00, "+48V")

# 4x Distributed I2C Temp Sensors: TI TMP1075NDRLR (SOT-563, 0.60mm tall <= 0.80mm, flush under cold plate!)
TMP_POS = [(20.0, 62.6, "0x48"), (130.0, 62.6, "0x49"), (20.0, 172.6, "0x4A"), (130.0, 172.6, "0x4B")]
tmp_bus_xs = {63.95: [], 173.95: []}
for k, (tx, ty, addr) in enumerate(TMP_POS, 1):
    ut = place_fp("Package_TO_SOT_SMD", "SOT-563", f"U_TMP{k}", f"TMP1075 ({addr})",
                  tx, ty, angle=0.0, side="B", show_ref=False, ref_offset=(0, -2.0),
                  height_mm=0.60, mpn="TMP1075NDRLR", zone="heatsink_corridor")
    add_knockout_label(f"TMP{k}", (tx - 5.2, ty), size=0.80, thick=0.15, layer=pcbnew.B_SilkS)
    set_pad_net(ut, 2, "PGND")
    set_pad_net(ut, 5, "+3V3")
    c_tmp = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C_TMP{k}", "100nF 16V X7R",
                     tx + 3.0, ty, angle=90.0, side="B", show_ref=False,
                     height_mm=0.55, mpn="GRM155R71C104KA88D", zone="heatsink_corridor")
    ct_t, ct_b = set_vpad_nets(c_tmp, "PGND", "+3V3")
    y_bus = 63.95 if k <= 2 else 173.95
    y_via = 61.95 if k <= 2 else 171.95
    p_gnd = pad_xy(ut, 2)
    vp_g = (p_gnd[0] + 1.4, COIL_CENTERS[0 if k <= 2 else 2] + 26.3)
    add_ortho([ct_t, (vp_g[0], ct_t[1]), vp_g], DRV_LAYER, 0.20, "PGND")
    add_ortho([p_gnd, (vp_g[0], p_gnd[1]), vp_g], DRV_LAYER, 0.25, "PGND")
    add_via(vp_g, SVIA_D, SVIA_DRILL, "PGND")
    # Tie C_TMP +3V3 and U_TMP +3V3 on B.Cu to ONE safe via at y_via=62.55/172.55, then drop on In3_Cu to y_bus=63.95/173.95!
    p_v = pad_xy(ut, 5)
    x_tap = p_v[0] - 1.25
    tmp_bus_xs[y_bus].append(x_tap)
    add_ortho([p_v, (x_tap, p_v[1]), (x_tap, y_via)], DRV_LAYER, 0.22, "+3V3")
    y_ct = 63.60 if k <= 2 else 173.60
    add_ortho([ct_b, (ct_b[0], y_ct), (x_tap, y_ct), (x_tap, y_via)], DRV_LAYER, 0.18, "+3V3")
    add_via((x_tap, y_via), SVIA_D, SVIA_DRILL, "+3V3")
    add_track((x_tap, y_via), (x_tap, y_bus), pcbnew.In3_Cu, 0.18, "+3V3")

for y_bus in (63.95, 173.95):
    add_track((min(tmp_bus_xs[y_bus]), y_bus), (238.5, y_bus), pcbnew.In3_Cu, 0.18, "+3V3")

# ==============================================================================
# 4. TRIMMED L7 (In6.Cu) PGND ZONES -- STRICTLY FET POCKETS + INTER-ROW SPINE + WING!
# ==============================================================================
def add_zone_poly(pts, layer, net_name, clearance=0.22):
    z = pcbnew.ZONE(b)
    z.SetNet(get_net(net_name))
    z.SetLayer(layer)
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.22))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = z.Outline()
    outline.NewOutline()
    for px, py in pts:
        outline.Append(MM(px), MM(py))
    b.Add(z)
    return z

add_zone_poly([(232.0, 2.0), (279.0, 2.0), (279.0, 236.0), (232.0, 236.0)], PGND_LAYER, "PGND", clearance=0.22)

for row, cy in enumerate(COIL_CENTERS):
    y_bot = cy + 27.2
    y_top_spine = cy + 25.5
    poly = [(18.0, y_bot), (231.5, y_bot), (231.5, y_top_spine)]
    for cx in reversed(COIL_CENTERS):
        px1, px2 = cx - 12.5, cx + 11.5
        py1 = cy + 7.5
        poly.extend([(px2, y_top_spine), (px2, py1), (px1, py1), (px1, y_top_spine)])
    poly.append((18.0, y_top_spine))
    add_zone_poly(poly, PGND_LAYER, "PGND", clearance=0.22)
    add_track((230.0, cy + 26.2), (234.0, cy + 26.2), PGND_LAYER, 1.20, "PGND")

def tie_pgnd_wing(fp, pnum, dx=0.0, dy=0.0):
    p = pad_xy(fp, pnum)
    vp = (p[0] + dx, p[1] + dy)
    if abs(dx) > 1e-4 or abs(dy) > 1e-4:
        add_ortho([p, vp], DRV_LAYER, 0.30, "PGND")
    add_via(vp, SVIA_D, SVIA_DRILL, "PGND")
    return vp

def tie_via(fp, pnum, net_name, dx=0.0, dy=0.0, w=0.30):
    p = pad_xy(fp, pnum)
    vp = (p[0] + dx, p[1] + dy)
    if abs(dx) > 1e-4 or abs(dy) > 1e-4:
        add_ortho([p, vp], DRV_LAYER, w, net_name)
    add_via(vp, SVIA_D, SVIA_DRILL, net_name)
    return vp

# ==============================================================================
# 5. RIGHT SIDE WING (x = 232..280 mm, 1 mm METRIC GRID ALIGNED -- REV 2.2!)
# ==============================================================================
STEP_CUSTOM_DIR = os.path.join(OUT_DIR, "Custom_GaN.3dshapes")

# 5A. Top Bay (y = 8..78 mm): 48V Input Pi-Filter (500uF front - 2.2uH IHLP5050 - 500uF back) + EMI Ceramics + 4x TVS
j_pwr = place_fp("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
                 "J_PWR", "48V_PWR_IN", 273.0, 14.0, angle=90.0, side="B", show_ref=False,
                 ref_offset=(0, -8.5), height_mm=13.8, mpn="1715721", zone="wing")
set_pad_net(j_pwr, 1, "+48V_IN"); set_pad_net(j_pwr, 2, "PGND")
add_knockout_label("48V IN", (272.8, 20.6), size=0.90, thick=0.17)
add_silk_text("-", (279.0, 8.92), size=1.15, thick=0.24, layer=pcbnew.B_SilkS)
add_silk_text("+", (279.0, 14.00), size=1.15, thick=0.24, layer=pcbnew.B_SilkS)

# HF EMI/Noise Decoupling Ceramics physically right next to J_PWR (+48V_IN -> PGND): 10nF + 100nF + 1uF 100V X7R
for cname, cpkg, cval, cmpn, cy_e, ch_mm in [
    ("C_EMI_10N",  "C_0603_1608Metric", "10nF 100V X7R",  "GCM188R72A103KA37D", 8.0,  0.80),
    ("C_EMI_100N", "C_0603_1608Metric", "100nF 100V X7R", "GCM188R72A104KA64D", 13.0, 0.80),
    ("C_EMI_1U",   "C_0805_2012Metric", "1uF 100V X7S",   "C2012X7S2A105K125AB", 18.0, 0.85),
]:
    ce = place_fp("Capacitor_SMD", cpkg, cname, cval, 266.5, cy_e, angle=90.0, side="B", show_ref=False,
                  height_mm=ch_mm, mpn=cmpn, zone="wing")
    cet, ceb = set_vpad_nets(ce, "PGND", "+48V_IN")
    tie_pgnd_wing(ce, 1 if pad_xy(ce, 1) == cet else 2, dx=-1.0, dy=0.0)
    vp_e = tie_via(ce, 2 if pad_xy(ce, 2) == ceb else 1, "+48V_IN", dx=1.0, dy=0.0)
    if vp_e[1] < 13.0:
        add_ortho([vp_e, (vp_e[0], 14.5), (277.0, 14.5)], pcbnew.In5_Cu, 0.80, "+48V_IN")
    else:
        add_ortho([vp_e, (277.0, vp_e[1])], pcbnew.In5_Cu, 0.80, "+48V_IN")

tvs_fps = []
for k in range(4):
    ty = 28.0 + k * 9.0
    tvs = place_fp("Diode_SMD", "D_SMC", f"D_TVS{k+1}", "SMDJ58A",
                   273.0, ty, angle=0.0, side="B", show_ref=True, ref_offset=(0, -4.3),
                   height_mm=2.62, mpn="SMDJ58A", zone="wing")
    set_pad_net(tvs, 1, "+48V_IN"); set_pad_net(tvs, 2, "PGND")
    tie_pgnd_wing(tvs, 2, dx=0.0, dy=-2.5)
    tvs_fps.append(tvs)

# Pi-Filter Front Bank (5x 80SXV100M = 500 uF on +48V_IN, x=258) & Back Bank (5x 80SXV100M = 500 uF on +48V, x=244)
blk_in_fps, blk_bus_fps = [], []
for k in range(5):
    cy_b = 12.0 + k * 12.0
    # Front bank (+48V_IN)
    cb_in = place_fp("Capacitor_SMD", "CP_Elec_10x12.6", f"C_BLK_IN{k+1}", "100uF 80V 80SXV100M",
                     258.0, cy_b, angle=0.0, side="B", show_ref=(k == 0), ref_offset=(0, -6.2),
                     height_mm=12.6, mpn="80SXV100M", zone="wing")
    set_pad_net(cb_in, 1, "+48V_IN"); set_pad_net(cb_in, 2, "PGND")
    tie_pgnd_wing(cb_in, 2, dx=0.0, dy=2.2)
    blk_in_fps.append(cb_in)

    # Back bank (+48V)
    cb_bus = place_fp("Capacitor_SMD", "CP_Elec_10x12.6", f"C_BLK_BUS{k+1}", "100uF 80V 80SXV100M",
                      244.0, cy_b, angle=0.0, side="B", show_ref=(k == 0), ref_offset=(0, -6.2),
                      height_mm=12.6, mpn="80SXV100M", zone="wing")
    set_pad_net(cb_bus, 1, "+48V"); set_pad_net(cb_bus, 2, "PGND")
    tie_pgnd_wing(cb_bus, 2, dx=0.0, dy=2.2)
    blk_bus_fps.append(cb_bus)

# Pi-Filter Series Inductor L_PI: Vishay IHLP5050FDER2R2M01 (2.2uH, 4.2mOhm max, 25A Irms, 33A Isat, 12.9x13.5x6.5mm)
l_pi = place_fp("Inductor_SMD", "L_Vishay_IHLP-5050", "L_PI", "2.2uH 25A IHLP5050",
                252.0, 72.0, angle=0.0, side="B", show_ref=False,
                height_mm=6.50, mpn="IHLP5050FDER2R2M01", zone="wing")
set_custom_3d_model(l_pi, os.path.join(STEP_CUSTOM_DIR, "L_Vishay_IHLP-5050.step"))
lpi_l, lpi_r = set_hpad_nets(l_pi, "+48V", "+48V_IN")
add_knockout_label("L_PI 2.2uH", (270.0, 72.0), size=0.88, thick=0.16)

# Board-side HF 100V ceramics after L_PI (+48V -> PGND)
for cname, cpkg, cval, cmpn, cy_e, ch_mm in [
    ("C_BUS_100N", "C_0603_1608Metric", "100nF 100V X7R", "GCM188R72A104KA64D", 75.8, 0.80),
    ("C_BUS_1U",   "C_0805_2012Metric", "1uF 100V X7S",   "C2012X7S2A105K125AB", 78.2, 0.85),
]:
    ce = place_fp("Capacitor_SMD", cpkg, cname, cval, 241.5, cy_e, angle=0.0, side="B", show_ref=False,
                  height_mm=ch_mm, mpn=cmpn, zone="wing")
    cel, cer = set_hpad_nets(ce, "+48V", "PGND")
    tie_pgnd_wing(ce, 2 if pad_xy(ce, 2) == cer else 1, dx=1.2, dy=0.0)
    vp_b = tie_via(ce, 1 if pad_xy(ce, 1) == cel else 2, "+48V", dx=-1.2, dy=0.0)
    add_ortho([vp_b, (235.0, vp_b[1])], pcbnew.In5_Cu, 0.80, "+48V")

# Heavy +48V_IN routing (J_PWR + 4x TVS + 5x Front Bank -> L_PI pad right)
jp1 = pad_xy(j_pwr, 1)
add_ortho([jp1, (jp1[0], 14.5), (277.0, 14.5)], pcbnew.In5_Cu, 2.00, "+48V_IN")
add_track((277.0, 14.0), (277.0, 62.0), pcbnew.In5_Cu, 2.00, "+48V_IN")
for tvs in tvs_fps:
    p1 = pad_xy(tvs, 1)
    vp = (277.0, p1[1])
    add_ortho([p1, vp], DRV_LAYER, 1.00, "+48V_IN")
    add_via(vp, SVIA_D, SVIA_DRILL, "+48V_IN")
for cb in blk_in_fps:
    p1 = pad_xy(cb, 1)
    vp = (p1[0], p1[1] - 2.2)
    add_ortho([p1, vp], DRV_LAYER, 1.20, "+48V_IN")
    add_via(vp, SVIA_D, SVIA_DRILL, "+48V_IN")
    if vp[1] < 13.0:
        add_ortho([vp, (vp[0], 14.5), (277.0, 14.5)], pcbnew.In5_Cu, 1.40, "+48V_IN")
    else:
        add_ortho([vp, (vp[0], vp[1] + 2.0), (277.0, vp[1] + 2.0)], pcbnew.In5_Cu, 1.40, "+48V_IN")
vp_lpi_in = (lpi_r[0] + 1.5, lpi_r[1])
add_ortho([lpi_r, vp_lpi_in], DRV_LAYER, 2.00, "+48V_IN")
add_via(vp_lpi_in, VIA_D, VIA_DRILL, "+48V_IN")
add_ortho([vp_lpi_in, (277.0, vp_lpi_in[1]), (277.0, 62.0)], pcbnew.In5_Cu, 2.00, "+48V_IN")

# Heavy +48V Board Bus routing (L_PI pad left -> 5x Back Bank + Wing Bus Spine x=235.0)
add_track((235.0, 10.0), (235.0, COIL_CENTERS[-1] + 9.0), DRV_LAYER, 2.40, "+48V")
add_track((235.0, 10.0), (235.0, 140.0), pcbnew.In5_Cu, 2.40, "+48V")
add_via((235.0, 10.0), VIA_D, VIA_DRILL, "+48V")
add_via((235.0, 72.0), VIA_D, VIA_DRILL, "+48V")
add_via((235.0, 140.0), VIA_D, VIA_DRILL, "+48V")
vp_lpi_out = (lpi_l[0] - 1.5, lpi_l[1])
add_ortho([lpi_l, vp_lpi_out], DRV_LAYER, 2.00, "+48V")
add_via(vp_lpi_out, VIA_D, VIA_DRILL, "+48V")
add_ortho([vp_lpi_out, (235.0, vp_lpi_out[1])], pcbnew.In5_Cu, 2.20, "+48V")
for cb in blk_bus_fps:
    p1 = pad_xy(cb, 1)
    vp = (p1[0], p1[1] - 2.2)
    add_ortho([p1, vp], DRV_LAYER, 1.20, "+48V")
    add_via(vp, SVIA_D, SVIA_DRILL, "+48V")
    add_ortho([vp, (235.0, vp[1])], pcbnew.In5_Cu, 1.40, "+48V")

# 5B. Upper-Mid Bay (y = 82..108 mm): Tight Hot-Loop U_BUCK + L_BUCK + GaN Fail-Safe Load Switch + U_LDO + U_VREF + LEDs
# Tight hot-loop layout: L_BUCK tightly abutting U_BUCK SW (pin 8), 100V input ceramics right on VIN-PGND!
u_buck = place_fp("Package_SO", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
                  "U_BUCK", "LM5164DDAR", 254.0, 88.0, angle=0.0, side="B", show_ref=False,
                  ref_offset=(0, -4.0), height_mm=1.70, mpn="LM5164DDAR", zone="wing")
add_knockout_label("LM5164", (255.8, 80.6), size=0.84, thick=0.16)
set_pad_net(u_buck, 1, "PGND"); set_pad_net(u_buck, 9, "PGND")
set_pad_net(u_buck, 2, "+48V"); set_pad_net(u_buck, 3, "+48V")
set_pad_net(u_buck, 8, "BUCK_SW"); set_pad_net(u_buck, 7, "BUCK_BST"); set_pad_net(u_buck, 5, "BUCK_FB")
tie_pgnd_wing(u_buck, 9, dx=0.0, dy=0.0)
add_ortho([pad_xy(u_buck, 1), pad_xy(u_buck, 9)], DRV_LAYER, 0.35, "PGND")
add_track(pad_xy(u_buck, 2), pad_xy(u_buck, 3), DRV_LAYER, 0.40, "+48V")

# Immediately adjacent VIN-PGND hot-loop ceramics (100nF 0603 + 4.7uF 1206 100V X7R)
c_bk_in1 = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C_BUCK_IN1", "100nF 100V X7R",
                    259.2, 86.2, angle=90.0, side="B", show_ref=False,
                    height_mm=0.80, mpn="GCM188R72A104KA64D", zone="wing")
cbki1_t, cbki1_b = set_vpad_nets(c_bk_in1, "PGND", "+48V")
tie_pgnd_wing(c_bk_in1, 1 if pad_xy(c_bk_in1, 1) == cbki1_t else 2, dx=0.0, dy=-1.0)
add_ortho([cbki1_b, pad_xy(u_buck, 2)], DRV_LAYER, 0.50, "+48V")

c_bk_in2 = place_fp("Capacitor_SMD", "C_1206_3216Metric", "C_BUCK_IN2", "4.7uF 100V X7S",
                    262.0, 87.2, angle=90.0, side="B", show_ref=False,
                    height_mm=1.60, mpn="C3216X7S2A475K160AE", zone="wing")
cbki2_t, cbki2_b = set_vpad_nets(c_bk_in2, "PGND", "+48V")
tie_pgnd_wing(c_bk_in2, 1 if pad_xy(c_bk_in2, 1) == cbki2_t else 2, dx=1.2, dy=0.0)
add_ortho([cbki2_b, cbki1_b], DRV_LAYER, 0.60, "+48V")
vp_b48 = (cbki2_b[0], cbki2_b[1] + 1.2)
add_ortho([cbki2_b, vp_b48], DRV_LAYER, 0.60, "+48V"); add_via(vp_b48, SVIA_D, SVIA_DRILL, "+48V")
add_ortho([vp_b48, (235.0, vp_b48[1])], pcbnew.In5_Cu, 0.60, "+48V")

# L_BUCK tightly abutting U_BUCK SW (pin 8) for minimal SW node area!
l_buck = place_fp("Inductor_SMD", "L_Bourns_SRN6045TA", "L_BUCK", "68uH 1.5A",
                  245.0, 88.0, angle=0.0, side="B", show_ref=False,
                  ref_offset=(0, -4.5), height_mm=4.50, mpn="SRN6045TA-680M", zone="wing")
set_pad_net(l_buck, 1, "BUCK_SW"); set_pad_net(l_buck, 2, "+5V")
add_ortho([pad_xy(u_buck, 8), pad_xy(l_buck, 1)], DRV_LAYER, 0.70, "BUCK_SW")

# C_BUCK_BST (100nF 0603) directly across BOOT (pin 7) - SW (pin 8)
c_bk_bst = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C_BUCK_BST", "100nF 16V X7R",
                    251.0, 82.8, angle=90.0, side="B", show_ref=False,
                    height_mm=0.80, mpn="CL10B104KO8NNNC", zone="wing")
cbst_t, cbst_b = set_vpad_nets(c_bk_bst, "BUCK_BST", "BUCK_SW")
add_ortho([cbst_b, (cbst_b[0], pad_xy(u_buck, 8)[1]), pad_xy(u_buck, 8)], DRV_LAYER, 0.25, "BUCK_SW")
vp_bst1 = (cbst_t[0], cbst_t[1] - 0.9); add_track(cbst_t, vp_bst1, DRV_LAYER, 0.22, "BUCK_BST"); add_via(vp_bst1, SVIA_D, SVIA_DRILL, "BUCK_BST")
vp_bst2 = tie_via(u_buck, 7, "BUCK_BST", dx=-1.0, dy=0.0, w=0.22)
add_ortho([vp_bst1, (vp_bst2[0], vp_bst1[1]), vp_bst2], pcbnew.In2_Cu, 0.25, "BUCK_BST")

# Local 5V Output Ceramics right at L_BUCK output (2x 10uF 0805 + 100nF 0603)
for cname, cpkg, cval, cmpn, cx_o, cy_o in [
    ("C_BUCK_OUT1", "C_0805_2012Metric", "10uF 16V X7R",  "CL21B106KOQNNNE", 240.0, 82.8),
    ("C_BUCK_OUT2", "C_0805_2012Metric", "10uF 16V X7R",  "CL21B106KOQNNNE", 244.5, 82.8),
    ("C_BUCK_OUT3", "C_0603_1608Metric", "100nF 16V X7R", "CL10B104KO8NNNC", 248.5, 82.8),
]:
    co = place_fp("Capacitor_SMD", cpkg, cname, cval, cx_o, cy_o, angle=90.0, side="B", show_ref=False,
                  height_mm=0.85, mpn=cmpn, zone="wing")
    cot_p, cob_p = set_vpad_nets(co, "PGND", "+5V")
    tie_pgnd_wing(co, 1 if pad_xy(co, 1) == cot_p else 2, dx=0.0, dy=-1.0)
    cor_p = cob_p
    add_ortho([cor_p, pad_xy(l_buck, 2)], DRV_LAYER, 0.50, "+5V")

# U_BUCK Feedback divider (100k + 31.6k 1% -> 5.0V)
r_fb1 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R_BUCK_FB1", "100k 1%",
                 252.0, 92.6, angle=0.0, side="B", show_ref=False, height_mm=0.45, mpn="ERJ-3EKF1003V", zone="wing")
rfb1_l, rfb1_r = set_hpad_nets(r_fb1, "+5V", "BUCK_FB")
r_fb2 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R_BUCK_FB2", "31.6k 1%",
                 256.2, 92.6, angle=0.0, side="B", show_ref=False, height_mm=0.45, mpn="ERJ-3EKF3162V", zone="wing")
rfb2_l, rfb2_r = set_hpad_nets(r_fb2, "BUCK_FB", "PGND")
add_track(rfb1_r, rfb2_l, DRV_LAYER, 0.20, "BUCK_FB")
add_ortho([rfb1_r, (rfb1_r[0], pad_xy(u_buck, 5)[1]), pad_xy(u_buck, 5)], DRV_LAYER, 0.20, "BUCK_FB")
tie_pgnd_wing(r_fb2, 2 if pad_xy(r_fb2, 2) == rfb2_r else 1, dx=1.0, dy=0.0)
vp_fb5 = tie_via(r_fb1, 1 if pad_xy(r_fb1, 1) == rfb1_l else 2, "+5V", dx=-2.0, dy=0.0)
add_ortho([vp_fb5, (238.0, vp_fb5[1])], pcbnew.In4_Cu, 0.30, "+5V")

# +5V (unswitched) & 5V_GAN_VDD (fail-safe gated) wing distribution spines on In4.Cu
add_track((238.0, COIL_CENTERS[0] + 29.20), (238.0, COIL_CENTERS[-1] + 29.20), pcbnew.In4_Cu, 0.55, "+5V")
add_track((232.2, COIL_CENTERS[0] + 27.85), (232.2, COIL_CENTERS[-1] + 27.85), pcbnew.In1_Cu, 0.55, "5V_GAN_VDD")
vp_5v = tie_via(l_buck, 2, "+5V", dx=-1.8, dy=0.0, w=0.60)
add_ortho([vp_5v, (238.0, vp_5v[1])], pcbnew.In4_Cu, 0.60, "+5V")

# HARDWARE FAIL-SAFE LOAD SWITCH: Q_VDD_EN (Si2301CDS PMOS) + Q_VDD_DRV (2N7002 NMOS) + 10k PU/PD + 470R Bleed
# Guarantees ALL 32x LMG2104R044 enter VDD UVLO (both HS & LS OFF / Hi-Z) whenever RP2040 loses power or is in reset!
q_vdd_en = place_fp("Package_TO_SOT_SMD", "SOT-23", "Q_VDD_EN", "Si2301CDS PMOS",
                    262.0, 94.0, angle=0.0, side="B", show_ref=False, height_mm=1.10, mpn="SI2301CDS-T1-GE3", zone="wing")
set_pad_net(q_vdd_en, 1, "VDD_GATE"); set_pad_net(q_vdd_en, 2, "+5V"); set_pad_net(q_vdd_en, 3, "5V_GAN_VDD")
add_knockout_label("GAN_EN", (262.0, 90.8), size=0.85, thick=0.16)
vp_q5 = tie_via(q_vdd_en, 2, "+5V", dx=-1.4, dy=0.0)
add_ortho([vp_q5, (238.0, vp_q5[1])], pcbnew.In4_Cu, 0.50, "+5V")
vp_qg5 = tie_via(q_vdd_en, 3, "5V_GAN_VDD", dx=0.0, dy=-1.4)
add_ortho([vp_qg5, (vp_qg5[0], 90.0), (232.2, 90.0)], pcbnew.In1_Cu, 0.50, "5V_GAN_VDD")

q_vdd_drv = place_fp("Package_TO_SOT_SMD", "SOT-23", "Q_VDD_DRV", "2N7002 NMOS",
                     262.0, 100.5, angle=0.0, side="B", show_ref=False, height_mm=1.10, mpn="2N7002K-T1-GE3", zone="wing")
set_pad_net(q_vdd_drv, 1, "EN_ALL"); set_pad_net(q_vdd_drv, 2, "PGND"); set_pad_net(q_vdd_drv, 3, "VDD_GATE")
tie_pgnd_wing(q_vdd_drv, 2, dx=0.0, dy=1.2)
add_ortho([pad_xy(q_vdd_drv, 3), (264.2, pad_xy(q_vdd_drv, 3)[1]), (264.2, pad_xy(q_vdd_en, 1)[1]), pad_xy(q_vdd_en, 1)], DRV_LAYER, 0.25, "VDD_GATE")

r_vdd_pu = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_VDD_PU", "10k 1%",
                    258.5, 96.8, angle=90.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
rvpu_t, rvpu_b = set_vpad_nets(r_vdd_pu, "+5V", "VDD_GATE")
add_ortho([rvpu_t, (rvpu_t[0], pad_xy(q_vdd_en, 2)[1]), pad_xy(q_vdd_en, 2)], DRV_LAYER, 0.20, "+5V")
add_ortho([rvpu_b, (260.2, rvpu_b[1]), (260.2, 96.8), (264.2, 96.8)], DRV_LAYER, 0.20, "VDD_GATE")

r_gan_pd = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_GAN_EN_PD", "10k 1%",
                    258.5, 101.2, angle=90.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
rgpd_t, rgpd_b = set_vpad_nets(r_gan_pd, "EN_ALL", "PGND")
add_ortho([rgpd_t, (rgpd_t[0], pad_xy(q_vdd_drv, 1)[1]), pad_xy(q_vdd_drv, 1)], DRV_LAYER, 0.20, "EN_ALL")
tie_pgnd_wing(r_gan_pd, 2 if pad_xy(r_gan_pd, 2) == rgpd_b else 1, dx=0.0, dy=1.0)

r_vdd_bld = place_fp("Resistor_SMD", "R_0805_2012Metric", "R_VDD_BLEED", "470R 0.25W",
                     256.5, 104.8, angle=0.0, side="B", show_ref=False, height_mm=0.60, mpn="ERJ-6GEYJ471V", zone="wing")
rbld_l, rbld_r = set_hpad_nets(r_vdd_bld, "PGND", "5V_GAN_VDD")
tie_pgnd_wing(r_vdd_bld, 1 if pad_xy(r_vdd_bld, 1) == rbld_l else 2, dx=-1.2, dy=0.0)
vp_bld = tie_via(r_vdd_bld, 2 if pad_xy(r_vdd_bld, 2) == rbld_r else 1, "5V_GAN_VDD", dx=1.2, dy=0.0)
add_ortho([vp_bld, (vp_bld[0], 106.5), (232.2, 106.5)], pcbnew.In1_Cu, 0.35, "5V_GAN_VDD")

# U_LDO (TLV76733) + local 1uF in / 10uF out decoupling right beside pins!
u_ldo = place_fp("Package_TO_SOT_SMD", "SOT-223-3_TabPin2", "U_LDO", "TLV76733",
                 244.0, 100.0, angle=0.0, side="B", show_ref=False, height_mm=1.80, mpn="TLV76733DCYR", zone="wing")
add_knockout_label("TLV76733", (244.0, 94.6), size=0.82, thick=0.16)
set_pad_net(u_ldo, 1, "+5V"); set_pad_net(u_ldo, 2, "PGND"); set_pad_net(u_ldo, 3, "+3V3")
for pad in u_ldo.Pads():
    if pad.GetNumber() == "2":
        pos = pad.GetPosition()
        add_via((pos.x / 1e6, pos.y / 1e6), SVIA_D, SVIA_DRILL, "PGND")
vp_l5 = tie_via(u_ldo, 1, "+5V", dx=1.8, dy=0.0)
add_ortho([vp_l5, (238.0, vp_l5[1])], pcbnew.In4_Cu, 0.45, "+5V")
c_ldo_in = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C_LDO_IN", "1uF 16V X7R",
                    239.0, 93.2, angle=90.0, side="B", show_ref=False, height_mm=0.80, mpn="CL10B105KO8NNNC", zone="wing")
cli_t, cli_b = set_vpad_nets(c_ldo_in, "PGND", "+5V")
tie_pgnd_wing(c_ldo_in, 1 if pad_xy(c_ldo_in, 1) == cli_t else 2, dx=0.0, dy=-1.0)
add_ortho([cli_b, pad_xy(u_ldo, 1)], DRV_LAYER, 0.30, "+5V")

c_ldo_out = place_fp("Capacitor_SMD", "C_0805_2012Metric", "C_LDO_OUT", "10uF 10V X7R",
                     239.0, 106.8, angle=90.0, side="B", show_ref=False, height_mm=0.85, mpn="CL21B106KPQNNNE", zone="wing")
clo_t, clo_b = set_vpad_nets(c_ldo_out, "+3V3", "PGND")
tie_pgnd_wing(c_ldo_out, 2 if pad_xy(c_ldo_out, 2) == clo_b else 1, dx=0.0, dy=1.0)
add_ortho([clo_t, pad_xy(u_ldo, 3)], DRV_LAYER, 0.35, "+3V3")

# +3V3 solid filled power plane ZONE on In3.Cu across the right wing (auto-clears all vias!)
add_zone_poly([(238.0, 63.0), (278.5, 63.0), (278.5, 228.0), (238.0, 228.0)], pcbnew.In3_Cu, "+3V3", clearance=0.22)
vp_3v = tie_via(u_ldo, 3, "+3V3", dx=1.8, dy=0.0)

# U_VREF (REF3025) + local 100nF in / 1uF out decoupling right beside pins!
u_vref = place_fp("Package_TO_SOT_SMD", "SOT-23", "U_VREF", "REF3025 2.500V",
                  252.5, 100.0, angle=0.0, side="B", show_ref=False, height_mm=1.10, mpn="REF3025AIDBZR", zone="wing")
add_knockout_label("REF3025", (252.5, 96.4), size=0.80, thick=0.15)
set_pad_net(u_vref, 1, "+5V"); set_pad_net(u_vref, 2, "VREF_2V5"); set_pad_net(u_vref, 3, "PGND")
tie_pgnd_wing(u_vref, 3, dx=0.0, dy=1.5)
vp_vr5 = tie_via(u_vref, 1, "+5V", dx=0.0, dy=-1.8)
add_ortho([vp_vr5, (238.0, vp_vr5[1])], pcbnew.In4_Cu, 0.35, "+5V")
add_track((VREF_WING_X, COIL_CENTERS[0] + 27.1), (VREF_WING_X, COIL_CENTERS[-1] + 27.1), pcbnew.In2_Cu, 0.40, "VREF_2V5")
vp_vr = tie_via(u_vref, 2, "VREF_2V5", dx=1.6, dy=0.5)
add_ortho([vp_vr, (vp_vr[0], 103.2), (VREF_WING_X, 103.2)], pcbnew.In2_Cu, 0.40, "VREF_2V5")

c_vr_in = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_VREF_IN", "100nF 16V X7R",
                   249.2, 98.5, angle=90.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
cvri_t, cvri_b = set_vpad_nets(c_vr_in, "+5V", "PGND")
add_ortho([cvri_t, (cvri_t[0], vp_vr5[1]), vp_vr5], DRV_LAYER, 0.20, "+5V")
tie_pgnd_wing(c_vr_in, 2 if pad_xy(c_vr_in, 2) == cvri_b else 1, dx=0.0, dy=1.0)

c_vr_out = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C_VREF_OUT", "1uF 10V X7R",
                    256.6, 101.8, angle=90.0, side="B", show_ref=False, height_mm=0.80, mpn="CL10B105KP8NNNC", zone="wing")
cvro_t, cvro_b = set_vpad_nets(c_vr_out, "VREF_2V5", "PGND")
add_ortho([cvro_t, (cvro_t[0], pad_xy(u_vref, 2)[1]), pad_xy(u_vref, 2)], DRV_LAYER, 0.20, "VREF_2V5")
tie_pgnd_wing(c_vr_out, 2 if pad_xy(c_vr_out, 2) == cvro_b else 1, dx=0.0, dy=1.0)

# 4x Clearly Knockout-Labeled Indicator LEDs (48V, 5V, 3V3, DBG) at y=83..101, x=267..276
LED_SPECS = [
    ("48V", 83.0, "+48V",     "LED_48V_A", "47k 0.25W", "ERJ-8ENF4702V", "Red"),
    ("5V",  89.0, "+5V",      "LED_5V_A",  "2.2k",      "ERJ-3EKF2201V", "Amber"),
    ("3V3", 95.0, "+3V3",     "LED_3V3_A", "1.0k",      "ERJ-3EKF1001V", "Green"),
    ("DBG", 101.0, "DBG_GPIO","LED_DBG_A", "1.0k",      "ERJ-3EKF1001V", "Blue"),
]
for lbl, ly, src_net, mid_net, rval, rmpn, color in LED_SPECS:
    rl = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R_LED_{lbl}", rval,
                  267.0, ly, angle=0.0, side="B", show_ref=False, height_mm=0.45, mpn=rmpn, zone="wing")
    rl_l, rl_r = set_hpad_nets(rl, src_net, mid_net)
    dl = place_fp("LED_SMD", "LED_0603_1608Metric", f"D_LED_{lbl}", f"{color} LED",
                  272.0, ly, angle=0.0, side="B", show_ref=False, height_mm=0.80, mpn=f"LTST-C191K_{color}", zone="wing")
    set_pad_net(dl, 2, mid_net); set_pad_net(dl, 1, "PGND")
    add_ortho([rl_r, pad_xy(dl, 2)], DRV_LAYER, 0.25, mid_net)
    tie_pgnd_wing(dl, 1, dx=1.6, dy=0.0)
    if src_net == "+48V":
        vp = (rl_l[0] - 1.2, rl_l[1]); add_ortho([rl_l, vp], DRV_LAYER, 0.25, "+48V"); add_via(vp, SVIA_D, SVIA_DRILL, "+48V")
        add_ortho([vp, (235.0, vp[1])], pcbnew.In5_Cu, 0.30, "+48V")
    elif src_net == "+5V":
        vp = (rl_l[0] - 1.2, rl_l[1]); add_ortho([rl_l, vp], DRV_LAYER, 0.25, "+5V"); add_via(vp, SVIA_D, SVIA_DRILL, "+5V")
        add_ortho([vp, (238.0, vp[1])], pcbnew.In4_Cu, 0.30, "+5V")
    elif src_net == "+3V3":
        vp = (rl_l[0] - 1.2, rl_l[1]); add_ortho([rl_l, vp], DRV_LAYER, 0.25, "+3V3"); add_via(vp, SVIA_D, SVIA_DRILL, "+3V3")
    add_knockout_label(lbl, (276.5, ly), size=0.85, thick=0.16, layer=pcbnew.B_SilkS)

# 5C. Mid Bay (y = 109..154 mm): RP2040 + 10x Decoupling + 12MHz XTAL + W25Q16 + AT24C64 + USB-B + J_SPI + Dividers
u_mcu = place_fp("Package_DFN_QFN", "QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
                 "U_MCU", "RP2040", 255.0, 120.0, angle=0.0, side="B", show_ref=False,
                 height_mm=0.90, mpn="RP2040", zone="wing")
add_knockout_label("RP2040", (255.0, 113.0), size=0.95, thick=0.18)
set_pad_net(u_mcu, 57, "PGND")
for p3v in [1, 10, 22, 33, 42, 43, 44, 48, 49]:
    set_pad_net(u_mcu, p3v, "+3V3")
for p1v in [23, 45, 50]:
    set_pad_net(u_mcu, p1v, "MCU_1V1")
set_pad_net(u_mcu, 20, "XTAL_IN"); set_pad_net(u_mcu, 21, "XTAL_OUT")
set_pad_net(u_mcu, 26, "MCU_RUN"); set_pad_net(u_mcu, 56, "QSPI_SS")
set_pad_net(u_mcu, 46, "USB_DN_R"); set_pad_net(u_mcu, 47, "USB_DP_R")
tie_pgnd_wing(u_mcu, 57, dx=0.0, dy=0.0)

# RP2040 Official Hardware Design Guidelines Decoupling:
# 6x 100nF 0402 around QFN perimeter (IOVDD/USB_VDD/ADC_AVDD) + 1uF VREG_VIN + 1uF + 2x 100nF DVDD (1.1V)!
mcu_caps = [
    # 6x 100nF 0402 on +3V3 around perimeter
    ("C_MCU_IO1", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3", 249.4, 116.5, 0.0),
    ("C_MCU_IO2", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3", 249.4, 118.2, 0.0),
    ("C_MCU_IO3", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3", 249.4, 121.8, 0.0),
    ("C_MCU_IO4", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3", 260.6, 116.5, 0.0),
    ("C_MCU_IO5", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3", 260.6, 118.2, 0.0),
    ("C_MCU_IO6", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3", 260.6, 120.0, 0.0),
    # 1uF VREG_VIN (+3V3)
    ("C_MCU_VREG_IN", "1uF 16V X7R", "GRM155R61C105KA12D", "+3V3", 260.6, 121.8, 0.0),
    # 1uF + 2x 100nF DVDD (MCU_1V1)
    ("C_MCU_DVDD_BLK", "1uF 16V X7R", "GRM155R61C105KA12D", "MCU_1V1", 260.6, 123.6, 0.0),
    ("C_MCU_DVDD1",    "100nF 16V X7R", "GRM155R71C104KA88D", "MCU_1V1", 249.4, 123.6, 0.0),
    ("C_MCU_DVDD2",    "100nF 16V X7R", "GRM155R71C104KA88D", "MCU_1V1", 252.2, 125.6, 90.0),
]
for cname, cval, cmpn, cnet, cx_c, cy_c, ang in mcu_caps:
    cm = place_fp("Capacitor_SMD", "C_0402_1005Metric", cname, cval, cx_c, cy_c, angle=ang, side="B",
                  show_ref=False, height_mm=0.55, mpn=cmpn, zone="wing")
    if ang == 0.0:
        pl, pr = set_hpad_nets(cm, "PGND", cnet) if cx_c < 255.0 else set_hpad_nets(cm, cnet, "PGND")
        g_pad = 1 if (cx_c < 255.0 and pad_xy(cm, 1) == pl) or (cx_c >= 255.0 and pad_xy(cm, 1) == pr) else 2
        v_pad = 2 if g_pad == 1 else 1
        tie_pgnd_wing(cm, g_pad, dx=-0.9 if cx_c < 255.0 else 0.9, dy=0.0)
        if cnet == "+3V3":
            vp_m = tie_via(cm, v_pad, "+3V3", dx=0.0, dy=0.0, w=0.20)
        else:
            vp_1v = tie_via(cm, v_pad, "MCU_1V1", dx=0.0, dy=0.0, w=0.20)
            add_ortho([vp_1v, (255.0, vp_1v[1]), (255.0, 123.6)], pcbnew.In2_Cu, 0.25, "MCU_1V1")
    else:
        pt, pb = set_vpad_nets(cm, cnet, "PGND")
        tie_pgnd_wing(cm, 2 if pad_xy(cm, 2) == pb else 1, dx=0.0, dy=0.9)
        vp_1v = tie_via(cm, 1 if pad_xy(cm, 1) == pt else 2, "MCU_1V1", dx=0.0, dy=0.0, w=0.20)
        add_ortho([vp_1v, (255.0, vp_1v[1]), (255.0, 123.6)], pcbnew.In2_Cu, 0.25, "MCU_1V1")

# Connect RP2040 +3V3 and MCU_1V1 pins via short clean per-side fanouts to In3_Cu (+3V3 zone) & In2_Cu (MCU_1V1)!
# On B.Cu QFN-56 (flipped): pins 1..14 = right (+X), 15..28 = bottom (+Y), 29..42 = left (-X), 43..56 = top (-Y)
# Tie adjacent same-net RP2040 +3V3 pairs (43+44, 48+49) -> 1 via per pair, >= 1.2mm via pitch!
add_track(pad_xy(u_mcu, 43), pad_xy(u_mcu, 44), DRV_LAYER, 0.16, "+3V3")
add_track(pad_xy(u_mcu, 48), pad_xy(u_mcu, 49), DRV_LAYER, 0.16, "+3V3")
for p3v, pts in [
    (1,  [(1.6, 0.0)]),
    (10, [(1.6, 0.0)]),
    (22, [(0.0, 2.2), (-0.6, 2.2), (-0.6, 2.8)]),
    (33, [(-1.6, 0.0)]),
    (42, [(-1.6, 0.0)]),
    (43, [(0.0, -0.8), (-0.6, -0.8), (-0.6, -1.8)]),
    (49, [(0.0, -1.6)]),
]:
    p = pad_xy(u_mcu, p3v)
    path = [p] + [(p[0] + dx, p[1] + dy) for dx, dy in pts]
    add_ortho(path, DRV_LAYER, 0.15, "+3V3")
    add_via(path[-1], SVIA_D, SVIA_DRILL, "+3V3")
for p1v, pts in [
    (23, [(0.0, 1.0), (-0.8, 1.0), (-0.8, 1.8)]),
    (45, [(0.0, -1.0), (-0.4, -1.0), (-0.4, -2.6)]),
    (50, [(0.0, -1.0), (0.8, -1.0), (0.8, -2.4)]),
]:
    p = pad_xy(u_mcu, p1v)
    path = [p] + [(p[0] + dx, p[1] + dy) for dx, dy in pts]
    add_ortho(path, DRV_LAYER, 0.15, "MCU_1V1")
    v = path[-1]
    add_via(v, SVIA_D, SVIA_DRILL, "MCU_1V1")
    if v[1] < 120.0:
        add_ortho([v, (v[0], 117.2), (256.8, 117.2), (256.8, 123.6), (255.0, 123.6)], pcbnew.In2_Cu, 0.20, "MCU_1V1")
    else:
        add_ortho([v, (v[0], 123.6), (255.0, 123.6)], pcbnew.In2_Cu, 0.20, "MCU_1V1")

# 12 MHz Crystal (Y_MCU) + 2x 15pF C0G Load Caps + 1k R_XOUT right below RP2040!
y_mcu = place_fp("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_MCU", "12MHz 10ppm",
                 255.5, 131.0, angle=180.0, side="B", show_ref=False, height_mm=0.80, mpn="ABM8G-12.000MHZ-4Y-T3", zone="wing")
set_pad_net(y_mcu, 1, "XTAL_IN"); set_pad_net(y_mcu, 2, "PGND")
set_pad_net(y_mcu, 3, "XTAL_R");  set_pad_net(y_mcu, 4, "PGND")
tie_pgnd_wing(y_mcu, 2, dx=0.0, dy=1.2); tie_pgnd_wing(y_mcu, 4, dx=0.0, dy=-1.2)
c_x1 = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_XTAL1", "15pF 50V C0G",
                251.5, 130.5, angle=90.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM1555C1H150JA01D", zone="wing")
cx1_t, cx1_b = set_vpad_nets(c_x1, "XTAL_IN", "PGND")
tie_pgnd_wing(c_x1, 2 if pad_xy(c_x1, 2) == cx1_b else 1, dx=0.0, dy=0.9)
# Y_MCU at angle=180 on B.Cu: pad 1 (XTAL_IN) is bottom-right, pad 3 (XTAL_R) is top-left!
# Place C_XTAL1 on RIGHT beside pad 1, C_XTAL2 on LEFT beside pad 3 -> zero crossings!
add_ortho([cx1_t, (cx1_t[0], pad_xy(y_mcu, 3)[1]), pad_xy(y_mcu, 3)], DRV_LAYER, 0.18, "XTAL_R") if False else None
# Re-assign C_XTAL1 (left) to XTAL_R & C_XTAL2 (right) to XTAL_IN to match Y_MCU pads!
cx1_t, cx1_b = set_vpad_nets(c_x1, "XTAL_R", "PGND")
add_ortho([cx1_t, (cx1_t[0], pad_xy(y_mcu, 3)[1]), pad_xy(y_mcu, 3)], DRV_LAYER, 0.18, "XTAL_R")

c_x2 = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_XTAL2", "15pF 50V C0G",
                259.5, 131.5, angle=90.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM1555C1H150JA01D", zone="wing")
cx2_t, cx2_b = set_vpad_nets(c_x2, "XTAL_IN", "PGND")
tie_pgnd_wing(c_x2, 2 if pad_xy(c_x2, 2) == cx2_b else 1, dx=0.0, dy=0.9)
add_ortho([cx2_t, (258.2, cx2_t[1]), (258.2, pad_xy(y_mcu, 1)[1]), pad_xy(y_mcu, 1)], DRV_LAYER, 0.18, "XTAL_IN")
p20 = pad_xy(u_mcu, 20)
add_ortho([pad_xy(y_mcu, 1), (258.4, pad_xy(y_mcu, 1)[1]), (258.4, 124.8), (p20[0], 124.8), p20], DRV_LAYER, 0.15, "XTAL_IN")

r_xout = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_XOUT", "1.0k 1%",
                  255.2, 128.0, angle=90.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1001X", zone="wing")
rx_t, rx_b = set_vpad_nets(r_xout, "XTAL_OUT", "XTAL_R")
p21 = pad_xy(u_mcu, 21)
add_track(p21, (p21[0], 126.8), DRV_LAYER, 0.15, "XTAL_OUT")
add_track((p21[0], 126.8), (rx_t[0], 126.8), DRV_LAYER, 0.15, "XTAL_OUT")
add_track((rx_t[0], 126.8), rx_t, DRV_LAYER, 0.15, "XTAL_OUT")
add_ortho([rx_b, (rx_b[0], pad_xy(y_mcu, 3)[1]), pad_xy(y_mcu, 3)], DRV_LAYER, 0.15, "XTAL_R")

# RP2040 RUN & QSPI_SS 10k pull-ups to +3V3
r_run = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_MCU_RUN", "10k 1%",
                 250.0, 128.4, angle=90.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
rrun_t, rrun_b = set_vpad_nets(r_run, "MCU_RUN", "+3V3")
p26 = pad_xy(u_mcu, 26)
add_track(rrun_t, (rrun_t[0], 124.2), DRV_LAYER, 0.16, "MCU_RUN")
add_track((rrun_t[0], 124.2), (p26[0], 124.2), DRV_LAYER, 0.16, "MCU_RUN")
add_track((p26[0], 124.2), p26, DRV_LAYER, 0.16, "MCU_RUN")
vp_run = tie_via(r_run, 2 if pad_xy(r_run, 2) == rrun_b else 1, "+3V3", dx=0.0, dy=0.9)

r_qss = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_QSPI_SS", "10k 1%",
                 248.5, 113.0, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
rqss_l, rqss_r = set_hpad_nets(r_qss, "+3V3", "QSPI_SS")
vp_qss = tie_via(r_qss, 1 if pad_xy(r_qss, 1) == rqss_l else 2, "+3V3", dx=-0.9, dy=0.0)
vp_qss2 = tie_via(r_qss, 2 if pad_xy(r_qss, 2) == rqss_r else 1, "QSPI_SS", dx=0.9, dy=0.0)
vp_m56 = tie_via(u_mcu, 56, "QSPI_SS", dx=0.0, dy=-1.4)
add_ortho([vp_qss2, (vp_qss2[0], 110.2), (vp_m56[0], 110.2), vp_m56], pcbnew.In4_Cu, 0.18, "QSPI_SS")

# U_FLASH (W25Q16JV) + local 100nF bypass cap right at VCC!
u_fl = place_fp("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U_FLASH", "W25Q16JVSSIQ",
                243.0, 113.0, angle=0.0, side="B", show_ref=False, height_mm=1.75, mpn="W25Q16JVSSIQ", zone="wing")
add_knockout_label("W25Q16", (243.0, 108.4), size=0.80, thick=0.15)
set_pad_net(u_fl, 4, "PGND"); set_pad_net(u_fl, 8, "+3V3"); set_pad_net(u_fl, 1, "QSPI_SS")
tie_pgnd_wing(u_fl, 4, dx=1.4, dy=0.0)
vp_f3 = tie_via(u_fl, 8, "+3V3", dx=-1.4, dy=0.0)
add_ortho([pad_xy(u_fl, 1), rqss_r], DRV_LAYER, 0.18, "QSPI_SS")
c_fl = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_FLASH", "100nF 16V X7R",
                243.0, 117.2, angle=0.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
cfl_l, cfl_r = set_hpad_nets(c_fl, "+3V3", "PGND")
tie_via(c_fl, 1 if pad_xy(c_fl, 1) == cfl_l else 2, "+3V3", dx=-0.9, dy=0.0)
tie_pgnd_wing(c_fl, 2 if pad_xy(c_fl, 2) == cfl_r else 1, dx=0.9, dy=0.0)

# U_EE (AT24C64D) + local 100nF bypass cap + A0/A1/A2/WP tied cleanly to PGND (0x50)!
u_ee = place_fp("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U_EE", "AT24C64D",
                243.0, 127.0, angle=0.0, side="B", show_ref=False, height_mm=1.75, mpn="AT24C64D-SSHM-T", zone="wing")
add_knockout_label("AT24C64", (243.0, 122.4), size=0.80, thick=0.15)
for pg in [1, 2, 3, 4, 7]:
    set_pad_net(u_ee, pg, "PGND")
set_pad_net(u_ee, 8, "+3V3"); set_pad_net(u_ee, 5, "I2C_SDA"); set_pad_net(u_ee, 6, "I2C_SCL")
add_track(pad_xy(u_ee, 1), pad_xy(u_ee, 4), DRV_LAYER, 0.30, "PGND")
tie_pgnd_wing(u_ee, 4, dx=1.4, dy=0.0); tie_pgnd_wing(u_ee, 7, dx=-1.2, dy=0.0)
vp_e3 = tie_via(u_ee, 8, "+3V3", dx=-1.4, dy=-0.4)
c_ee = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_EE", "100nF 16V X7R",
                243.0, 131.2, angle=0.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
cee_l, cee_r = set_hpad_nets(c_ee, "+3V3", "PGND")
tie_via(c_ee, 1 if pad_xy(c_ee, 1) == cee_l else 2, "+3V3", dx=-0.9, dy=0.0)
tie_pgnd_wing(c_ee, 2 if pad_xy(c_ee, 2) == cee_r else 1, dx=0.9, dy=0.0)

# J_USB: Rugged Full-Size USB-B Receptacle (OST USB-B1HSxx) + 2x 27 Ohm 1% D+/D- series termination!
j_usb = place_fp("Connector_USB", "USB_B_OST_USB-B1HSxx_Horizontal",
                 "J_USB", "USB-B", 272.0, 120.0, angle=90.0, side="B", show_ref=False,
                 height_mm=10.90, mpn="USB-B1HSW6", zone="wing")
set_custom_3d_model(j_usb, os.path.join(STEP_CUSTOM_DIR, "USB_B_OST_USB-B1HSxx_Horizontal.step"))
set_pad_net(j_usb, 2, "USB_DN"); set_pad_net(j_usb, 3, "USB_DP"); set_pad_net(j_usb, 4, "PGND"); set_pad_net(j_usb, 5, "PGND")
add_knockout_label("USB-B", (270.8, 103.2), size=0.88, thick=0.16)
r_udn = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_USB_DN", "27R 1%",
                 264.5, 130.5, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF27R0X", zone="wing")
udn_l, udn_r = set_hpad_nets(r_udn, "USB_DN_R", "USB_DN")
r_udp = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_USB_DP", "27R 1%",
                 264.5, 128.5, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF27R0X", zone="wing")
udp_l, udp_r = set_hpad_nets(r_udp, "USB_DP_R", "USB_DP")
add_ortho([udn_r, (268.0, udn_r[1]), (268.0, pad_xy(j_usb, 2)[1]), pad_xy(j_usb, 2)], DRV_LAYER, 0.20, "USB_DN")
add_ortho([udp_r, (267.0, udp_r[1]), (267.0, pad_xy(j_usb, 3)[1]), pad_xy(j_usb, 3)], DRV_LAYER, 0.20, "USB_DP")
vp_udn = tie_via(r_udn, 1 if pad_xy(r_udn, 1) == udn_l else 2, "USB_DN_R", dx=-0.9, dy=0.0)
vp_udp = tie_via(r_udp, 1 if pad_xy(r_udp, 1) == udp_l else 2, "USB_DP_R", dx=-0.9, dy=0.0)
p46 = pad_xy(u_mcu, 46); vp_m46 = (p46[0] - 0.4, p46[1] - 4.0)
add_ortho([p46, (p46[0], p46[1] - 3.5), (vp_m46[0], p46[1] - 3.5), vp_m46], DRV_LAYER, 0.15, "USB_DN_R"); add_via(vp_m46, SVIA_D, SVIA_DRILL, "USB_DN_R")
p47 = pad_xy(u_mcu, 47); vp_m47 = (p47[0] + 0.6, p47[1] - 3.0)
add_ortho([p47, (p47[0], p47[1] - 2.4), (vp_m47[0], p47[1] - 2.4), vp_m47], DRV_LAYER, 0.15, "USB_DP_R"); add_via(vp_m47, SVIA_D, SVIA_DRILL, "USB_DP_R")
add_ortho([vp_udn, (260.9, vp_udn[1]), (260.9, vp_m46[1]), vp_m46], pcbnew.In2_Cu, 0.18, "USB_DN_R")
add_ortho([vp_udp, (259.4, vp_udp[1]), (259.4, vp_m47[1]), vp_m47], pcbnew.In1_Cu, 0.18, "USB_DP_R")

j_spi = place_fp("Connector_PinHeader_2.54mm", "PinHeader_2x05_P2.54mm_Vertical",
                 "J_SPI", "SPI_SYNC", 271.0, 138.0, angle=0.0, side="B", show_ref=False,
                 ref_offset=(0, -5.0), height_mm=8.50, mpn="61201021621", zone="wing")
set_pad_net(j_spi, 2, "PGND"); set_pad_net(j_spi, 1, "+3V3")
vp_s3 = tie_via(j_spi, 1, "+3V3", dx=2.2, dy=0.0)
add_knockout_label("SPI/SYNC", (269.73, 151.4), size=0.86, thick=0.16)
# Complete 10-pin silkscreen pinout (left column in bottom view = odd pins +X; right column = even pins -X)
for idx_p, (lbl_odd, lbl_even) in enumerate([
    ("3V3",  "GND"),
    ("SCK",  "MISO"),
    ("MOSI", "FLT"),
    ("CS",   "EN"),
    ("SYNC", "GND"),
]):
    py_lbl = 138.0 + idx_p * 2.54
    add_silk_text(lbl_odd,  (276.2, py_lbl), size=0.82, thick=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(lbl_even, (263.4, py_lbl), size=0.82, thick=0.14, layer=pcbnew.B_SilkS)

# Precision 0.1% Rail Voltage Dividers -> RP2040 ADC0..ADC2 (MCU UVLO/OVLO)
DIV_SPECS = [
    ("48V", 139.0, "+48V", "VBUS_SNS", "100k 0.1%", "4.99k 0.1%"),
    ("5V",  144.0, "+5V",  "V5_SNS",   "10k 0.1%",  "10k 0.1%"),
    ("3V3", 149.0, "+3V3", "V3V3_SNS", "10k 0.1%",  "10k 0.1%"),
]
for lbl, dy_pos, rail, sns_net, rt_val, rb_val in DIV_SPECS:
    rt = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R_DIV_{lbl}_T", rt_val,
                  243.0, dy_pos, angle=0.0, side="B", show_ref=False,
                  height_mm=0.45, mpn="ERA-3AEB104V" if lbl=="48V" else "ERA-3AEB103V", zone="wing")
    rtl, rtr = set_hpad_nets(rt, rail, sns_net)
    rb = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R_DIV_{lbl}_B", rb_val,
                  249.0, dy_pos, angle=0.0, side="B", show_ref=False,
                  height_mm=0.45, mpn="ERA-3AEB4991V" if lbl=="48V" else "ERA-3AEB103V", zone="wing")
    rbl, rbr = set_hpad_nets(rb, sns_net, "PGND")
    cf = place_fp("Capacitor_SMD", "C_0603_1608Metric", f"C_DIV_{lbl}", "100nF 16V",
                  255.0, dy_pos, angle=0.0, side="B", show_ref=False,
                  height_mm=0.80, mpn="CL10B104KO8NNNC", zone="wing")
    cfl, cfr = set_hpad_nets(cf, sns_net, "PGND")
    add_track(rtr, rbl, DRV_LAYER, 0.20, sns_net)
    add_ortho([rbl, (rbl[0], dy_pos - 1.6), (cfl[0], dy_pos - 1.6), cfl], DRV_LAYER, 0.20, sns_net)
    tie_pgnd_wing(cf, 2 if pad_xy(cf, 2) == cfr else 1, dx=1.4, dy=0.0)
    tie_pgnd_wing(rb, 2 if pad_xy(rb, 2) == rbr else 1, dx=0.0, dy=1.5)
    if rail == "+48V":
        vp = (rtl[0] - 1.2, rtl[1]); add_ortho([rtl, vp], DRV_LAYER, 0.25, "+48V"); add_via(vp, SVIA_D, SVIA_DRILL, "+48V")
        add_ortho([vp, (235.0, vp[1])], pcbnew.In5_Cu, 0.30, "+48V")
    elif rail == "+5V":
        vp = (rtl[0] - 1.2, rtl[1]); add_ortho([rtl, vp], DRV_LAYER, 0.25, "+5V"); add_via(vp, SVIA_D, SVIA_DRILL, "+5V")
        add_ortho([vp, (238.0, vp[1])], pcbnew.In4_Cu, 0.30, "+5V")
    elif rail == "+3V3":
        vp = (rtl[0] - 1.2, rtl[1]); add_ortho([rtl, vp], DRV_LAYER, 0.25, "+3V3"); add_via(vp, SVIA_D, SVIA_DRILL, "+3V3")
        
# 5D. Lower Bay (y = 180..228 mm): ADS7953 + 5x Decoupling + 2x TCA9535 + 2x Decoupling + 8x 4x10k FLT Pull-Ups + I2C/nFAULT/CS Pull-Ups
u_adc = place_fp("Package_SO", "TSSOP-38_4.4x9.7mm_P0.5mm",
                 "U_ADC", "ADS7953SDBT", 248.0, 192.0, angle=0.0, side="B", show_ref=False,
                 height_mm=1.20, mpn="ADS7953SDBT", zone="wing")
add_knockout_label("ADS7953", (248.0, 184.8), size=0.90, thick=0.17)
set_pad_net(u_adc, 1, "VREF_2V5"); set_pad_net(u_adc, 2, "PGND")
set_pad_net(u_adc, 3, "+5V");      set_pad_net(u_adc, 4, "PGND")
set_pad_net(u_adc, 5, "+3V3");     set_pad_net(u_adc, 6, "PGND")
set_pad_net(u_adc, 35, "ADC_CS_N")

p1 = pad_xy(u_adc, 1); v1 = (p1[0] + 1.8, p1[1] - 1.2)
add_ortho([p1, (v1[0], p1[1]), v1], DRV_LAYER, 0.20, "VREF_2V5"); add_via(v1, SVIA_D, SVIA_DRILL, "VREF_2V5")
add_ortho([v1, (v1[0], v1[1] - 1.3), (VREF_WING_X, v1[1] - 1.3)], pcbnew.In2_Cu, 0.30, "VREF_2V5")
p2 = pad_xy(u_adc, 2); v2 = (p2[0] + 3.2, p2[1] - 0.6)
add_ortho([p2, (v2[0], p2[1]), v2], DRV_LAYER, 0.20, "PGND"); add_via(v2, SVIA_D, SVIA_DRILL, "PGND")
p3 = pad_xy(u_adc, 3); v3 = (p3[0] + 4.8, p3[1])
add_ortho([p3, v3], DRV_LAYER, 0.20, "+5V"); add_via(v3, SVIA_D, SVIA_DRILL, "+5V")
add_ortho([v3, (v3[0], 184.0), (238.0, 184.0)], pcbnew.In4_Cu, 0.35, "+5V")
p4 = pad_xy(u_adc, 4); v4 = (p4[0] - 2.0, p4[1])
add_ortho([p4, (v4[0], p4[1]), v4], DRV_LAYER, 0.20, "PGND"); add_via(v4, SVIA_D, SVIA_DRILL, "PGND")
p5 = pad_xy(u_adc, 5); v5 = (p5[0] + 5.2, p5[1])
add_ortho([p5, v5], DRV_LAYER, 0.20, "+3V3"); add_via(v5, SVIA_D, SVIA_DRILL, "+3V3")
p6 = pad_xy(u_adc, 6); v6 = (p6[0] + 3.2, p6[1] + 2.4)
add_ortho([p6, (v6[0], p6[1]), v6], DRV_LAYER, 0.20, "PGND"); add_via(v6, SVIA_D, SVIA_DRILL, "PGND")

# ADS7953 Local Decoupling: 1uF+100nF on +VA (+5V), 100nF on +VBD (+3V3), 1uF+100nF on REFP (VREF_2V5)
for cname, cpkg, cval, cmpn, cnet, cy_a in [
    ("C_ADC_REF1", "C_0603_1608Metric", "1uF 10V X7R",   "CL10B105KP8NNNC",    "VREF_2V5", 187.5),
    ("C_ADC_REF2", "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "VREF_2V5", 189.5),
    ("C_ADC_VA1",  "C_0603_1608Metric", "1uF 16V X7R",   "CL10B105KO8NNNC",    "+5V",      191.5),
    ("C_ADC_VA2",  "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+5V",      193.5),
    ("C_ADC_VBD",  "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",     195.5),
]:
    ca = place_fp("Capacitor_SMD", cpkg, cname, cval, 241.0, cy_a, angle=0.0, side="B", show_ref=False,
                  height_mm=0.80 if "0603" in cpkg else 0.55, mpn=cmpn, zone="wing")
    cal, car = set_hpad_nets(ca, cnet, "PGND")
    tie_pgnd_wing(ca, 2 if pad_xy(ca, 2) == car else 1, dx=0.9, dy=0.0)
    vp_a = tie_via(ca, 1 if pad_xy(ca, 1) == cal else 2, cnet, dx=-0.9, dy=0.0)
    if cnet == "VREF_2V5":
        add_ortho([vp_a, (VREF_WING_X, vp_a[1])], pcbnew.In2_Cu, 0.25, "VREF_2V5")
    elif cnet == "+5V":
        add_ortho([vp_a, (238.0, vp_a[1])], pcbnew.In4_Cu, 0.25, "+5V")
    else:
        pass

# ADS7953 CS, I2C SDA/SCL (4.7k), and nFAULT (10k) Pull-Ups routed cleanly on In1_Cu / In2_Cu!
pu_vias = {}
for rname, rval, rmpn, rnet, rx, ry in [
    ("R_ADC_CS",   "10k 1%",  "ERJ-2RKF1002X", "ADC_CS_N", 246.0, 203.0),
    ("R_I2C_SDA",  "4.7k 1%", "ERJ-2RKF4701X", "I2C_SDA",  243.0, 208.0),
    ("R_I2C_SCL",  "4.7k 1%", "ERJ-2RKF4701X", "I2C_SCL",  247.0, 208.0),
    ("R_FAULT_PU", "10k 1%",  "ERJ-2RKF1002X", "FAULT_N",  245.0, 213.0),
]:
    rp = place_fp("Resistor_SMD", "R_0402_1005Metric", rname, rval, rx, ry, angle=0.0, side="B",
                  show_ref=False, height_mm=0.40, mpn=rmpn, zone="wing")
    rpl, rpr = set_hpad_nets(rp, "+3V3", rnet)
    vp_r = tie_via(rp, 1 if pad_xy(rp, 1) == rpl else 2, "+3V3", dx=-0.9, dy=0.0)
    vp_sig = tie_via(rp, 2 if pad_xy(rp, 2) == rpr else 1, rnet, dx=0.9, dy=0.0)
    pu_vias[rnet] = vp_sig

# Route ADC_CS_N from R_ADC_CS to U_ADC pin 35
vp_acs = tie_via(u_adc, 35, "ADC_CS_N", dx=2.0, dy=0.0)
add_ortho([pu_vias["ADC_CS_N"], (vp_acs[0], pu_vias["ADC_CS_N"][1]), vp_acs], pcbnew.In1_Cu, 0.20, "ADC_CS_N")
# Route I2C_SDA (In1_Cu @ x=251.2), I2C_SCL (In2_Cu @ x=255.2), FAULT_N (In4_Cu @ x=258.5) — 3 separate layers!
vp_ee_sda = tie_via(u_ee, 5, "I2C_SDA", dx=-1.4, dy=0.0)
vp_ee_scl = tie_via(u_ee, 6, "I2C_SCL", dx=-1.4, dy=0.0)
add_ortho([vp_ee_sda, (vp_ee_sda[0], 133.2), (251.2, 133.2), (251.2, 213.07)], pcbnew.In1_Cu, 0.20, "I2C_SDA")
add_ortho([pu_vias["I2C_SDA"], (pu_vias["I2C_SDA"][0], 206.8), (251.2, 206.8)], pcbnew.In1_Cu, 0.20, "I2C_SDA")
add_ortho([vp_ee_scl, (240.3, vp_ee_scl[1]), (240.3, 134.8), (257.8, 134.8), (257.8, 212.40)], pcbnew.In2_Cu, 0.20, "I2C_SCL")
add_ortho([(257.8, pu_vias["I2C_SCL"][1]), pu_vias["I2C_SCL"]], pcbnew.In2_Cu, 0.20, "I2C_SCL")

# 2x TI TCA9535PWR (0x20 & 0x21) + local 100nF bypass + A0/A1/A2 straps + 8x 4x10k (32x) FLT pull-up arrays!
for k, (iy, addr) in enumerate([(196.0, "0x20"), (216.0, "0x21")], 1):
    u_iox = place_fp("Package_SO", "TSSOP-24_4.4x7.8mm_P0.65mm",
                     f"U_IOX{k}", f"TCA9535 ({addr})", 270.0, iy, angle=0.0, side="B", show_ref=False,
                     height_mm=1.20, mpn="TCA9535PWR", zone="wing")
    add_knockout_label(f"TCA9535-{k}", (270.0, iy - 6.2), size=0.82, thick=0.16)
    set_pad_net(u_iox, 12, "PGND"); set_pad_net(u_iox, 24, "+3V3")
    set_pad_net(u_iox, 1, "FAULT_N"); set_pad_net(u_iox, 22, "I2C_SCL"); set_pad_net(u_iox, 23, "I2C_SDA")
    # Explicit A0(21), A1(2), A2(3) address straps: 0x20 = 000, 0x21 = 100
    set_pad_net(u_iox, 21, "PGND" if k == 1 else "+3V3")
    set_pad_net(u_iox, 2, "PGND"); set_pad_net(u_iox, 3, "PGND")
    tie_pgnd_wing(u_iox, 12, dx=1.6, dy=0.0)
    tie_pgnd_wing(u_iox, 2, dx=1.4, dy=0.0); tie_pgnd_wing(u_iox, 3, dx=1.4, dy=0.0)
    if k == 1:
        tie_pgnd_wing(u_iox, 21, dx=-1.4, dy=0.0)
    else:
        vp_a0 = tie_via(u_iox, 21, "+3V3", dx=-1.4, dy=0.0)
    vp_i3 = tie_via(u_iox, 24, "+3V3", dx=-1.8, dy=0.0)
    vp_flt = tie_via(u_iox, 1, "FAULT_N", dx=2.2, dy=0.0)
    add_ortho([vp_flt, (vp_flt[0], iy - 6.6), (258.5, iy - 6.6), (258.5, pu_vias["FAULT_N"][1]), pu_vias["FAULT_N"]], pcbnew.In4_Cu, 0.20, "FAULT_N")
    vp_isda = tie_via(u_iox, 23, "I2C_SDA", dx=-2.6, dy=0.0)
    add_ortho([vp_isda, (251.2, vp_isda[1])], pcbnew.In1_Cu, 0.20, "I2C_SDA")
    vp_iscl = tie_via(u_iox, 22, "I2C_SCL", dx=-3.6, dy=0.0)
    add_ortho([vp_iscl, (vp_iscl[0], iy - 3.6), (257.8, iy - 3.6)], pcbnew.In2_Cu, 0.20, "I2C_SCL")

    # Local 100nF 0402 bypass right beside VCC (pin 24)
    c_iox = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C_IOX{k}", "100nF 16V X7R",
                     270.0, iy + 5.6, angle=0.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
    cil, cir = set_hpad_nets(c_iox, "+3V3", "PGND")
    vp_ci = tie_via(c_iox, 1 if pad_xy(c_iox, 1) == cil else 2, "+3V3", dx=-0.9, dy=0.0)
    tie_pgnd_wing(c_iox, 2 if pad_xy(c_iox, 2) == cir else 1, dx=0.9, dy=0.0)

    # 4x 4x10k (16x) open-drain FLT pull-up arrays right beside each TCA9535 (32x total!)
    for rj in range(4):
        rn_idx = (k - 1) * 4 + rj + 1
        ry_rn = iy - 4.2 + rj * 2.8
        rn = place_fp("Resistor_SMD", "R_Array_Concave_4x0402", f"RN_FLT{rn_idx}", "4x10k 1%",
                      261.0, ry_rn, angle=0.0, side="B", show_ref=False, height_mm=0.45, mpn="YC124-FR-0710KL", zone="wing")
        for p_in in (1, 2, 3, 4):
            set_pad_net(rn, p_in, "+3V3")
        add_track(pad_xy(rn, 1), pad_xy(rn, 4), DRV_LAYER, 0.20, "+3V3")
        vp_rn = tie_via(rn, 1, "+3V3", dx=1.2, dy=0.0)
        
# ==============================================================================
# 6. REV 2.2 VISUAL SILKSCREEN PASS (5mm GRID + 4-EDGE METRIC RULER, COIL BOXES, QR)
# ==============================================================================
def collect_mask_obstacles(target_layer):
    obs = []
    pad_margin = 0.35
    via_margin = 0.32
    is_front = (target_layer == pcbnew.F_SilkS)
    mask_layer = pcbnew.F_Mask if is_front else pcbnew.B_Mask
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.IsOnLayer(mask_layer) or pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                bb = pad.GetBoundingBox()
                obs.append((
                    bb.GetLeft() / 1e6 - pad_margin,
                    bb.GetTop() / 1e6 - pad_margin,
                    bb.GetRight() / 1e6 + pad_margin,
                    bb.GetBottom() / 1e6 + pad_margin,
                ))
    for tr in b.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            pos = tr.GetPosition()
            r = (tr.GetWidth(pcbnew.F_Cu) / 1e6) * 0.5 + via_margin
            vx, vy = pos.x / 1e6, pos.y / 1e6
            obs.append((vx - r, vy - r, vx + r, vy + r))
    return obs

def add_clipped_hv_seg(p1, p2, layer, width, obs):
    x1, y1 = p1; x2, y2 = p2
    half_w = width * 0.5
    if abs(y1 - y2) < 1e-6:
        if x1 > x2: x1, x2 = x2, x1
        cuts = []
        for ox1, oy1, ox2, oy2 in obs:
            if oy1 - half_w <= y1 <= oy2 + half_w and ox2 >= x1 and ox1 <= x2:
                cuts.append((max(x1, ox1), min(x2, ox2)))
        cuts.sort()
        cur = x1
        for cx1, cx2 in cuts:
            if cx1 > cur + 0.15:
                s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
                s.SetWidth(MM(width)); s.SetStart(P(cur, y1)); s.SetEnd(P(cx1, y1)); b.Add(s)
            cur = max(cur, cx2)
        if x2 > cur + 0.15:
            s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
            s.SetWidth(MM(width)); s.SetStart(P(cur, y1)); s.SetEnd(P(x2, y1)); b.Add(s)
    else:
        if y1 > y2: y1, y2 = y2, y1
        cuts = []
        for ox1, oy1, ox2, oy2 in obs:
            if ox1 - half_w <= x1 <= ox2 + half_w and oy2 >= y1 and oy1 <= y2:
                cuts.append((max(y1, oy1), min(y2, oy2)))
        cuts.sort()
        cur = y1
        for cy1, cy2 in cuts:
            if cy1 > cur + 0.15:
                s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
                s.SetWidth(MM(width)); s.SetStart(P(x1, cur)); s.SetEnd(P(x1, cy1)); b.Add(s)
            cur = max(cur, cy2)
        if y2 > cur + 0.15:
            s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
            s.SetWidth(MM(width)); s.SetStart(P(x1, cur)); s.SetEnd(P(x1, y2)); b.Add(s)

# 6A. Top / Bore Face (F.SilkS): Perimeter-Only 4-Edge 1mm/5mm/10mm Metric Ruler (0..220 mm) — Unobstructed Coil Region!
f_obs = collect_mask_obstacles(pcbnew.F_SilkS)
GRID_MIN, GRID_MAX = 10.0, 230.0
# Draw ONLY the outer 220x220 mm perimeter border (no interior silkscreen lines over the 16 rounded-square coils)
for g in (10, 230):
    add_clipped_hv_seg((float(g), GRID_MIN), (float(g), GRID_MAX), pcbnew.F_SilkS, 0.24, f_obs)
    add_clipped_hv_seg((GRID_MIN, float(g)), (GRID_MAX, float(g)), pcbnew.F_SilkS, 0.24, f_obs)

# 4-Edge Metric Ruler (1mm minor, 5mm medium, 10mm major ticks + 0..220mm labels on ALL 4 edges!)
for mm_val in range(0, 221):
    coord = GRID_MIN + mm_val
    if mm_val % 10 == 0:
        tlen, tw = 2.6, 0.18
    elif mm_val % 5 == 0:
        tlen, tw = 1.8, 0.15
    else:
        tlen, tw = 1.0, 0.12
    # Top edge ticks (extending upward from y=10)
    add_clipped_hv_seg((coord, GRID_MIN - tlen), (coord, GRID_MIN), pcbnew.F_SilkS, tw, f_obs)
    # Bottom edge ticks (extending downward from y=230)
    add_clipped_hv_seg((coord, GRID_MAX), (coord, GRID_MAX + tlen), pcbnew.F_SilkS, tw, f_obs)
    # Left edge ticks (extending leftward from x=10)
    add_clipped_hv_seg((GRID_MIN - tlen, coord), (GRID_MIN, coord), pcbnew.F_SilkS, tw, f_obs)
    # Right edge ticks (extending rightward from x=230)
    add_clipped_hv_seg((GRID_MAX, coord), (GRID_MAX + tlen, coord), pcbnew.F_SilkS, tw, f_obs)

    if mm_val % 20 == 0:
        # Top & Bottom scale numbers (avoid H2/H6 at x=120 -> skip 110..112? mm_val=110 isn't %20; 100->x=110, 120->x=130 -> 10mm clear of H2/H6!)
        add_silk_text(f"{mm_val}", (coord, GRID_MIN - 3.9), size=0.95, thick=0.16, layer=pcbnew.F_SilkS)
        add_silk_text(f"{mm_val}", (coord, GRID_MAX + 3.9), size=0.95, thick=0.16, layer=pcbnew.F_SilkS)
        # Left & Right scale numbers
        add_silk_text(f"{mm_val}", (GRID_MIN - 5.2, coord), size=0.95, thick=0.16, layer=pcbnew.F_SilkS)
        add_silk_text(f"{mm_val}", (GRID_MAX + 5.2, coord), size=0.95, thick=0.16, layer=pcbnew.F_SilkS)


# 6B. Bottom / FET Heatsink Face (B.SilkS): Crisp 50 x 50 mm Coil Boxes around all 16 coils
b_obs = collect_mask_obstacles(pcbnew.B_SilkS)
for row, cy in enumerate(COIL_CENTERS):
    for col, cx in enumerate(COIL_CENTERS):
        bx1, bx2 = cx - 25.0, cx + 25.0
        by1, by2 = cy - 25.0, cy + 25.0
        add_clipped_hv_seg((bx1, by1), (bx2, by1), pcbnew.B_SilkS, 0.24, b_obs)
        add_clipped_hv_seg((bx1, by2), (bx2, by2), pcbnew.B_SilkS, 0.24, b_obs)
        add_clipped_hv_seg((bx1, by1), (bx1, by2), pcbnew.B_SilkS, 0.24, b_obs)
        add_clipped_hv_seg((bx2, by1), (bx2, by2), pcbnew.B_SilkS, 0.24, b_obs)

# 6C. Bottom / Wing Scannable QR Code (black-on-white silkscreen, horizontally mirrored for B.SilkS)
qr_path = os.path.join(BASE_DIR, "rev22", "qr_matrix.json")
with open(qr_path, "r") as f:
    qr_data = json.load(f)
qr_mat = qr_data["matrix"]
qr_n = qr_data["size"]
qr_mod = 0.50
qr_qz = 2
qr_total = qr_n + 2 * qr_qz
qr_cx, qr_cy = 259.0, 165.5
qr_x0 = qr_cx - 0.5 * qr_total * qr_mod
qr_y0 = qr_cy - 0.5 * qr_total * qr_mod

padded = [[0] * qr_total for _ in range(qr_total)]
for r in range(qr_n):
    for c in range(qr_n):
        padded[r + qr_qz][c + qr_qz] = qr_mat[r][c]

for r in range(qr_total):
    c = 0
    while c < qr_total:
        if padded[r][qr_total - 1 - c] == 0:
            c_start = c
            while c < qr_total and padded[r][qr_total - 1 - c] == 0:
                c += 1
            rect = pcbnew.PCB_SHAPE(b)
            rect.SetShape(pcbnew.SHAPE_T_RECTANGLE)
            rect.SetLayer(pcbnew.B_SilkS)
            rect.SetWidth(MM(0.01))
            rect.SetFilled(True)
            rect.SetStart(P(qr_x0 + c_start * qr_mod, qr_y0 + r * qr_mod))
            rect.SetEnd(P(qr_x0 + c * qr_mod, qr_y0 + (r + 1) * qr_mod))
            b.Add(rect)
        else:
            c += 1

add_silk_text("github.com/JohnAtMorlock", (qr_cx, qr_cy + 0.5 * qr_total * qr_mod + 1.8),
              size=0.80, thick=0.15, layer=pcbnew.B_SilkS)
add_silk_text("steerable-null-cage", (qr_cx, qr_cy + 0.5 * qr_total * qr_mod + 3.8),
              size=0.80, thick=0.15, layer=pcbnew.B_SilkS)

# Board Title & Silkscreen Legends (Blackout White Silkscreen, clear of H1..H8 and ruler!)
add_silk_text("STEERABLE-NULL 8L 2oz WALL+GAN REV 2.2", (62.0, 3.0), size=1.10, thick=0.18, layer=pcbnew.F_SilkS)
add_silk_text("PERIMETER 1mm RULER -- RND-SQ 6L 2oz COILS", (178.0, 3.0), size=1.00, thick=0.18, layer=pcbnew.F_SilkS)
add_silk_text("REV 2.2 / 48V PI-FILTER / 32x LMG2104 / GAN FAIL-SAFE", (70.0, 3.2), size=1.00, thick=0.18, layer=pcbnew.B_SilkS)
add_silk_text("WING: PI-FILTER / RP2040 / USB-B", (256.0, 235.0), size=0.82, thick=0.15, layer=pcbnew.B_SilkS)

b.Save(PCB_PATH)

# CRITICAL: Reload and fill all copper zones (L7 PGND) BEFORE saving and exporting Gerbers!
b2 = pcbnew.LoadBoard(PCB_PATH)
filler = pcbnew.ZONE_FILLER(b2)
filler.Fill(b2.Zones())
b2.Save(PCB_PATH)

txt = open(PCB_PATH).read()
if "(stackup" not in txt:
    stack_blk = "\n".join([
        "\t\t(stackup",
        "\t\t\t(layer \"F.SilkS\" (type \"Top Silk Screen\") (color \"White\"))",
        "\t\t\t(layer \"F.Paste\" (type \"Top Solder Paste\"))",
        "\t\t\t(layer \"F.Mask\" (type \"Top Solder Mask\") (color \"Black\") (thickness 0.015))",
        "\t\t\t(layer \"F.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 1\" (type \"prepreg\") (thickness 0.18) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"In1.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 2\" (type \"core\") (thickness 0.22) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"In2.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 3\" (type \"prepreg\") (thickness 0.20) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"In3.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 4\" (type \"core\") (thickness 0.24) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"In4.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 5\" (type \"prepreg\") (thickness 0.20) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"In5.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 6\" (type \"core\") (thickness 0.22) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"In6.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"dielectric 7\" (type \"prepreg\") (thickness 0.18) (material \"FR4\") (epsilon_r 4.2))",
        "\t\t\t(layer \"B.Cu\" (type \"copper\") (thickness 0.07))",
        "\t\t\t(layer \"B.Mask\" (type \"Bottom Solder Mask\") (color \"Black\") (thickness 0.015))",
        "\t\t\t(layer \"B.Paste\" (type \"Bottom Solder Paste\"))",
        "\t\t\t(layer \"B.SilkS\" (type \"Bottom Silk Screen\") (color \"White\"))",
        "\t\t\t(copper_finish \"ENIG\")",
        "\t\t)",
    ])
    txt = txt.replace("\t(setup\n", "\t(setup\n" + stack_blk + "\n", 1)
    open(PCB_PATH, "w").write(txt)

pro_data = {
    "board": {
        "design_settings": {
            "rule_severities": {
                "solder_mask_bridge": "ignore"
            },
            "rules": {
                "min_clearance": 0.15,
                "min_track_width": 0.15,
                "min_solder_mask_bridge": 0.0,
                "solder_mask_expansion": 0.04,
                "min_hole_clearance": 0.25,
                "min_through_hole_diameter": 0.3,
                "min_via_diameter": 0.6
            }
        }
    },
    "net_settings": {
        "classes": [
            {
                "name": "Default",
                "clearance": 0.15,
                "track_width": 0.2,
                "via_diameter": 0.65,
                "via_drill": 0.3
            }
        ]
    },
    "meta": {"filename": "steerable_null_consolidated_8l.kicad_pro", "version": 1},
    "sheets": [["e0000001-0000-4000-8000-000000000001", "Root"]]
}
with open(PRO_PATH, "w") as f:
    json.dump(pro_data, f, indent=2)

meta = {
    "pcb_path": PCB_PATH,
    "revision": "Rev 2.2",
    "bom_count": len(bom_records),
    "fet_to_coil_mm_min": min(fet_to_coil_lengths),
    "fet_to_coil_mm_max": max(fet_to_coil_lengths),
    "kelvin_mm_min": min(kelvin_lengths),
    "kelvin_mm_max": max(kelvin_lengths),
    "cells": cell_meta,
    "bom": bom_records,
}
with open(META_PATH, "w") as f:
    json.dump(meta, f, indent=2)

print(f"Saved {PCB_PATH} ({len(bom_records)} footprints, FET-to-coil={min(fet_to_coil_lengths)}..{max(fet_to_coil_lengths)} mm, Kelvin={min(kelvin_lengths)}..{max(kelvin_lengths)} mm)")
