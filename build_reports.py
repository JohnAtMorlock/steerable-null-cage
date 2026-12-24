#!/usr/bin/env python3
"""Generate professional PDF Design Report and DfM Report for the Consolidated 8L 2 oz Wall+GaN PCB (Rev 2.1)."""
import json, os, subprocess

BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
REP  = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)
specs = json.load(open(os.path.join(BASE, "design_specs.json")))
meta  = json.load(open(os.path.join(BASE, "pcb_build_meta.json")))
drc   = json.load(open(os.path.join(BASE, "kicad/drc.json")))
erc   = json.load(open(os.path.join(BASE, "kicad/erc.json")))
drc_err = [v for v in drc.get("violations", []) if v.get("severity") == "error"]
drc_warn = [v for v in drc.get("violations", []) if v.get("severity") == "warning"]
drc_unc = drc.get("unconnected_items", [])
erc_err = [v for s in erc.get("sheets", []) for v in s.get("violations", []) if v.get("severity") == "error"]
from collections import Counter
warn_types = Counter(v["type"] for v in drc_warn)

CSS = """
@page { size: letter; margin: 10mm 11mm 11mm 11mm;
  @top-left { content: "STEERABLE-NULL 8L 2oz CONSOLIDATED PCB (REV 2.1)"; font-size: 7.5pt; color: #556; font-family: sans-serif; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font-size: 7.5pt; color: #556; font-family: sans-serif; }
}
body { font-family: "Liberation Sans", "DejaVu Sans", Arial, sans-serif; font-size: 7.9pt; line-height: 1.28; color: #1b222c; }
h1 { font-size: 13.5pt; color: #0f2537; border-bottom: 2.5px solid #0f2537; padding-bottom: 4px; margin: 0 0 8px 0; }
h2 { font-size: 11.2pt; color: #0f2537; border-bottom: 1px solid #cbd5e1; padding-bottom: 2px; margin: 8px 0 3px 0; page-break-after: avoid; }
h3 { font-size: 9pt; color: #0f2537; margin: 6px 0 2px 0; page-break-after: avoid; }
p { margin: 4px 0 6px 0; }
ul, ol { margin: 3px 0 6px 16px; padding: 0; }
li { margin-bottom: 2.5px; }
.meta-box { background: #f1f5f9; border-left: 4px solid #0f2537; padding: 7px 10px; margin-bottom: 9px; font-size: 8.2pt; }
.warn-box { background: #fff7ed; border-left: 4px solid #c2410c; padding: 6px 10px; margin: 7px 0; font-size: 8.0pt; }
.pass-box { background: #ecfdf5; border-left: 4px solid #047857; padding: 6px 10px; margin: 7px 0; font-size: 8.0pt; }
table { width: 100%; border-collapse: collapse; margin: 5px 0 8px 0; font-size: 7.1pt; page-break-inside: avoid; }
th { background: #0f2537; color: #fff; text-align: left; padding: 3px 4px; font-weight: 600; }
td { border-bottom: 1px solid #dce3ec; padding: 2.4px 4px; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
.pass { color: #047857; font-weight: 700; }
.fail { color: #b91c1c; font-weight: 700; }
.fig-grid { display: flex; gap: 10px; justify-content: space-between; margin: 7px 0; page-break-inside: avoid; }
.fig-card { flex: 1; border: 1px solid #cbd5e1; padding: 5px; background: #fff; text-align: center; }
.fig-card img { max-width: 100%; max-height: 230px; }
.fig-wide { border: 1px solid #cbd5e1; padding: 5px; background: #fff; text-align: center; margin: 6px 0; page-break-inside: avoid; }
.fig-wide img { max-width: 100%; max-height: 420px; }
.fig-cap { font-size: 7.5pt; color: #475569; margin-top: 4px; text-align: left; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 7.4pt; background: #eef2f7; padding: 0.5px 3px; border-radius: 2px; }
"""

th_rows = []
for r in specs["thermal_matrix"]:
    if r["f_sw_kHz"] == 500:
        ok = r["T_J_FET_C"] <= 100.0
        st = "<span class='pass'>PASS</span>" if ok else "<span class='fail'>FAIL</span>"
        th_rows.append(f"<tr><td>{r['label']}</td><td>{r['cooling']}</td><td>{r['P_coils_wall_W']} W</td><td>{r['P_driver_wall_W']} W</td><td>{r['P_wall_total_W']} W</td><td>{r['T_sink_C']} &deg;C</td><td><b>{r['T_J_FET_C']} &deg;C</b></td><td>{r['T_coil_C']} &deg;C</td><td>{st}</td></tr>")
th_html = "\n".join(th_rows)

top_png = os.path.join(BASE, "renders/fig00_top_bore.png")
bot_png = os.path.join(BASE, "renders/fig01_bottom_gan_heatsink_side.png")
c = specs["coil"]

