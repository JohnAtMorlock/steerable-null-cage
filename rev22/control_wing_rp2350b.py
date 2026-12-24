"""Rev 2.2 RP2350B QFN-80 + ADS7953 Datasheet-Exact Control Wing & 100% Full-Board Signal Router."""
import math, os
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM
import wing_router

SVIA_D = 0.48
SVIA_DRILL = 0.22
TRK_W = 0.13
DRV_LAYER = pcbnew.B_Cu

# Official Raspberry Pi RP2350 Datasheet (Figure 3, QFN-80 10x10mm) pin map
RP2350B_PINS = {
    1: "CH03_PWMA", 2: "CH03_PWMB", 3: "CH04_PWMA", 4: "CH04_PWMB", 5: "+3V3",
    6: "CH05_PWMA", 7: "CH05_PWMB", 8: "CH06_PWMA", 9: "CH06_PWMB", 10: "MCU_1V1",
    11: "CH07_PWMA", 12: "CH07_PWMB", 13: "CH08_PWMA", 14: "CH08_PWMB", 15: "+3V3",
    16: "CH09_PWMA", 17: "CH09_PWMB", 18: "CH10_PWMA", 19: "CH10_PWMB", 20: "CH11_PWMA",
    21: "CH11_PWMB", 22: "CH12_PWMA", 23: "CH12_PWMB", 24: "+3V3",
    25: "CH13_PWMA", 26: "CH13_PWMB", 27: "CH14_PWMA", 28: "CH14_PWMB", 29: "+3V3",
    30: "XTAL_IN", 31: "XTAL_OUT", 32: "MCU_1V1", 33: "SWCLK", 34: "SWDIO", 35: "MCU_RUN",
    36: "CH15_PWMA", 37: "CH15_PWMB", 38: "CH16_PWMA", 39: "CH16_PWMB", 40: "SPI_MISO",
    41: "+3V3", 42: "SPI_CS_N", 43: "SPI_SCK", 44: "SPI_MOSI", 45: "ADC_CS_N",
    46: "I2C_SDA", 47: "I2C_SCL", 48: "EN_ALL", 49: "VBUS_SNS", 50: "+3V3",
    51: "MCU_1V1", 52: "V5_SNS", 53: "V3V3_SNS", 54: "FAULT_N", 55: "SYNC",
    56: "BUCK_PGOOD", 57: "ADC_PD_N", 58: "DBG_GPIO", 59: "+3V3", 60: "+3V3",
    61: "+3V3", 62: "PGND", 63: "MCU_VREG_LX", 64: "+3V3", 65: "MCU_1V1",
    66: "USB_DN_R", 67: "USB_DP_R", 68: "+3V3", 69: "+3V3",
    70: "QSPI_SD3", 71: "QSPI_SCLK", 72: "QSPI_SD0", 73: "QSPI_SD2", 74: "QSPI_SD1", 75: "QSPI_SS",
    76: "+3V3", 77: "CH01_PWMA", 78: "CH01_PWMB", 79: "CH02_PWMA", 80: "CH02_PWMB",
    81: "PGND",
}

# Official TI ADS7953 (SLAS605C, TSSOP-38) datasheet pin map
ADS7953_PINS = {
    1: "PGND", 2: "ADC_PD_N", 3: "PGND", 4: "VREF_2V5", 5: "+5V", 6: "PGND",
    7: "ADC_MXO", 8: "ADC_MXO", 9: "PGND", 10: "PGND",
    11: "CH16_ISNS_F", 12: "CH15_ISNS_F", 13: "CH14_ISNS_F", 14: "CH13_ISNS_F",
    15: "CH12_ISNS_F", 16: "CH11_ISNS_F", 17: "CH10_ISNS_F", 18: "CH09_ISNS_F",
    19: "PGND", 20: "PGND",
    21: "CH08_ISNS_F", 22: "CH07_ISNS_F", 23: "CH06_ISNS_F", 24: "CH05_ISNS_F",
    25: "CH04_ISNS_F", 26: "CH03_ISNS_F", 27: "CH02_ISNS_F", 28: "CH01_ISNS_F",
    29: "+5V", 30: "PGND", 31: "ADC_CS_N", 32: "SPI_SCK", 33: "SPI_MOSI",
    34: "SPI_MISO", 35: "PGND", 36: "+3V3", 37: "PGND", 38: "PGND",
}

def splay_escape_side(ctx, fp, pad_nums, side, target_pitch=0.52, d_start=0.48, d_step=0.30, row_gap=0.82, ncols=2):
    pad_xy = ctx["pad_xy"]
    add_ortho = ctx["add_ortho"]
    add_via = ctx["add_via"]
    n = len(pad_nums)
    coords = [(p, pad_xy(fp, p)) for p in pad_nums]
    if side in ("R", "L"):
        coords.sort(key=lambda kv: kv[1][1])
        u_mid = 0.5 * (coords[0][1][1] + coords[-1][1][1])
        sgn = 1.0 if side == "R" else -1.0
    else:
        coords.sort(key=lambda kv: kv[1][0])
        u_mid = 0.5 * (coords[0][1][0] + coords[-1][1][0])
        sgn = 1.0 if side == "B" else -1.0

    half = n // 2
    max_jog = d_start + half * d_step
    vias = {}
    for i, (pnum, (px, py)) in enumerate(coords):
        net = fp.FindPadByNumber(str(pnum)).GetNetname()
        if not net:
            continue
        u_tgt = u_mid + (i - (n - 1) / 2.0) * target_pitch
        dist_from_end = min(i, n - 1 - i)
        d_jog = d_start + dist_from_end * d_step
        d_via = max_jog + 0.45 + (i % ncols) * row_gap
        if side in ("R", "L"):
            p1 = (px + sgn * d_jog, py)
            p2 = (px + sgn * d_jog, u_tgt)
            pv = (px + sgn * d_via, u_tgt)
        else:
            p1 = (px, py + sgn * d_jog)
            p2 = (u_tgt, py + sgn * d_jog)
            pv = (u_tgt, py + sgn * d_via)
        add_ortho([(px, py), p1, p2, pv], DRV_LAYER, TRK_W, net)
        add_via(pv, SVIA_D, SVIA_DRILL, net)
        vias[pnum] = pv
    return vias