design_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<h1>Design Report &mdash; Consolidated 8-Layer 2 oz Steerable-Null Wall &amp; 16-Ch LMG2104R044 GaN Driver PCB</h1>
<div class="meta-box">
<b>Project:</b> 64-Coil Steerable-Null Magnetic Cage (4 identical modular wall boards) &nbsp;|&nbsp; <b>Revision:</b> Rev 2.1 (Single-Board Consolidated) &nbsp;|&nbsp; <b>Date:</b> 2026-12-24<br>
<b>Board:</b> 280.0 &times; 238.0 &times; 2.0 mm, 8 copper layers, 2 oz (70 &mu;m) on all layers, High-Tg FR-4 (Tg &ge; 170 &deg;C), ENIG, matte black soldermask + white blackout silkscreen<br>
<b>Operating Envelope:</b> 48.0 V nominal bus (54 V max), 250&ndash;500 kHz PWM, &plusmn;3.0 A per coil ceiling (1.50 A RMS 2&times; derated point, 2.11 A RMS nominal FFP), 25 &deg;C ambient, hard &le; 100 &deg;C limit on FETs and ICs.
</div>
<div class="fig-grid">
<div class="fig-card"><img src="file://{top_png}"><div class="fig-cap"><b>Fig. 1 &mdash; Bore Face (L1 F.Cu):</b> 4&times;4 array of validated 6-layer 2 oz, 60-turn planar spiral coils on the 220&times;220 mm active bore. No components on the bore face; only the through-hole pads of the wing connectors and the coil via arrays are visible.</div></div>
<div class="fig-card"><img src="file://{bot_png}"><div class="fig-cap"><b>Fig. 2 &mdash; Heatsink Face (L8 B.Cu):</b> 16 FET pockets, each holding 2&times; LMG2104R044 plus an in-pocket INA241A2, 20 m&Omega; shunt and 10 kHz RC filter; 4&times; TMP1075 in the inter-row corridors; right wing with 10&times; 80SXV100M polymer cans, 4&times; SMDJ58A, ADS7953, 2&times; TCA9535, RP2040 and rail LEDs.</div></div>
</div>

<h2>1. Overview &amp; Rev 2.1 Changes</h2>
<p>Rev 2.1 keeps the Rev 2.0 single-board consolidation (wall coils plus the 16-channel GaN driver on one 8-layer 2 oz board, 4 boards per 64-coil cage) and re-architects the power stage, current sensing, fault reporting and bus energy storage:</p>
<table>
<tr><th>Item</th><th>Rev 2.0</th><th>Rev 2.1</th></tr>
<tr><td>GaN half-bridge</td><td>32&times; LMG2100R044 + 4&times; SN74LVC08 interlock + external RC dead time + LM393 OCP latch</td><td>32&times; <b>LMG2104R044</b> in single-PWM mode, resistor-programmed dead time (R_DT = 20 k&Omega; &rarr; ~20 ns), internal interlock, die-level V_DS short-circuit protection and OTP; external interlock, dead-time RC and comparator latch removed</td></tr>
<tr><td>MCU PWM lines</td><td>64 (HI/LI per half-bridge)</td><td><b>32</b> (one PWM per half-bridge, 16 complementary H-bridges)</td></tr>
<tr><td>Coils</td><td>16&times; 66-turn 6-layer coils</td><td>16&times; <b>validated optimum 60-turn</b> 6-layer coils (10 T &times; 6 L)</td></tr>
<tr><td>Current sense</td><td>Wing-mounted shunts, long sense runs under coils</td><td><b>In-pocket</b> 20 m&Omega; 1206 Kelvin shunt + INA241A2 (20 V/V) + 10 kHz RC, Kelvin traces &le; 2.78 mm; filtered DC to 1&times; ADS7953</td></tr>
<tr><td>Fault readback</td><td>External latch only</td><td>32&times; open-drain FLT: wire-OR to RP2040 nFAULT interrupt <b>and</b> individual readback through 2&times; TCA9535</td></tr>
<tr><td>Rail / UVLO sensing</td><td>Hardware window comparator</td><td>0.1% dividers for 48 V, 5 V, 3.3 V into RP2040 ADC0&ndash;ADC2; <b>firmware UVLO/OVLO</b> gates global EN_ALL</td></tr>
<tr><td>Temperature</td><td>NTC + ADC</td><td>4&times; TMP1075 I2C sensors (0x48&ndash;0x4B) across the four board quadrants</td></tr>
<tr><td>Bulk capacitance</td><td>10&times; THT electrolytics</td><td>10&times; Panasonic <b>80SXV100M</b> SMD polymer (100 &mu;F, 80 V, 1000 &mu;F total) + 4&times; SMDJ58A</td></tr>
<tr><td>L7 PGND</td><td>Broad pour</td><td>Trimmed to FET pockets + inter-row spine + right wing; no copper under active coil bores</td></tr>
</table>

<h2>2. Theory of Operation</h2>
<h3>2.1 Planar Coils (L1&ndash;L6)</h3>
<p>Each of the 16 channels drives one validated 6-layer 2 oz square spiral imported from <code>magnetics_tool/coil_6l_2oz_opt.kicad_mod</code>: {c['turns_per_layer']} turns per layer &times; 6 layers = <b>{c['total_turns']} turns</b>, trace width {c['trace_w_mm']:.2f} mm, gap {c['trace_gap_mm']:.2f} mm, inner opening {c['d_in_mm']} mm, outer dimension {c['od_mm']} mm. Extracted parameters: <b>L = {c['L_uH']} &mu;H</b>, <b>R_dc = {c['R_dc_25C_ohm']} &Omega; @ 25 &deg;C</b> / {c['R_dc_85C_ohm']} &Omega; @ 85 &deg;C / <b>{c['R_dc_100C_ohm']} &Omega; @ 100 &deg;C</b>, C_par = {c['C_par_pF']} pF, SRF = {c['SRF_MHz']} MHz, copper mass {c['mass_cu_per_coil_g']} g per coil. All 16 coils sit on 50&times;32 mm raised heatsink islands whose B.Cu side is kept completely free of components so the coil copper couples thermally straight into the cold plate.</p>
<p>Coil current slew is set by the applied voltage: dI/dt = (V_bus &minus; I&middot;R) / L &asymp; 48 V / 120.41 &mu;H = <b>399 A/ms</b> at low current. Steady coil dissipation is I&sup2;R: 3.0 A DC gives 9 &times; 1.235 = 11.1 W per coil at 25 &deg;C and 14.3 W at 100 &deg;C.</p>

<h3>2.2 LMG2104R044 GaN Power Stage</h3>
<p>Each coil is driven by a full H-bridge built from two TI <code>LMG2104R044</code> integrated GaN half-bridges (100 V, 4.4 m&Omega; typical, 5.5 &times; 4.5 &times; 0.85 mm 17-pin RAR top-side-cooled VQFN, R&theta;JC(top) = 0.7 &deg;C/W). Rev 2.1 configures every device in <b>single-PWM (internal complementary) mode</b>: the MCU supplies one PWM per half-bridge and the device generates the complementary low-side drive internally, inserting a dead time programmed by the resistor on <code>R_DT</code> (20 k&Omega; gives about 20 ns). The internal shoot-through interlock guarantees that the high-side and low-side GaN FETs of one half-bridge can never conduct together, even if the MCU hangs or a PWM line is corrupted, so the external 74LVC interlock gates and RC dead-time networks of Rev 2.0 are deleted and the MCU PWM pin count halves from 64 to 32.</p>
<p>Fast fault protection is die-level: each LMG2104R044 monitors V_DS of its GaN FETs and turns off cycle-by-cycle on short-circuit / over-current, and has over-temperature protection. Both conditions, plus UVLO, are reported on the open-drain <code>FLT</code> pin. Because this protection acts inside the package, it also covers a short fed from the local 0603/0805 decoupling capacitors, which a board-level latch could not reach in time. Each half-bridge has a 100 V X7R input bypass, a bootstrap capacitor, a 10 &Omega; bootstrap resistor and a 4.7 &Omega; + 330 pF C0G switch-node snubber. The half-bridge output reaches its coil through an 8.55 mm straight path referenced to the L7 PGND plane (~1.71 nH).</p>
<div class="warn-box"><b>Pre-release pinout check:</b> LMG2104R044 is listed by TI as Active Preproduction (<code>XLMG2104R044RARR</code>) and the footprint <code>TI_LMG2104R044_RAR17</code> was drawn from the Rev A short-form datasheet <code>SLVSM49A</code> (Dec 9, 2026). Before fabrication release, re-verify every pin number (EN/FLT, R_DT, PWM input, bootstrap, VDD, PGND and switch node) and the R_DT-to-dead-time table against the full released datasheet <code>SLVSM49</code>, and confirm production (non-<code>X</code>) ordering availability.</div>

<h3>2.3 In-Pocket Per-Coil Current Sensing</h3>
<p>With short-circuit and shoot-through handled inside the LMG2104R044, current sensing only needs slow, accurate DC measurement for null balance. Each channel therefore places a <b>20 m&Omega; 1206 Kelvin shunt</b> (<code>WSLP1206R0200FEA</code>, 1%, 1 W), a TI <code>INA241A2IDGKR</code> (VSSOP-8, 1.1 mm tall, <b>20 V/V</b>, enhanced PWM rejection) and a <b>10 kHz anti-alias RC filter</b> (1.6 k&Omega; + 10 nF C0G, f_c = 1/(2&pi;&middot;1.6 k&Omega;&middot;10 nF) = 9.95 kHz) <b>inside its own 24&times;18 mm FET pocket</b>. Kelvin traces from shunt to amplifier are 2.77&ndash;2.78 mm, and no phase-node trace runs under a coil.</p>
<p>The amplifier is bidirectional around the 2.500 V <code>REF3025</code> reference: V_out = 2.500 V + I_coil &times; 20 m&Omega; &times; 20 V/V = 2.500 V + 0.400 V/A, giving 1.30 V at &minus;3 A and 3.70 V at +3 A. The filtered DC outputs (1.30&ndash;3.70 V over &plusmn;3 A) of all 16 channels route to the right wing (x &ge; 232 mm) into <b>one <code>ADS7953SDBT</code></b> (16-channel, 12-bit, 1 MSPS SPI ADC) referenced to the same 2.500 V. With the &plusmn;3 A span mapped over 2.4 V, one 12-bit LSB is about 1.2 mV, i.e. ~3 mA.</p>

<h3>2.4 Rail Voltage Sensing and MCU UVLO/OVLO</h3>
<p>Three precision dividers feed the RP2040's own 12-bit ADC: the 48 V bus uses <b>100 k&Omega; / 4.99 k&Omega; 0.1%</b> (ratio 0.0475, 2.28 V at 48 V, 2.57 V at 54 V), and the 5 V and 3.3 V rails each use <b>10 k&Omega; / 10 k&Omega; 0.1%</b>, each with a 100 nF filter capacitor, into ADC0&ndash;ADC2. Firmware compares the bus reading against UVLO (&lt; 38 V) and OVLO (&gt; 56 V) thresholds with hysteresis and gates the global <code>EN_ALL</code> line that enables all 32 LMG2104R044 devices. 0.1% resistors keep the divider ratio error well below one ADC LSB so the thresholds are set by firmware, not by resistor tolerance.</p>

<h3>2.5 Fault Readback</h3>
<p>All 32 open-drain <code>FLT</code> pins are wire-ORed into one <code>nFAULT</code> interrupt line to the RP2040, so firmware reacts immediately to any fault. In parallel, every individual FLT line goes to one of <b>two <code>TCA9535PWR</code></b> 16-bit I2C GPIO expanders (0x20 and 0x21) on the right wing, so firmware can identify exactly which half-bridge tripped (short-circuit, OTP or UVLO) and which coil to disable or rebalance.</p>