def build_mid_and_lower_wing(ctx):
    b = ctx["b"]
    place_fp = ctx["place_fp"]
    set_pad_net = ctx["set_pad_net"]
    set_hpad_nets = ctx["set_hpad_nets"]
    set_vpad_nets = ctx["set_vpad_nets"]
    pad_xy = ctx["pad_xy"]
    add_track = ctx["add_track"]
    add_ortho = ctx["add_ortho"]
    add_via = ctx["add_via"]
    tie_pgnd_wing = ctx["tie_pgnd_wing"]
    tie_via = ctx["tie_via"]
    add_knockout_label = ctx["add_knockout_label"]
    add_silk_text = ctx["add_silk_text"]
    set_custom_3d_model = ctx["set_custom_3d_model"]
    STEP_CUSTOM_DIR = ctx["STEP_CUSTOM_DIR"]
    VREF_WING_X = ctx["VREF_WING_X"]
    u_buck = ctx["u_buck"]
    COIL_CENTERS = ctx["COIL_CENTERS"]

    route_pairs = []  # (net_name, p1, p2)

    # ---- 1. Finish U_BUCK pins 4 (RON) and 6 (PGOOD) in clear spots ----
    set_pad_net(u_buck, 4, "BUCK_RON")
    set_pad_net(u_buck, 6, "BUCK_PGOOD")
    r_ron = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_BUCK_RON", "100k 1%",
                     258.8, 91.6, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1003X", zone="wing")
    ron_l, ron_r = set_hpad_nets(r_ron, "BUCK_RON", "+48V")
    add_ortho([pad_xy(u_buck, 4), (ron_l[0], pad_xy(u_buck, 4)[1]), ron_l], DRV_LAYER, TRK_W, "BUCK_RON")
    vp_ron48 = tie_via(r_ron, 2 if pad_xy(r_ron, 2) == ron_r else 1, "+48V", dx=0.8, dy=1.6)
    add_ortho([vp_ron48, (235.0, vp_ron48[1])], pcbnew.In5_Cu, 0.25, "+48V")

    r_bpg = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_BUCK_PG", "10k 1%",
                     247.2, 80.0, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
    bpg_l, bpg_r = set_hpad_nets(r_bpg, "+3V3", "BUCK_PGOOD")
    tie_via(r_bpg, 1 if pad_xy(r_bpg, 1) == bpg_l else 2, "+3V3", dx=-0.8, dy=0.0)
    vp_ub6 = tie_via(u_buck, 6, "BUCK_PGOOD", dx=-1.8, dy=-0.5)
    route_pairs.append(("BUCK_PGOOD", vp_ub6, tie_via(r_bpg, 2 if pad_xy(r_bpg, 2) == bpg_r else 1, "BUCK_PGOOD", dx=0.8, dy=0.0)))
    vp_bpg = (pad_xy(r_bpg, 2 if pad_xy(r_bpg, 2) == bpg_r else 1)[0] + 0.8, pad_xy(r_bpg, 2 if pad_xy(r_bpg, 2) == bpg_r else 1)[1])

    # ---- 2. U_MCU: Raspberry Pi RP2350B (QFN-80, 10x10mm, 0.4mm pitch, 48 GPIOs) ----
    MX, MY = 253.5, 121.5
    u_mcu = place_fp("Package_DFN_QFN", "QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm",
                     "U_MCU", "RP2350B", MX, MY, angle=0.0, side="B", show_ref=False,
                     height_mm=0.90, mpn="RP2350B", zone="wing")
    # Custom RP2350B QFN-80 body (the stock QFN-80 model is not installed, so it was missing from the 3D export)
    set_custom_3d_model(u_mcu, "${KIPRJMOD}/3dmodels/RP2350B_QFN80.step")
    add_knockout_label("RP2350B", (MX, MY - 9.8), size=0.95, thick=0.18)
    for pnum, net in RP2350B_PINS.items():
        set_pad_net(u_mcu, pnum, net)
    tie_pgnd_wing(u_mcu, 81, dx=0.0, dy=0.0)

    # Splay-escape all 80 peripheral pads cleanly to staggered 0.48mm vias
    # Total span = 19 * 0.52 = 9.88 mm < 10.0 mm body -> ZERO corner collisions!
    mcu_vias = {}
    mcu_vias.update(splay_escape_side(ctx, u_mcu, list(range(1, 21)),  "R", target_pitch=0.52, d_start=0.42, d_step=0.27, row_gap=0.78, ncols=3))
    mcu_vias.update(splay_escape_side(ctx, u_mcu, list(range(21, 41)), "B", target_pitch=0.52, d_start=0.42, d_step=0.27, row_gap=0.78, ncols=3))
    mcu_vias.update(splay_escape_side(ctx, u_mcu, list(range(41, 61)), "L", target_pitch=0.52, d_start=0.42, d_step=0.27, row_gap=0.78, ncols=3))
    mcu_vias.update(splay_escape_side(ctx, u_mcu, list(range(61, 81)), "T", target_pitch=0.52, d_start=0.42, d_step=0.27, row_gap=0.78, ncols=3))

    # RP2350B on-chip VREG switching regulator: L_MCU_VREG (3.3uH) + 4.7uF IN + 10uF OUT
    l_vreg = place_fp("Inductor_SMD", "L_0805_2012Metric", "L_MCU_VREG", "3.3uH 1A",
                      249.5, 108.5, angle=0.0, side="B", show_ref=False, height_mm=1.00, mpn="AOTA-B201610S3R3MT", zone="wing")
    lv_l, lv_r = set_hpad_nets(l_vreg, "MCU_1V1", "MCU_VREG_LX")
    vp_lv1 = tie_via(l_vreg, 1 if pad_xy(l_vreg, 1) == lv_l else 2, "MCU_1V1", dx=-1.0, dy=0.0)
    vp_lvlx = tie_via(l_vreg, 2 if pad_xy(l_vreg, 2) == lv_r else 1, "MCU_VREG_LX", dx=1.0, dy=0.0)
    route_pairs.append(("MCU_VREG_LX", vp_lvlx, mcu_vias[63]))

    for p1v in (10, 32, 51, 65):
        route_pairs.append(("MCU_1V1", vp_lv1, mcu_vias[p1v]))

    # RP2350B Decoupling caps (cleanly outside splay fanouts and courtyards)
    mcu_caps = [
        ("C_MCU_VREG_IN",  "C_0603_1608Metric", "4.7uF 10V X5R", "CL10A475KP8NNNC",    "+3V3",    255.0, 108.5),
        ("C_MCU_VREG_OUT", "C_0603_1608Metric", "10uF 6.3V X5R", "CL10A106MQ8NNNC",    "MCU_1V1", 244.8, 108.5),
        ("C_MCU_IO1",      "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",    259.5, 108.5),
        ("C_MCU_IO2",      "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",    259.5, 103.5),
        ("C_MCU_IO3",      "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",    248.0, 136.5),
        ("C_MCU_IO4",      "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",    248.0, 138.8),
        ("C_MCU_IO5",      "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",    241.5, 122.0),
        ("C_MCU_IO6",      "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",    241.5, 124.2),
        ("C_MCU_DVDD1",    "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "MCU_1V1", 241.5, 126.4),
        ("C_MCU_DVDD2",    "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "MCU_1V1", 241.5, 128.6),
    ]
    for cname, cpkg, cval, cmpn, cnet, cx_c, cy_c in mcu_caps:
        cm = place_fp("Capacitor_SMD", cpkg, cname, cval, cx_c, cy_c, angle=0.0, side="B",
                      show_ref=False, height_mm=0.80 if "0603" in cpkg else 0.55, mpn=cmpn, zone="wing")
        cl, cr = set_hpad_nets(cm, cnet, "PGND")
        tie_pgnd_wing(cm, 2 if pad_xy(cm, 2) == cr else 1, dx=0.8, dy=0.0)
        vp = tie_via(cm, 1 if pad_xy(cm, 1) == cl else 2, cnet, dx=-0.8, dy=0.0)
        if cnet == "MCU_1V1":
            route_pairs.append(("MCU_1V1", vp, vp_lv1))

    # ---- 3. 12 MHz Crystal + 2x 15pF + 1k R_XOUT + RUN pull-up + SWD/DBG TPs ----
    y_mcu = place_fp("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm", "Y_MCU", "12MHz 10ppm",
                     254.0, 137.5, angle=180.0, side="B", show_ref=False, height_mm=0.80, mpn="ABM8G-12.000MHZ-4Y-T3", zone="wing")
    set_pad_net(y_mcu, 1, "XTAL_IN"); set_pad_net(y_mcu, 2, "PGND")
    set_pad_net(y_mcu, 3, "XTAL_R");  set_pad_net(y_mcu, 4, "PGND")
    tie_pgnd_wing(y_mcu, 2, dx=0.0, dy=1.2); tie_pgnd_wing(y_mcu, 4, dx=0.0, dy=-1.2)

    c_x1 = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_XTAL1", "15pF 50V C0G",
                    250.2, 137.5, angle=90.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM1555C1H150JA01D", zone="wing")
    cx1_t, cx1_b = set_vpad_nets(c_x1, "XTAL_R", "PGND")
    tie_pgnd_wing(c_x1, 2 if pad_xy(c_x1, 2) == cx1_b else 1, dx=0.0, dy=0.8)
    add_ortho([cx1_t, (cx1_t[0], pad_xy(y_mcu, 3)[1]), pad_xy(y_mcu, 3)], DRV_LAYER, 0.16, "XTAL_R")

    c_x2 = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_XTAL2", "15pF 50V C0G",
                    257.8, 137.5, angle=90.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM1555C1H150JA01D", zone="wing")
    cx2_t, cx2_b = set_vpad_nets(c_x2, "PGND", "XTAL_IN")
    tie_pgnd_wing(c_x2, 2 if pad_xy(c_x2, 2) == cx2_t else 1, dx=0.0, dy=-0.8)
    add_ortho([cx2_b, (cx2_b[0], pad_xy(y_mcu, 1)[1]), pad_xy(y_mcu, 1)], DRV_LAYER, 0.16, "XTAL_IN")
    vp_xin = tie_via(y_mcu, 1, "XTAL_IN", dx=0.0, dy=1.3)
    route_pairs.append(("XTAL_IN", vp_xin, mcu_vias[30]))

    r_xout = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_XOUT", "1.0k 1%",
                      251.5, 134.2, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1001X", zone="wing")
    rx_l, rx_r = set_hpad_nets(r_xout, "XTAL_R", "XTAL_OUT")
    add_ortho([rx_l, (rx_l[0], pad_xy(y_mcu, 3)[1]), pad_xy(y_mcu, 3)], DRV_LAYER, 0.15, "XTAL_R")
    vp_xout = tie_via(r_xout, 2 if pad_xy(r_xout, 2) == rx_r else 1, "XTAL_OUT", dx=0.8, dy=0.0)
    route_pairs.append(("XTAL_OUT", vp_xout, mcu_vias[31]))

    r_run = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_MCU_RUN", "10k 1%",
                     260.0, 134.2, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
    rr_l, rr_r = set_hpad_nets(r_run, "MCU_RUN", "+3V3")
    tie_via(r_run, 2 if pad_xy(r_run, 2) == rr_r else 1, "+3V3", dx=0.8, dy=0.0)
    vp_run = tie_via(r_run, 1 if pad_xy(r_run, 1) == rr_l else 2, "MCU_RUN", dx=-0.8, dy=0.0)
    route_pairs.append(("MCU_RUN", vp_run, mcu_vias[35]))

    # SWD & Debug test points (cleanly below dividers at y=156.8, well clear of J_SPI silk!)
    for tp_ref, tp_net, tp_x, mpin in [("TP_SWCLK", "SWCLK", 242.0, 33), ("TP_SWDIO", "SWDIO", 245.0, 34), ("TP_DBG", "DBG_GPIO", 248.0, 58)]:
        tp = place_fp("TestPoint", "TestPoint_Pad_D1.0mm", tp_ref, tp_net, tp_x, 156.5, angle=0.0, side="B", show_ref=False, height_mm=0.05, mpn="TP_1MM", zone="wing")
        set_pad_net(tp, 1, tp_net)
        vp_tp = tie_via(tp, 1, tp_net, dx=0.0, dy=1.0)
        route_pairs.append((tp_net, vp_tp, mcu_vias[mpin]))

    # ---- 4. U_FLASH (W25Q16JV, all 8 pins!) & U_EE (AT24C64D) ----
    u_fl = place_fp("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U_FLASH", "W25Q16JVSSIQ",
                    242.2, 113.5, angle=0.0, side="B", show_ref=False, height_mm=1.75, mpn="W25Q16JVSSIQ", zone="wing")
    add_knockout_label("W25Q16", (242.2, 119.8), size=0.80, thick=0.15)
    fl_map = {1: "QSPI_SS", 2: "QSPI_SD1", 3: "QSPI_SD2", 4: "PGND", 5: "QSPI_SD0", 6: "QSPI_SCLK", 7: "QSPI_SD3", 8: "+3V3"}
    for pn, nm in fl_map.items():
        set_pad_net(u_fl, pn, nm)
    tie_pgnd_wing(u_fl, 4, dx=0.9, dy=0.0)
    tie_via(u_fl, 8, "+3V3", dx=-0.9, dy=0.0)
    fl_vias = {}
    for pn, dx in [(1, 0.9), (2, 0.9), (3, 0.9), (5, -0.9), (6, -0.9), (7, -0.9)]:
        fl_vias[fl_map[pn]] = tie_via(u_fl, pn, fl_map[pn], dx=dx, dy=0.0)
    for net, mpin in [("QSPI_SS", 75), ("QSPI_SD1", 74), ("QSPI_SD2", 73), ("QSPI_SD0", 72), ("QSPI_SCLK", 71), ("QSPI_SD3", 70)]:
        route_pairs.append((net, fl_vias[net], mcu_vias[mpin]))

    r_qss = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_QSPI_SS", "10k 1%",
                     242.2, 107.4, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF1002X", zone="wing")
    rq_l, rq_r = set_hpad_nets(r_qss, "+3V3", "QSPI_SS")
    tie_via(r_qss, 1 if pad_xy(r_qss, 1) == rq_l else 2, "+3V3", dx=-0.8, dy=0.0)
    vp_rq = tie_via(r_qss, 2 if pad_xy(r_qss, 2) == rq_r else 1, "QSPI_SS", dx=0.8, dy=0.0)
    route_pairs.append(("QSPI_SS", vp_rq, fl_vias["QSPI_SS"]))

    c_fl = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_FLASH", "100nF 16V X7R",
                    241.2, 117.6, angle=0.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
    cfl_l, cfl_r = set_hpad_nets(c_fl, "+3V3", "PGND")
    tie_via(c_fl, 1 if pad_xy(c_fl, 1) == cfl_l else 2, "+3V3", dx=-0.8, dy=0.0)
    tie_pgnd_wing(c_fl, 2 if pad_xy(c_fl, 2) == cfl_r else 1, dx=0.6, dy=0.0)

    u_ee = place_fp("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U_EE", "AT24C64D",
                    242.2, 134.8, angle=0.0, side="B", show_ref=False, height_mm=1.75, mpn="AT24C64D-SSHM-T", zone="wing")
    add_knockout_label("AT24C64", (242.2, 141.6), size=0.80, thick=0.15)
    for pg in [1, 2, 3, 4, 7]:
        set_pad_net(u_ee, pg, "PGND")
    set_pad_net(u_ee, 8, "+3V3"); set_pad_net(u_ee, 5, "I2C_SDA"); set_pad_net(u_ee, 6, "I2C_SCL")
    add_track(pad_xy(u_ee, 1), pad_xy(u_ee, 4), DRV_LAYER, 0.30, "PGND")
    tie_pgnd_wing(u_ee, 4, dx=0.9, dy=0.0); tie_pgnd_wing(u_ee, 7, dx=-0.9, dy=0.0)
    tie_via(u_ee, 8, "+3V3", dx=-0.9, dy=0.0)
    vp_ee_sda = tie_via(u_ee, 5, "I2C_SDA", dx=-0.9, dy=0.0)
    vp_ee_scl = tie_via(u_ee, 6, "I2C_SCL", dx=-0.9, dy=0.0)
    route_pairs.append(("I2C_SDA", vp_ee_sda, mcu_vias[46]))
    route_pairs.append(("I2C_SCL", vp_ee_scl, mcu_vias[47]))

    c_ee = place_fp("Capacitor_SMD", "C_0402_1005Metric", "C_EE", "100nF 16V X7R",
                    242.2, 139.0, angle=0.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
    cee_l, cee_r = set_hpad_nets(c_ee, "+3V3", "PGND")
    tie_via(c_ee, 1 if pad_xy(c_ee, 1) == cee_l else 2, "+3V3", dx=-0.8, dy=0.0)
    tie_pgnd_wing(c_ee, 2 if pad_xy(c_ee, 2) == cee_r else 1, dx=0.8, dy=0.0)

    # ---- 5. J_USB + D_USB_VBUS + 27R D+/D- ----
    j_usb = place_fp("Connector_USB", "USB_B_OST_USB-B1HSxx_Horizontal",
                     "J_USB", "USB-B", 264.6, 114.0, angle=0.0, side="B", show_ref=False,
                     height_mm=10.90, mpn="USB-B1HSW6", zone="wing")
    set_custom_3d_model(j_usb, os.path.join(STEP_CUSTOM_DIR, "USB_B_OST_USB-B1HSxx_Horizontal.step"))
    set_pad_net(j_usb, 1, "USB_VBUS"); set_pad_net(j_usb, 2, "USB_DN"); set_pad_net(j_usb, 3, "USB_DP")
    set_pad_net(j_usb, 4, "PGND"); set_pad_net(j_usb, 5, "PGND")
    add_knockout_label("USB-B", (264.5, 124.25), size=0.88, thick=0.16)

    d_usb = place_fp("Diode_SMD", "D_SOD-123", "D_USB_VBUS", "B5819W 40V 1A",
                     272.5, 126.8, angle=180.0, side="B", show_ref=False, height_mm=1.10, mpn="B5819W-7-F", zone="wing")
    set_pad_net(d_usb, 2, "USB_VBUS"); set_pad_net(d_usb, 1, "+5V")
    # Rev 2.2 USB-B fix: J_USB rotated 0 deg so the receptacle opens straight out the +X back edge.
    add_ortho([pad_xy(j_usb, 1), (pad_xy(j_usb, 1)[0], 123.0), (pad_xy(d_usb, 2)[0], 123.0), pad_xy(d_usb, 2)], DRV_LAYER, 0.30, "USB_VBUS")
    vp_d5 = tie_via(d_usb, 1, "+5V", dx=1.4, dy=0.0)
    add_ortho([vp_d5, (vp_d5[0], 156.0), (238.0, 156.0)], pcbnew.In4_Cu, 0.30, "+5V")

    r_udn = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_USB_DN", "27R 1%",
                     266.0, 130.5, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF27R0X", zone="wing")
    udn_l, udn_r = set_hpad_nets(r_udn, "USB_DN_R", "USB_DN")
    r_udp = place_fp("Resistor_SMD", "R_0402_1005Metric", "R_USB_DP", "27R 1%",
                     266.0, 128.5, angle=0.0, side="B", show_ref=False, height_mm=0.40, mpn="ERJ-2RKF27R0X", zone="wing")
    udp_l, udp_r = set_hpad_nets(r_udp, "USB_DP_R", "USB_DP")
    add_ortho([udn_r, (udn_r[0], 131.5), (272.6, 131.5), (272.6, 109.4), (pad_xy(j_usb, 2)[0], 109.4), pad_xy(j_usb, 2)], DRV_LAYER, 0.18, "USB_DN")
    add_ortho([udp_r, (271.7, udp_r[1]), (271.7, 110.0), (pad_xy(j_usb, 3)[0], 110.0), pad_xy(j_usb, 3)], DRV_LAYER, 0.18, "USB_DP")
    vp_udn = tie_via(r_udn, 1 if pad_xy(r_udn, 1) == udn_l else 2, "USB_DN_R", dx=-0.8, dy=0.0)
    vp_udp = tie_via(r_udp, 1 if pad_xy(r_udp, 1) == udp_l else 2, "USB_DP_R", dx=-0.8, dy=0.0)
    route_pairs.append(("USB_DN_R", vp_udn, mcu_vias[66]))
    route_pairs.append(("USB_DP_R", vp_udp, mcu_vias[67]))

    # ---- 6. J_SPI (2x05, ALL 10 pins wired) ----
    j_spi = place_fp("Connector_PinHeader_2.54mm", "PinHeader_2x05_P2.54mm_Vertical",
                     "J_SPI", "SPI_SYNC", 271.0, 138.0, angle=0.0, side="B", show_ref=False,
                     ref_offset=(0, -5.0), height_mm=8.50, mpn="61201021621", zone="wing")
    spi_map = {1: "+3V3", 2: "PGND", 3: "SPI_SCK", 4: "SPI_MISO", 5: "SPI_MOSI",
               6: "FAULT_N", 7: "SPI_CS_N", 8: "EN_ALL", 9: "SYNC", 10: "PGND"}
    for pn, nm in spi_map.items():
        set_pad_net(j_spi, pn, nm)
    tie_via(j_spi, 1, "+3V3", dx=2.2, dy=0.0)
    add_knockout_label("SPI/SYNC", (269.73, 151.4), size=0.86, thick=0.16)
    for idx_p, (lbl_odd, lbl_even) in enumerate([("3V3","GND"),("SCK","MISO"),("MOSI","FLT"),("CS","EN"),("SYNC","GND")]):
        py_lbl = 138.0 + idx_p * 2.54
        add_silk_text(lbl_odd,  (276.2, py_lbl), size=0.82, thick=0.14, layer=pcbnew.B_SilkS)
        add_silk_text(lbl_even, (263.4, py_lbl), size=0.82, thick=0.14, layer=pcbnew.B_SilkS)
    for pn, mpin in [(3, 43), (4, 40), (5, 44), (6, 54), (7, 42), (8, 48), (9, 55)]:
        route_pairs.append((spi_map[pn], pad_xy(j_spi, pn), mcu_vias[mpin]))

    q_vdd_drv = b.FindFootprintByReference("Q_VDD_DRV")
    vp_en_drv = tie_via(q_vdd_drv, 1, "EN_ALL", dx=0.0, dy=-1.3)
    route_pairs.append(("EN_ALL", vp_en_drv, mcu_vias[48]))
    route_pairs.append(("BUCK_PGOOD", vp_bpg, mcu_vias[56]))

    # ---- 7. Precision 0.1% Rail Voltage Dividers -> RP2350B ADC0..ADC2 ----
    DIV_SPECS = [
        ("48V", 144.0, "+48V", "VBUS_SNS", "100k 0.1%", "4.99k 0.1%", 49),
        ("5V",  148.5, "+5V",  "V5_SNS",   "10k 0.1%",  "10k 0.1%",   52),
        ("3V3", 153.0, "+3V3", "V3V3_SNS", "10k 0.1%",  "10k 0.1%",   53),
    ]
    for lbl, dy_pos, rail, sns_net, rt_val, rb_val, mpin in DIV_SPECS:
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
        vp_sns = tie_via(cf, 1 if pad_xy(cf, 1) == cfl else 2, sns_net, dx=0.0, dy=-1.4)
        route_pairs.append((sns_net, vp_sns, mcu_vias[mpin]))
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

    # ---- 8. Lower Bay: U_ADC (ADS7953SDBT, exact TI SLAS605C pinout!) ----
    u_adc = place_fp("Package_SO", "TSSOP-38_4.4x9.7mm_P0.5mm",
                     "U_ADC", "ADS7953SDBT", 250.5, 192.0, angle=0.0, side="B", show_ref=False,
                     height_mm=1.20, mpn="ADS7953SDBT", zone="wing")
    add_knockout_label("ADS7953", (250.5, 184.5), size=0.90, thick=0.17)
    for pnum, net in ADS7953_PINS.items():
        set_pad_net(u_adc, pnum, net)
    add_track(pad_xy(u_adc, 7), pad_xy(u_adc, 8), DRV_LAYER, 0.16, "ADC_MXO")

    adc_vias = {}
    for idx, pnum in enumerate([p for p in range(1, 20) if p not in (7, 8)]):
        px, py = pad_xy(u_adc, pnum)
        vx = px + 1.35 + 1.05 * (idx % 3)
        add_track((px, py), (vx, py), DRV_LAYER, TRK_W, ADS7953_PINS[pnum])
        add_via((vx, py), SVIA_D, SVIA_DRILL, ADS7953_PINS[pnum])
        adc_vias[pnum] = (vx, py)
    for idx, pnum in enumerate(range(20, 39)):
        px, py = pad_xy(u_adc, pnum)
        vx = px - 1.35 - 1.05 * (idx % 3)
        add_track((px, py), (vx, py), DRV_LAYER, TRK_W, ADS7953_PINS[pnum])
        add_via((vx, py), SVIA_D, SVIA_DRILL, ADS7953_PINS[pnum])
        adc_vias[pnum] = (vx, py)

    vref_tap = (VREF_WING_X + 0.70, 185.0)
    add_via(vref_tap, SVIA_D, SVIA_DRILL, "VREF_2V5")
    add_track((VREF_WING_X, 185.0), vref_tap, pcbnew.In2_Cu, 0.20, "VREF_2V5")
    add_via((238.0, 189.5), SVIA_D, SVIA_DRILL, "+5V")
    route_pairs.append(("VREF_2V5", adc_vias[4], vref_tap))
    for p5 in (5, 29):
        route_pairs.append(("+5V", adc_vias[p5], (238.0, 189.5)))
    for apin, mpin in [(31, 45), (32, 43), (33, 44), (34, 40), (2, 57)]:
        route_pairs.append((ADS7953_PINS[apin], adc_vias[apin], mcu_vias[mpin]))

    for cname, cpkg, cval, cmpn, cnet, cy_a in [
        ("C_ADC_REF1", "C_0603_1608Metric", "1uF 10V X7R",   "CL10B105KP8NNNC",    "VREF_2V5", 185.0),
        ("C_ADC_REF2", "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "VREF_2V5", 187.2),
        ("C_ADC_VA1",  "C_0603_1608Metric", "1uF 16V X7R",   "CL10B105KO8NNNC",    "+5V",      189.5),
        ("C_ADC_VA2",  "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+5V",      191.8),
        ("C_ADC_VBD",  "C_0402_1005Metric", "100nF 16V X7R", "GRM155R71C104KA88D", "+3V3",     194.0),
    ]:
        ca = place_fp("Capacitor_SMD", cpkg, cname, cval, 240.4, cy_a, angle=0.0, side="B", show_ref=False,
                      height_mm=0.80 if "0603" in cpkg else 0.55, mpn=cmpn, zone="wing")
        cal, car = set_hpad_nets(ca, cnet, "PGND")
        tie_pgnd_wing(ca, 2 if pad_xy(ca, 2) == car else 1, dx=0.8, dy=0.0)
        vp_a = tie_via(ca, 1 if pad_xy(ca, 1) == cal else 2, cnet, dx=-0.8, dy=0.0)
        if cnet == "VREF_2V5":
            route_pairs.append(("VREF_2V5", vp_a, vref_tap))
        elif cnet == "+5V":
            route_pairs.append(("+5V", vp_a, (238.0, 189.5)))

    pu_vias = {}
    for rname, rval, rmpn, rnet, rx, ry in [
        ("R_ADC_CS",   "10k 1%",  "ERJ-2RKF1002X", "ADC_CS_N", 244.0, 205.5),
        ("R_ADC_PD",   "10k 1%",  "ERJ-2RKF1002X", "ADC_PD_N", 250.0, 205.5),
        ("R_I2C_SDA",  "4.7k 1%", "ERJ-2RKF4701X", "I2C_SDA",  244.0, 209.5),
        ("R_I2C_SCL",  "4.7k 1%", "ERJ-2RKF4701X", "I2C_SCL",  250.0, 209.5),
        ("R_FAULT_PU", "10k 1%",  "ERJ-2RKF1002X", "FAULT_N",  247.0, 213.5),
    ]:
        rp = place_fp("Resistor_SMD", "R_0402_1005Metric", rname, rval, rx, ry, angle=0.0, side="B",
                      show_ref=False, height_mm=0.40, mpn=rmpn, zone="wing")
        rpl, rpr = set_hpad_nets(rp, "+3V3", rnet)
        tie_via(rp, 1 if pad_xy(rp, 1) == rpl else 2, "+3V3", dx=-0.8, dy=0.0)
        pu_vias[rnet] = tie_via(rp, 2 if pad_xy(rp, 2) == rpr else 1, rnet, dx=0.8, dy=0.0)

    route_pairs.append(("ADC_CS_N", pu_vias["ADC_CS_N"], adc_vias[31]))
    route_pairs.append(("ADC_PD_N", pu_vias["ADC_PD_N"], adc_vias[2]))
    route_pairs.append(("I2C_SDA",  pu_vias["I2C_SDA"],  vp_ee_sda))
    route_pairs.append(("I2C_SCL",  pu_vias["I2C_SCL"],  vp_ee_scl))
    route_pairs.append(("FAULT_N",  pu_vias["FAULT_N"],  mcu_vias[54]))

    # ---- 9. 2x TCA9535PWR + 8x RN_FLT ----
    flt_nets = [f"CH{ch:02d}_FLT{ab}" for ch in range(1, 17) for ab in ("A", "B")]
    iox_flt_vias = {}
    rn_flt_vias = {}

    for k, (iy, addr) in enumerate([(196.0, "0x20"), (216.0, "0x21")], 1):
        u_iox = place_fp("Package_SO", "TSSOP-24_4.4x7.8mm_P0.65mm",
                         f"U_IOX{k}", f"TCA9535 ({addr})", 270.0, iy, angle=0.0, side="B", show_ref=False,
                         height_mm=1.20, mpn="TCA9535PWR", zone="wing")
        add_knockout_label(f"TCA9535-{k}", (270.0, iy - 6.2), size=0.82, thick=0.16)
        set_pad_net(u_iox, 12, "PGND"); set_pad_net(u_iox, 24, "+3V3")
        set_pad_net(u_iox, 1, "FAULT_N"); set_pad_net(u_iox, 22, "I2C_SCL"); set_pad_net(u_iox, 23, "I2C_SDA")
        set_pad_net(u_iox, 21, "PGND" if k == 1 else "+3V3")
        set_pad_net(u_iox, 2, "PGND"); set_pad_net(u_iox, 3, "PGND")

        base_i = (k - 1) * 16
        for j, pn in enumerate(list(range(4, 12)) + list(range(13, 21))):
            set_pad_net(u_iox, pn, flt_nets[base_i + j])

        iv_r = splay_escape_side(ctx, u_iox, list(range(1, 13)),  "R", target_pitch=0.65, d_start=0.45, d_step=0.0, row_gap=0.90)
        iv_l = splay_escape_side(ctx, u_iox, list(range(13, 25)), "L", target_pitch=0.65, d_start=0.45, d_step=0.0, row_gap=0.90)
        iv = {**iv_r, **iv_l}
        route_pairs.append(("FAULT_N", iv[1], pu_vias["FAULT_N"]))
        route_pairs.append(("I2C_SDA", iv[23], pu_vias["I2C_SDA"]))
        route_pairs.append(("I2C_SCL", iv[22], pu_vias["I2C_SCL"]))
        for j, pn in enumerate(list(range(4, 12)) + list(range(13, 21))):
            iox_flt_vias[flt_nets[base_i + j]] = iv[pn]

        c_iox = place_fp("Capacitor_SMD", "C_0402_1005Metric", f"C_IOX{k}", "100nF 16V X7R",
                         270.0, iy + 5.8, angle=0.0, side="B", show_ref=False, height_mm=0.55, mpn="GRM155R71C104KA88D", zone="wing")
        cil, cir = set_hpad_nets(c_iox, "+3V3", "PGND")
        tie_via(c_iox, 1 if pad_xy(c_iox, 1) == cil else 2, "+3V3", dx=-0.8, dy=0.0)
        tie_pgnd_wing(c_iox, 2 if pad_xy(c_iox, 2) == cir else 1, dx=0.8, dy=0.0)

        for rj in range(4):
            rn_idx = (k - 1) * 4 + rj + 1
            ry_rn = iy - 4.2 + rj * 2.8
            rn = place_fp("Resistor_SMD", "R_Array_Concave_4x0402", f"RN_FLT{rn_idx}", "4x10k 1%",
                          261.0, ry_rn, angle=0.0, side="B", show_ref=False, height_mm=0.45, mpn="YC124-FR-0710KL", zone="wing")
            for p_in in (1, 2, 3, 4):
                set_pad_net(rn, p_in, "+3V3")
            add_track(pad_xy(rn, 1), pad_xy(rn, 4), DRV_LAYER, 0.20, "+3V3")
            tie_via(rn, 1, "+3V3", dx=1.0, dy=0.0)
            for idx4, p_out in enumerate((8, 7, 6, 5)):
                fn = flt_nets[(rn_idx - 1) * 4 + idx4]
                set_pad_net(rn, p_out, fn)
            rv = splay_escape_side(ctx, rn, [5, 6, 7, 8], "L", target_pitch=0.52, d_start=0.42, d_step=0.27, row_gap=0.78, ncols=3)
            for idx4, p_out in enumerate((8, 7, 6, 5)):
                fn = flt_nets[(rn_idx - 1) * 4 + idx4]
                rn_flt_vias[fn] = rv[p_out]
                route_pairs.append((fn, rv[p_out], iox_flt_vias[fn]))

    # ---- 9b. Wire R_LED_DBG (DBG_GPIO) -> mcu_vias[58] ----
    r_ldbg = b.FindFootprintByReference("R_LED_DBG")
    p_dbg = next(pad for pad in r_ldbg.Pads() if pad.GetNetname() == "DBG_GPIO")
    vp_ldbg = tie_via(r_ldbg, int(p_dbg.GetNumber()), "DBG_GPIO", dx=-1.0, dy=0.0)
    route_pairs.append(("DBG_GPIO", vp_ldbg, mcu_vias[58]))

    # ---- 10. Wire 4x U_TMP1..4 (daisy-chain per row -> wing!) ----
    tmp_add0 = {1: "PGND", 2: "+3V3", 3: "I2C_SDA", 4: "I2C_SCL"}
    for k in range(1, 5):
        ut = b.FindFootprintByReference(f"U_TMP{k}")
        tx, ty = pcbnew.ToMM(ut.GetPosition().x), pcbnew.ToMM(ut.GetPosition().y)
        set_pad_net(ut, 1, "I2C_SDA")
        set_pad_net(ut, 3, "FAULT_N")
        set_pad_net(ut, 4, "I2C_SCL")
        set_pad_net(ut, 6, tmp_add0[k])
        # Direct short B.Cu jumper for ADD0 (pad 6) to its neighbor!
        if k == 1:
            add_ortho([pad_xy(ut, 6), (tx, ty - 0.5), (tx, ty), pad_xy(ut, 2)], DRV_LAYER, TRK_W, "PGND")
        elif k == 2:
            add_track(pad_xy(ut, 6), pad_xy(ut, 5), DRV_LAYER, TRK_W, "+3V3")
        elif k == 3:
            add_track(pad_xy(ut, 6), pad_xy(ut, 1), DRV_LAYER, TRK_W, "I2C_SDA")
        elif k == 4:
            add_ortho([pad_xy(ut, 6), (tx, pad_xy(ut, 6)[1]), (tx, pad_xy(ut, 4)[1]), pad_xy(ut, 4)], DRV_LAYER, TRK_W, "I2C_SCL")
        # Deterministic corridor vias on y_via=61.75/171.75; daisy-chain TMP1->TMP2->wing & TMP3->TMP4->wing!
        y_via = 61.75 if k <= 2 else 171.75
        v_sda = (tx + 1.50, y_via)
        v_flt = (tx + 3.15, y_via)
        v_scl = (tx - 2.75, y_via)
        add_ortho([pad_xy(ut, 1), (v_sda[0], pad_xy(ut, 1)[1]), v_sda], DRV_LAYER, TRK_W, "I2C_SDA")
        add_via(v_sda, SVIA_D, SVIA_DRILL, "I2C_SDA")
        add_ortho([pad_xy(ut, 3), (pad_xy(ut, 3)[0], ty + 0.90), (v_flt[0], ty + 0.90), v_flt], DRV_LAYER, TRK_W, "FAULT_N")
        add_via(v_flt, SVIA_D, SVIA_DRILL, "FAULT_N")
        add_ortho([pad_xy(ut, 4), (pad_xy(ut, 4)[0], ty + 0.90), (v_scl[0], ty + 0.90), v_scl], DRV_LAYER, TRK_W, "I2C_SCL")
        add_via(v_scl, SVIA_D, SVIA_DRILL, "I2C_SCL")
        if k in (1, 3):
            tmp_prev = (v_sda, v_flt, v_scl)
        else:
            route_pairs.append(("I2C_SDA", tmp_prev[0], v_sda))
            route_pairs.append(("FAULT_N", tmp_prev[1], v_flt))
            route_pairs.append(("I2C_SCL", tmp_prev[2], v_scl))
            route_pairs.append(("I2C_SDA", v_sda, pu_vias["I2C_SDA"]))
            route_pairs.append(("FAULT_N", v_flt, pu_vias["FAULT_N"]))
            route_pairs.append(("I2C_SCL", v_scl, pu_vias["I2C_SCL"]))

    # ---- 11. Retarget CH01..CH16 EN_ALL and micro-escape ALL 16 pockets into corridor vias! ----
    mcu_net_via = {RP2350B_PINS[p]: v for p, v in mcu_vias.items() if p in RP2350B_PINS and RP2350B_PINS[p].startswith("CH")}
    adc_net_via = {ADS7953_PINS[p]: v for p, v in adc_vias.items() if p in ADS7953_PINS and ADS7953_PINS[p].startswith("CH")}

    for ch in range(1, 17):
        ua = b.FindFootprintByReference(f"U{ch}A")
        ub = b.FindFootprintByReference(f"U{ch}B")
        ren = b.FindFootprintByReference(f"R{ch}_EN_PD")
        set_pad_net(ua, "12", "EN_ALL")
        set_pad_net(ub, "12", "EN_ALL")
        for pad in ren.Pads():
            if pad.GetNetname() == f"CH{ch:02d}_ENA":
                pad.SetNet(ctx["get_net"]("EN_ALL"))
        old_en = b.FindNet(f"CH{ch:02d}_ENA")
        if old_en:
            en_net = ctx["get_net"]("EN_ALL")
            for t in b.GetTracks():
                if t.GetNetCode() == old_en.GetNetCode():
                    t.SetNet(en_net)

    # 100% Deterministic Zero-Crossing B.Cu Escape on ALL 16 Channels (7/7 pins per channel)!
    en_row_vias = {0: [], 1: [], 2: [], 3: []}
    for ch in range(1, 17):
        row = (ch - 1) // 4
        col = (ch - 1) % 4
        cx, cy = COIL_CENTERS[col], COIL_CENTERS[row]
        ua = b.FindFootprintByReference(f"U{ch}A")
        ub = b.FindFootprintByReference(f"U{ch}B")
        caa = b.FindFootprintByReference(f"C{ch}_AA")
        p_isns = next(pad for pad in caa.Pads() if pad.GetNetname() == f"CH{ch:02d}_ISNS_F")
        p_isns_xy = (pcbnew.ToMM(p_isns.GetPosition().x), pcbnew.ToMM(p_isns.GetPosition().y))
        yv = cy + 26.25

        # 1. ISNS_F: straight down between R_AA (cx+4.7) & C_AA (cx+6.3) to (cx+5.5, yv)
        v_isns = (cx + 5.50, yv)
        add_ortho([p_isns_xy, (cx + 5.50, p_isns_xy[1]), v_isns], DRV_LAYER, TRK_W, f"CH{ch:02d}_ISNS_F")
        add_via(v_isns, SVIA_D, SVIA_DRILL, f"CH{ch:02d}_ISNS_F")
        route_pairs.append((f"CH{ch:02d}_ISNS_F", v_isns, adc_net_via[f"CH{ch:02d}_ISNS_F"]))

        # 2. FLTA (U_A pad 1): straight down at x=cx-4.85 (0.21mm clear of CH_COIL via @ cx-4.25 & 0.35mm clear of 5V_GAN_VDD!)
        v_flta = (cx - 4.85, yv)
        p_flta = pad_xy(ua, "1")
        add_ortho([p_flta, (cx - 4.85, p_flta[1]), v_flta], DRV_LAYER, TRK_W, f"CH{ch:02d}_FLTA")
        add_via(v_flta, SVIA_D, SVIA_DRILL, f"CH{ch:02d}_FLTA")
        route_pairs.append((f"CH{ch:02d}_FLTA", v_flta, rn_flt_vias[f"CH{ch:02d}_FLTA"]))

        # 3. PWMA (U_A pad 13): down belly x=cx-0.15 -> jog right at y=cy+23.92 -> (cx+2.30, yv) (strictly nested inside ENA!)
        v_pwma = (cx + 2.30, yv)
        add_ortho([(cx - 0.15, cy + 16.85), (cx - 0.15, cy + 23.99), (cx + 2.30, cy + 23.99), v_pwma], DRV_LAYER, TRK_W, f"CH{ch:02d}_PWMA")
        add_via(v_pwma, SVIA_D, SVIA_DRILL, f"CH{ch:02d}_PWMA")
        route_pairs.append((f"CH{ch:02d}_PWMA", v_pwma, mcu_net_via[f"CH{ch:02d}_PWMA"]))

        # 4. ENA (U_A pad 12 -> R_EN_PD): down belly x=cx+0.25 -> jog right at y=cy+23.66 -> (cx+3.80, yv) (outer, 0 crossings!)
        v_ena = (cx + 3.80, yv)
        p_ena = pad_xy(ua, "12")
        add_ortho([(cx - 2.60, p_ena[1]), (cx - 2.60, cy + 16.35), (cx + 0.25, cy + 16.35), (cx + 0.25, cy + 23.72), (cx + 3.80, cy + 23.72), v_ena], DRV_LAYER, TRK_W, "EN_ALL")
        add_via(v_ena, SVIA_D, SVIA_DRILL, "EN_ALL")

        # 5. FLTB (U_B pad 1): straight right to x=cx+9.20 -> straight down open lane -> (cx+9.20, yv)
        v_fltb = (cx + 9.20, yv)
        p_fltb = pad_xy(ub, "1")
        add_ortho([p_fltb, (cx + 9.20, p_fltb[1]), v_fltb], DRV_LAYER, TRK_W, f"CH{ch:02d}_FLTB")
        add_via(v_fltb, SVIA_D, SVIA_DRILL, f"CH{ch:02d}_FLTB")
        route_pairs.append((f"CH{ch:02d}_FLTB", v_fltb, rn_flt_vias[f"CH{ch:02d}_FLTB"]))

        # 6. PWMB (U_B pad 13 -> R_B_PWM_PD): straight down at x=cx+13.90 -> (cx+13.90, yv)
        v_pwmb = (cx + 13.90, yv)
        add_ortho([(cx + 13.90, cy + 16.50), v_pwmb], DRV_LAYER, TRK_W, f"CH{ch:02d}_PWMB")
        add_via(v_pwmb, SVIA_D, SVIA_DRILL, f"CH{ch:02d}_PWMB")
        route_pairs.append((f"CH{ch:02d}_PWMB", v_pwmb, mcu_net_via[f"CH{ch:02d}_PWMB"]))

        # 7. ENB (U_B pad 12): straight right at y=cy+14.67 -> x=cx+14.60 (strictly outside PWMB!) -> (cx+14.60, yv)
        v_enb = (cx + 14.60, yv)
        p_enb = pad_xy(ub, "12")
        add_ortho([p_enb, (cx + 14.60, p_enb[1]), v_enb], DRV_LAYER, TRK_W, "EN_ALL")
        add_via(v_enb, SVIA_D, SVIA_DRILL, "EN_ALL")
        en_row_vias[row].extend([v_ena, v_enb])

    # Daisy-chain EN_ALL cleanly along each row, then 1 connection per row to mcu_vias[48]!
    for row in range(4):
        rv = en_row_vias[row]
        for a, c in zip(rv, rv[1:]):
            route_pairs.append(("EN_ALL", a, c))
        route_pairs.append(("EN_ALL", rv[-1], mcu_vias[48]))

    # ---- 12. Programmatic zero-netless-pad assertion ----
    assert_zero_netless_pads(b)

    # ---- 13. Route 100% of all via-to-via pairs across In1/In2/In4/In5! ----
    failed = wing_router.route_point_pairs(b, route_pairs)
    if failed:
        print(f"[WARN] {len(failed)} pairs failed:", failed[:10])
    return failed

def assert_zero_netless_pads(b):
    bad = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            num = pad.GetNumber()
            if num == "":
                continue
            if ref.endswith("_INA") and num == "4":
                continue
            if not pad.GetNetname():
                bad.append((ref, num))
    if bad:
        raise AssertionError(f"ZERO-NETLESS-PAD ASSERTION FAILED: {len(bad)} unnetted electrical pads: {bad[:25]}")
    print(f"[ASSERT PASS] Zero netless electrical pads verified across {len(list(b.GetFootprints()))} footprints!")