<h3>2.6 Distributed Temperature Sensing</h3>
<p>Four <code>TMP1075NDRLR</code> I2C temperature sensors (SOT-563, 0.60 mm tall, addresses 0x48&ndash;0x4B) sit in the inter-row corridors, one per board quadrant, on the shared I2C bus with the TCA9535 expanders and EEPROM. Firmware uses them for copper-resistance thermal compensation (+0.39%/&deg;C) of the coil current loop and for thermal logging.</p>

<h3>2.7 Bus Energy Storage, Clamp and Auxiliary Supplies</h3>
<p>The 48 V input enters through a Phoenix MKDS terminal block on the right wing and is buffered by <b>10&times; Panasonic 80SXV100M</b> SMD aluminum-polymer capacitors (100 &mu;F, 80 V continuous / 92 V surge, &Oslash;10 &times; 12.6 mm, 1000 &mu;F total) with <b>4&times; SMDJ58A</b> TVS diodes (58 V standoff) across the bus. When a fault turns off the bridges, coil energy freewheels back into the bus; the bulk bank absorbs it and the TVS bank clamps the peak (Section 5). The 48 V bus feeds an <code>LM5164</code> buck (68 &mu;H SRN6045TA) to 5 V, a <code>TLV76733</code> LDO to 3.3 V, and the REF3025 2.500 V reference. Four silk-labeled 0603 LEDs indicate the <b>48V</b>, <b>5V</b>, <b>3V3</b> and <b>DBG</b> states. The RP2040 (QFN-56) with W25Q16JV flash, AT24C64D EEPROM, USB-C and a 2&times;5 SPI/SYNC header provides control, telemetry and board-to-board synchronization.</p>

<h2>3. Component Selection, Tolerance &amp; Derating Justification</h2>
<ul>
<li><b>0.1% rail divider resistors (<code>ERA-3A</code> thin film):</b> the 48 V UVLO/OVLO decision is made in firmware from the ADC reading. A 1% pair would add up to ~2% ratio error (~1 V at 48 V), comparable to the hysteresis band; 0.1% parts hold the ratio error under 0.2% (~0.1 V), and their low TCR keeps it stable over temperature.</li>
<li><b>1% 20 m&Omega; shunt:</b> sets the current-sense gain directly (0.400 V/A); 1% is the dominant static gain term and is removed by per-channel calibration at bring-up.</li>
<li><b>C0G/NP0 filter and snubber capacitors (10 nF, 330 pF):</b> C0G keeps the 10 kHz anti-alias corner and the snubber damping stable with DC bias and temperature, unlike X7R which can lose a large fraction of its capacitance near rated voltage.</li>
<li><b>100 V X7R / X7S bus bypass capacitors:</b> 100 V rating gives &ge; 1.85&times; margin over the 54 V maximum bus before DC-bias loss is considered.</li>
<li><b>80 V polymer bulk capacitors:</b> 80 V continuous rating gives 1.48&times; over the 54 V maximum bus; the 92 V surge rating covers the simulated fault clamp peaks (Section 5).</li>
<li><b>2&times; safety factor:</b> the 1 W shunt dissipates 0.180 W at 3 A (5.6&times;), satisfying the 2&times; rule.</li>
</ul>

<h2>4. V/I/P/T Component Derating Table</h2>
<table>
<tr><th>Component</th><th>Qty</th><th>Stress</th><th>Operating / Worst Case</th><th>Rated Limit</th><th>Margin</th><th>Status</th></tr>
<tr><td>LMG2104R044 GaN half-bridge</td><td>32</td><td>V_DS</td><td>48 V nom / 54 V max; fault clamp peak 82.7 V (54 V bus, max VBR)</td><td>100 V</td><td>1.21&times; at clamp peak</td><td class='pass'>PASS</td></tr>
<tr><td>LMG2104R044</td><td>32</td><td>I / P</td><td>3.0 A; conduction 3&sup2; &times; 4.4 m&Omega; &asymp; 0.04 W per FET plus switching loss</td><td>R_DS(on) 4.4 m&Omega;</td><td>&mdash;</td><td class='pass'>PASS</td></tr>
<tr><td>LMG2104R044</td><td>32</td><td>T_J</td><td>65.3 &deg;C forced air / 96.8 &deg;C moderate air / 38.8 &deg;C liquid at 3 A DC</td><td>100 &deg;C design limit (150 &deg;C device max)</td><td>3.2 &deg;C margin in worst cooling case</td><td class='pass'>PASS</td></tr>
<tr><td>80SXV100M polymer bulk</td><td>10</td><td>V</td><td>54 V max continuous; clamp peak 82.7 V at 54 V bus (86.2 V at 60 V bus)</td><td>80 V cont / 92 V surge</td><td>1.48&times; cont; 1.11&times; surge at clamp peak</td><td class='pass'>PASS</td></tr>
<tr><td>SMDJ58A TVS</td><td>4</td><td>V / I</td><td>54 V max bus (below standoff); peak bank current 65.7 A during 200 A / 150 &mu;s surge + dump</td><td>58 V V_RWM, V_C 93.6 V</td><td>Standoff above max bus</td><td class='pass'>PASS</td></tr>
<tr><td>WSLP1206 20 m&Omega; shunt</td><td>16</td><td>P</td><td>0.180 W at 3.0 A</td><td>1 W</td><td>5.6&times;</td><td class='pass'>PASS</td></tr>
<tr><td>INA241A2 current-sense amp</td><td>16</td><td>V / T</td><td>5 V supply; output 1.30&ndash;3.70 V at &plusmn;3 A; pocket temperature tracks FET pocket</td><td>per datasheet; 100 &deg;C design limit</td><td>&mdash;</td><td class='pass'>PASS</td></tr>
<tr><td>Planar coil (60 T, 6 L, 2 oz)</td><td>16</td><td>I / P / T</td><td>3.0 A DC; 11.1 W (25 &deg;C) / 14.3 W (100 &deg;C) per coil; 91.9 &deg;C forced air, 62.9 &deg;C liquid</td><td>Copper / laminate 130 &deg;C</td><td>&mdash;</td><td class='pass'>PASS</td></tr>
<tr><td>1 &mu;F 100 V X7S 0805 bus bypass</td><td>16</td><td>V</td><td>54 V max</td><td>100 V</td><td>1.85&times;</td><td class='pass'>PASS</td></tr>
<tr><td>100 nF 100 V X7R 0603 input bypass</td><td>32</td><td>V</td><td>54 V max</td><td>100 V</td><td>1.85&times;</td><td class='pass'>PASS</td></tr>
<tr><td>330 pF 100 V C0G snubber</td><td>32</td><td>V</td><td>Switch-node peak &le; clamp peak 82.7 V</td><td>100 V</td><td>1.21&times;</td><td class='pass'>PASS</td></tr>
<tr><td>SRN6045TA-680M buck inductor</td><td>1</td><td>I</td><td>Auxiliary 5 V rail load &lt; 0.5 A</td><td>1.5 A</td><td>&ge; 3&times;</td><td class='pass'>PASS</td></tr>
<tr><td>LM5164 buck / TLV76733 LDO / RP2040 / ADS7953 / TCA9535 / TMP1075</td><td>&mdash;</td><td>T</td><td>Low dissipation logic and auxiliary parts on the wing, outside the coil heat path</td><td>100 &deg;C design limit</td><td>&mdash;</td><td class='pass'>PASS</td></tr>
</table>

<h2>5. Simulation, Thermal &amp; Verification Summary</h2>
<h3>5.1 Fault Clamp &mdash; <code>sim/02_rev21_fault_clamp.cir</code></h3>
<p>Behavioral ngspice model of a shorted-coil trip plus simultaneous inductive dump from 15 coils, with a severe 200 A / 150 &mu;s external bus surge, reverse-blocking supply and 1000 &mu;F bulk. The netlist previously used <code>method=gear</code>, which aborted at t = 1.94 &mu;s (before the surge) and produced meaningless peaks near the bus voltage; it was switched to trapezoidal integration, matching the earlier converged Rev 2.1 case runs, and now runs to 180 &mu;s.</p>
<table>
<tr><th>Case</th><th>Bus</th><th>TVS Breakdown Used</th><th>Bulk</th><th>Bus Peak</th><th>vs 100 V GaN</th><th>vs 92 V Cap Surge</th></tr>
<tr><td>SMDJ58A, min VBR</td><td>48 V</td><td>64.4 V</td><td>1000 &mu;F</td><td>76.38 V</td><td class='pass'>PASS</td><td class='pass'>PASS</td></tr>
<tr><td>SMDJ58A, nominal VBR</td><td>48 V</td><td>67.8 V</td><td>1000 &mu;F</td><td>77.54 V</td><td class='pass'>PASS</td><td class='pass'>PASS</td></tr>
<tr><td>SMDJ58A, max VBR</td><td>54 V</td><td>71.2 V</td><td>1000 &mu;F</td><td><b>82.66 V</b></td><td class='pass'>PASS</td><td class='pass'>PASS</td></tr>
<tr><td>SMDJ58A, max VBR</td><td>60 V</td><td>71.2 V</td><td>1000 &mu;F</td><td>86.21 V</td><td class='pass'>PASS</td><td class='pass'>PASS</td></tr>
<tr><td>SMDJ60A, max VBR (alternate)</td><td>54 V</td><td>73.7 V</td><td>1000 &mu;F</td><td>83.62 V</td><td class='pass'>PASS</td><td class='pass'>PASS</td></tr>
<tr><td>SMDJ75A reference</td><td>75.6 V</td><td>83.3 V</td><td>2200 &mu;F</td><td>89.85 V</td><td class='pass'>PASS</td><td>&mdash;</td></tr>
</table>
<p>At the 54 V maximum bus the worst-case SMDJ58A clamp peak is 82.66 V, leaving 17.3 V to the 100 V GaN limit and 9.3 V to the 92 V polymer surge rating. The clamp peak exceeds the 80 V continuous capacitor rating only during the transient, which is covered by the surge rating.</p>

<h3>5.2 Worst-Case Corners &amp; 10 kHz Anti-Alias Filter &mdash; <code>sim/03_rev21_corners_and_filter.cir</code></h3>
<p>Single-channel model: PWM drive through two GaN R_DS(on), the coil L and R, the 20 m&Omega; shunt, an INA241A2 behavioral model (20 V/V, 2.5 V reference, 1.1 MHz bandwidth) and the 1.6 k&Omega; + 10 nF filter. The amplifier gain in this netlist was corrected from 50 V/V to the actual INA241A2 gain of 20 V/V before these results were taken.</p>
<table>
<tr><th>Corner</th><th>Conditions</th><th>Coil Ripple (p-p)</th><th>INA241A2 Output Ripple (p-p)</th><th>ADC Input Ripple (p-p)</th><th>ADC Input Avg</th></tr>
<tr><td>Nominal</td><td>48 V, L 120.41 &mu;H, R 1.235 &Omega;, 25 &deg;C, ~3.2 A</td><td>62.9 mA</td><td>13.39 mV</td><td><b>0.94 mV</b></td><td>3.788 V</td></tr>
<tr><td>Worst-case ripple</td><td>50.4 V (+5%), L &minus;10% = 108.37 &mu;H, D = 0.50</td><td>235.7 mA</td><td>52.17 mV</td><td><b>3.48 mV</b></td><td>&mdash;</td></tr>
<tr><td>Hot corner</td><td>45.6 V (&minus;5%), L +10% = 132.45 &mu;H, R 1.592 &Omega; (100 &deg;C), hot R_DS(on), ~3.1 A</td><td>68.6 mA</td><td>&mdash;</td><td>&mdash;</td><td>3.756 V</td></tr>
</table>
<p>The 10 kHz filter attenuates the 500 kHz switching ripple by about 14&times; (13.39 &rarr; 0.94 mV nominal; 52.17 &rarr; 3.48 mV worst case), leaving residual ripple at or below roughly 3 ADC LSBs in the worst ripple corner. The DC levels (3.79 V at 3.22 A) match 2.500 V + 0.400 V/A.</p>

<h3>5.3 Thermal Matrix (500 kHz, 48 V, 25 &deg;C Ambient)</h3>
<table>
<tr><th>Operating Point</th><th>Cooling</th><th>P Coils</th><th>P Driver</th><th>P Wall</th><th>T Sink</th><th>T_J FET</th><th>T Coil</th><th>FET &le; 100 &deg;C</th></tr>
{th_html}
</table>
<p>Every 500 kHz case keeps the GaN junction at or below 96.8 &deg;C. The tightest case is 3.0 A DC with moderate air (0.25 &deg;C/W), where the coil reaches 126.5 &deg;C; forced air or liquid cooling is the intended operating condition at full 3 A DC.</p>

<h3>5.4 Signal Integrity, Layout &amp; CAD Checks</h3>
<ul>
<li><b>Reference planes (Bogatin):</b> L7 (In6.Cu) carries PGND directly beneath the B.Cu driver and sense routing; the L7 pour is trimmed to the 16 FET pockets plus the inter-row spine and the right wing, with no copper under the active coil bores, and all zones are filled (0 unfilled).</li>
<li><b>Kelvin sensing:</b> shunt-to-amplifier Kelvin traces 2.77&ndash;2.78 mm (&lt; 3 mm); filtered DC leaves each pocket.</li>
<li><b>Routing:</b> orthogonal routing on a 1 mm placement grid; minimum signal trace 0.16 mm; 594 vias (0.60/0.30 mm and 0.65/0.30 mm signal/power vias, 3&times; 1.30/0.80 mm).</li>
<li><b>KiCad 10 ERC:</b> <b>{len(erc_err)} errors</b>. <b>KiCad 10 DRC:</b> <b>{len(drc_err)} errors</b>, <b>{len(drc_unc)} unconnected items</b>, {len(drc_warn)} warnings ({', '.join(f'{k} {v}' for k, v in sorted(warn_types.items()))}). The dangling-track/via warnings are rail distribution segments whose ends land on same-net copper pours or pads.</li>
<li><b>3D models:</b> every footprint with a model reference resolves to an existing .step file (0 missing), including the custom LMG2104R044 RAR-17 model.</li>
</ul>
<div class="pass-box"><b>Independent sanity audit (<code>SANITY_CHECK.md</code>):</b> 10/10 gates passed &mdash; DRC/ERC clean, zones filled, 16&times; 60-turn validated coils, Kelvin &lt; 3 mm, pocket height &le; 1.15 mm, zero parts on coil islands, FET-to-coil &lt; 2 nH, thermal &le; 100 &deg;C, shunt 5.6&times; derated.</div>
<div class="fig-grid">
<div class="fig-card"><img src="file://{top_png}" style="max-height:300px"><div class="fig-cap"><b>Fig. 3 &mdash; Bore face (top), Rev 2.1:</b> 16 validated 60-turn 6-layer 2 oz planar coils in a 4&times;4 grid; component-free bore surface, matte-black soldermask, white silkscreen.</div></div>
<div class="fig-card"><img src="file://{bot_png}" style="max-height:300px"><div class="fig-cap"><b>Fig. 4 &mdash; Heatsink face (bottom), Rev 2.1:</b> 16 repeating FET pockets with 2&times; LMG2104R044 and in-pocket sensing, TMP1075 sensors in the corridors, right wing with polymer bulk capacitors, TVS clamps, ADS7953, TCA9535, RP2040 and rail LEDs.</div></div>
</div>
</body></html>"""

dfm_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<h1>Design for Manufacturing Report &mdash; Consolidated 8-Layer 2 oz Steerable-Null PCB (Rev 2.1)</h1>
<div class="meta-box">
<b>Board:</b> 280.0 &times; 238.0 &times; 2.0 mm &nbsp;|&nbsp; <b>Revision:</b> Rev 2.1 &nbsp;|&nbsp; <b>Date:</b> 2026-12-24 &nbsp;|&nbsp; <b>Assembly:</b> double-sided SMT, all components on B.Cu (heatsink face) except coil copper; IPC-A-610 Class 2<br>
<b>Outputs:</b> <code>fab/steerable_null_consolidated_8l_gerbers.zip</code> (8 copper, 2 paste, 2 mask, 2 silk, outline, Excellon drill, drill map), <code>fab/bom.csv</code>, <code>fab/cpl.csv</code>, <code>fab/steerable_null_consolidated_8l_sch.pdf</code>.
</div>
<div class="fig-wide"><img src="file://{bot_png}"><div class="fig-cap"><b>Fig. 1 &mdash; Heatsink-face assembly (KiCad 3D, board stackup colors):</b> matte-black soldermask, 32&times; top-cooled LMG2104R044 with in-pocket INA241A2 / shunt / RC parts, 4&times; TMP1075, and the right wing with 10&times; SMD polymer cans, 4&times; SMDJ58A, buck, MCU, ADS7953, 2&times; TCA9535 and rail LEDs. Every placed part renders with its 3D model.</div></div>

<h2>1. Process &amp; Stackup Summary</h2>
<table>
<tr><th>Layer</th><th>Function</th><th>Copper</th><th>Dielectric Below</th></tr>
<tr><td>L1 F.Cu</td><td>Coil layer 1 (bore face)</td><td>2 oz (70 &mu;m)</td><td>Prepreg 0.18 mm</td></tr>
<tr><td>L2 In1.Cu</td><td>Coil layer 2</td><td>2 oz</td><td>Core 0.22 mm</td></tr>
<tr><td>L3 In2.Cu</td><td>Coil layer 3 + VREF_2V5 distribution</td><td>2 oz</td><td>Prepreg 0.20 mm</td></tr>
<tr><td>L4 In3.Cu</td><td>Coil layer 4 + 3V3 distribution</td><td>2 oz</td><td>Core 0.24 mm</td></tr>
<tr><td>L5 In4.Cu</td><td>Coil layer 5 + 5 V distribution</td><td>2 oz</td><td>Prepreg 0.20 mm</td></tr>
<tr><td>L6 In5.Cu</td><td>Coil layer 6 + 48 V distribution</td><td>2 oz</td><td>Core 0.22 mm</td></tr>
<tr><td>L7 In6.Cu</td><td>PGND reference plane, trimmed to FET pockets + inter-row spine + wing</td><td>2 oz</td><td>Prepreg 0.18 mm</td></tr>
<tr><td>L8 B.Cu</td><td>GaN drivers, sensing, wing power and logic</td><td>2 oz</td><td>&mdash;</td></tr>
</table>
<ul>
<li><b>Substrate:</b> High-Tg FR-4 (Tg &ge; 170 &deg;C, e.g. Shengyi S1000-2M / Isola 370HR), finished thickness 2.0 mm &plusmn; 10%.</li>
<li><b>Finish:</b> ENIG, for flat pads under the fine-pitch RAR-17 GaN VQFN and RP2040 QFN.</li>
<li><b>Soldermask / silkscreen:</b> matte black mask both sides, white silkscreen (blackout), designators shown only on ICs, connectors, bulk capacitors and sensors.</li>
<li><b>Features used:</b> minimum track 0.16 mm (coil and sense routing use 0.20&ndash;1.50 mm), minimum via 0.60 mm pad / 0.30 mm drill, through vias only.</li>
</ul>

<h2>2. Justification of Special PCB Processes</h2>
<table>
<tr><th>Process</th><th>Why It Is Required</th><th>What Fails With a Standard Process</th></tr>
<tr><td><b>2 oz copper on all 8 layers</b></td><td>The six coil layers carry up to 3 A DC continuously; 2 oz halves coil resistance versus 1 oz (R_dc 1.235 &Omega; at 25 &deg;C), cutting coil loss and temperature rise. Driver and PGND layers use the same weight for low-impedance current return.</td><td>1 oz copper roughly doubles coil resistance, doubling I&sup2;R loss per coil (~11 W &rarr; ~22 W at 3 A) and pushing coil temperature past the 130 &deg;C laminate limit under forced air.</td></tr>
<tr><td><b>High-Tg FR-4 (Tg &ge; 170 &deg;C)</b></td><td>Coils reach ~92 &deg;C at 3 A with forced air and higher in the moderate-air case; the board sees repeated thermal cycling.</td><td>Standard Tg ~130&ndash;140 &deg;C laminate approaches its glass transition at coil temperature, risking z-axis expansion, via barrel fatigue and delamination.</td></tr>
<tr><td><b>2.0 mm, 8-layer stackup</b></td><td>Six coil layers plus a dedicated PGND reference plane plus the component layer.</td><td>Fewer layers would drop coil turns or remove the continuous reference plane under the switching and sense routing.</td></tr>
<tr><td><b>Trimmed L7 PGND pour</b></td><td>Keeps a solid reference under the pockets and spine but removes copper under the active coil bores so the plane does not act as a shorted turn or eddy-current shield for the coils.</td><td>A full L7 pour under the coils would add eddy-current loss and distort the field.</td></tr>
<tr><td><b>ENIG finish</b></td><td>Planar pads for 0.5 mm-pitch VQFN/QFN and VSSOP parts.</td><td>HASL surface unevenness risks opens or bridges on fine-pitch bottom-terminated packages.</td></tr>
</table>
<p>No blind, buried, filled or back-drilled vias, no controlled impedance and no non-FR-4 substrate are required.</p>

<h2>3. Cold-Plate Mechanical Interface (1.30 mm Pocket)</h2>
<ul>
<li><b>16&times; raised coil islands, 50 &times; 32 mm:</b> flat, unobstructed B.Cu soldermask behind each coil; zero components placed on any island (verified).</li>
<li><b>16&times; FET relief pockets, 24 &times; 18 mm, 1.30 mm deep</b> (deepened from 0.85 mm in Rev 2.0 to clear the 1.10 mm INA241A2 VSSOP-8), with a <b>0.85 mm pad island</b> under each 0.85 mm top-cooled LMG2104R044 so the GaN top pad still contacts the thermal pad.</li>
<li><b>Pocket contents and heights:</b> LMG2104R044 0.85 mm, INA241A2 1.10 mm, WSLP1206 shunt 0.60 mm, 0603/0805 passives &le; 0.85 mm; maximum height in the coil/pocket zone 1.10 mm.</li>
<li><b>Inter-row corridors:</b> 4&times; TMP1075 at 0.60 mm (&le; 0.80 mm), flush under the cold plate.</li>
<li><b>Thermal pad:</b> 1.0 mm electrically insulating compliant gap pad, k = 5.0 W/m&middot;K, compressed ~15%. Modeled R_coil&rarr;sink 2.05 &deg;C/W, R_IC&rarr;sink 5.73 &deg;C/W.</li>
<li><b>Right wing (x = 232&ndash;280 mm):</b> outside the cold-plate footprint; carries the 12.6 mm polymer cans, terminal block and connectors.</li>
</ul>

<h2>4. Assembly, Inspection &amp; Bring-Up Notes</h2>
<ol>
<li><b>Pre-production part check:</b> confirm LMG2104R044 pinout and R_DT dead-time table against the released full datasheet <code>SLVSM49</code>; the part is currently preproduction (<code>XLMG2104R044RARR</code>).</li>
<li><b>Polarity / pin 1:</b> check pin 1 on all 32 LMG2104R044, 16 INA241A2, ADS7953, 2&times; TCA9535, RP2040, and polarity of the 10 polymer cans, 4 SMDJ58A TVS diodes and 4 LEDs.</li>
<li><b>Thermal pads:</b> stencil-window the exposed PGND pads of the LMG2104R044, LM5164 buck and RP2040; X-ray for &lt; 25% voiding.</li>
<li><b>Dead-time resistors:</b> confirm all 32 R_DT positions are 20 k&Omega;.</li>
<li><b>Bare-board / pre-heatsink checks:</b> 48 V to PGND &gt; 10 k&Omega;; each coil R_dc = 1.235 &Omega; &plusmn; 5%; no part taller than 1.10 mm inside the coil/pocket zone.</li>
<li><b>Low-voltage bring-up (no 48 V):</b> 5 V bench supply at 300 mA limit; confirm 3V3 LED, 3.30 V rail, VREF = 2.500 V, USB enumeration, I2C scan finds TCA9535 at 0x20/0x21 and TMP1075 at 0x48&ndash;0x4B reading ~25 &deg;C, and ADS7953 reads ~2.50 V on all 16 channels at zero current.</li>
<li><b>UVLO check:</b> sweep the bus input from 30 V to 54 V with a current-limited supply; confirm firmware holds EN_ALL low below 38 V and releases above it, and trips OVLO above 56 V.</li>
<li><b>Power bring-up:</b> step 12 V &rarr; 24 V &rarr; 48 V at 1 A limit with cooling running; enable CH01 first, check the switch node at 250&ndash;500 kHz, then calibrate each channel's current reading at &plusmn;1 A and enable all 16 channels.</li>
<li><b>Fault path check:</b> confirm a forced FLT on one half-bridge asserts nFAULT and is reported on the correct TCA9535 bit.</li>
</ol>
<h2>5. Fabrication Drawing Notes</h2>
<table>
<tr><th>#</th><th>Requirement</th><th>Specification</th></tr>
<tr><td>1</td><td>Layer count / copper</td><td>8 layers, 2 oz (70 &mu;m) finished copper on every layer</td></tr>
<tr><td>2</td><td>Material / thickness</td><td>High-Tg FR-4 (Tg &ge; 170 &deg;C), 2.0 mm &plusmn; 10%, stackup per Section 1</td></tr>
<tr><td>3</td><td>Surface finish</td><td>ENIG</td></tr>
<tr><td>4</td><td>Soldermask / silkscreen</td><td>Matte black both sides / white both sides</td></tr>
<tr><td>5</td><td>Minimum track / space</td><td>0.16 mm track; coil gap 0.25 mm</td></tr>
<tr><td>6</td><td>Vias</td><td>Through vias only: 0.60/0.30 mm and 0.65/0.30 mm, plus 3&times; 1.30/0.80 mm; tented or plugged under thermal pads as preferred by assembler</td></tr>
<tr><td>7</td><td>L7 PGND pour</td><td>Use supplied Gerber as-is; pour is intentionally trimmed away from coil bores, do not refill</td></tr>
<tr><td>8</td><td>Mounting holes</td><td>8&times; 3.2 mm NPTH for M3, symmetric on the board edges</td></tr>
<tr><td>9</td><td>Electrical test</td><td>100% netlist test against supplied IPC netlist / Gerbers</td></tr>
<tr><td>10</td><td>Inspection class</td><td>IPC-A-600 Class 2 bare board, IPC-A-610 Class 2 assembly</td></tr>
</table>
</body></html>"""

d_html = os.path.join(REP, "DESIGN_REPORT.html")
f_html = os.path.join(REP, "DFM_REPORT.html")
d_pdf  = os.path.join(REP, "DESIGN_REPORT.pdf")
f_pdf  = os.path.join(REP, "DFM_REPORT.pdf")
open(d_html, "w").write(design_html)
open(f_html, "w").write(dfm_html)
subprocess.check_call(["weasyprint", d_html, d_pdf])
subprocess.check_call(["weasyprint", f_html, f_pdf])
print("Generated:", d_pdf, f_pdf)
