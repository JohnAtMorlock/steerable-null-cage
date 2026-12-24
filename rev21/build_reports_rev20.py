#!/usr/bin/env python3
"""Generate professional PDF Design Report and DfM Report for the Consolidated 8L 2 oz Wall+GaN PCB (Rev 2.0)."""
import json, os, subprocess

BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
REP  = os.path.join(BASE, "reports")
os.makedirs(REP, exist_ok=True)
specs = json.load(open(os.path.join(BASE, "design_specs.json")))
meta  = json.load(open(os.path.join(BASE, "pcb_build_meta.json")))

CSS = """
@page { size: letter; margin: 10mm 11mm 11mm 11mm;
  @top-left { content: "STEERABLE-NULL 8L 2oz CONSOLIDATED PCB (REV 2.0)"; font-size: 7.5pt; color: #556; font-family: sans-serif; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font-size: 7.5pt; color: #556; font-family: sans-serif; }
}
body { font-family: "Liberation Sans", "DejaVu Sans", Arial, sans-serif; font-size: 7.9pt; line-height: 1.28; color: #1b222c; }
h1 { font-size: 13.5pt; color: #0f2537; border-bottom: 2.5px solid #0f2537; padding-bottom: 4px; margin: 0 0 8px 0; }
h2 { font-size: 11.2pt; color: #0f2537; border-bottom: 1px solid #cbd5e1; padding-bottom: 2px; margin: 7px 0 3px 0; page-break-after: avoid; }
p { margin: 4px 0 6px 0; }
ul, ol { margin: 3px 0 6px 16px; padding: 0; }
li { margin-bottom: 2.5px; }
.meta-box { background: #f1f5f9; border-left: 4px solid #0f2537; padding: 7px 10px; margin-bottom: 9px; font-size: 8.2pt; }
.warn-box { background: #fff7ed; border-left: 4px solid #c2410c; padding: 6px 10px; margin: 7px 0; font-size: 8.2pt; }
.pass-box { background: #ecfdf5; border-left: 4px solid #047857; padding: 6px 10px; margin: 7px 0; font-size: 8.2pt; }
table { width: 100%; border-collapse: collapse; margin: 5px 0 8px 0; font-size: 7.3pt; page-break-inside: avoid; }
th { background: #0f2537; color: #fff; text-align: left; padding: 4px 5px; font-weight: 600; }
td { border-bottom: 1px solid #dce3ec; padding: 2.4px 4px; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
.pass { color: #047857; font-weight: 700; }
.fail { color: #b91c1c; font-weight: 700; }
.fig-grid { display: flex; gap: 10px; justify-content: space-between; margin: 7px 0; page-break-inside: avoid; }
.fig-card { flex: 1; border: 1px solid #cbd5e1; padding: 5px; background: #fff; text-align: center; }
.fig-card img { max-width: 100%; max-height: 165px; background: #111; }
.fig-cap { font-size: 7.5pt; color: #475569; margin-top: 4px; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 7.6pt; background: #eef2f7; padding: 0.5px 3px; border-radius: 2px; }
"""

th_rows = []
for r in specs["thermal_matrix"]:
    if r["f_sw_kHz"] == 500:
        st = "<span class='pass'>PASS</span>" if r["FET_pass_100C"] else "<span class='fail'>FAIL</span>"
        th_rows.append(f"<tr><td>{r['label']}</td><td>{r['cooling']}</td><td>{r['P_coils_wall_W']} W</td><td>{r['P_driver_wall_W']} W</td><td>{r['P_wall_total_W']} W</td><td>{r['T_sink_C']} &deg;C</td><td><b>{r['T_J_FET_C']} &deg;C</b></td><td>{r['T_coil_C']} &deg;C</td><td>{st}</td></tr>")
th_html = "\n".join(th_rows)

top_png = os.path.join(BASE, "renders/fig00_top_bore.png")
bot_png = os.path.join(BASE, "renders/fig01_bottom_gan_heatsink_side.png")

design_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<h1>Design Report — Consolidated 8-Layer 2 oz Steerable-Null Wall &amp; 16-Ch GaN Driver PCB</h1>
<div class="meta-box">
<b>Project:</b> 64-Coil Steerable-Null Magnetic/Electric Cage (4 Identical Modular Walls) &nbsp;|&nbsp; <b>Revision:</b> Rev 2.0 (Single-Board Consolidated) &nbsp;|&nbsp; <b>Date:</b> 2026-12-24<br>
<b>Board:</b> 280.0 &times; 238.0 &times; 2.0 mm, 8-Layer 2 oz (70 &mu;m) All-Layers, High-Tg FR-4 (Tg &ge; 170 &deg;C), ENIG, Matte Black + White Blackout Silkscreen<br>
<b>Operating Envelope:</b> 48.0 V nominal bus (60 V max), 250&ndash;500 kHz 3-level PWM, &plusmn;3.0 A/ch ceiling (1.50 A RMS 2&times; derated / 2.11 A RMS sine), 25 &deg;C ambient, hard &le;100 &deg;C FET/IC limit.
</div>
<div class="fig-grid">
<div class="fig-card"><img src="file://{top_png}"><div class="fig-cap"><b>Fig. 1 — Bore Face (L1 F.Cu):</b> 4&times;4 orthogonal 66-turn planar coil array (220&times;220 mm active bore). Zero components on bore face.</div></div>
<div class="fig-card"><img src="file://{bot_png}"><div class="fig-cap"><b>Fig. 2 — Heatsink Face (L8 B.Cu):</b> 16&times; flat 50&times;32 mm raised coil islands, 16&times; 24&times;18 mm LMG2100R044 pockets (&le;0.89 mm), and 48 mm right wing.</div></div>
</div>
<h2>1. Overview &amp; Architectural Consolidation</h2>
<p>Rev 2.0 consolidates the Rev 1.2 6-layer Wall PCB and the Rev 1.1 16-channel Driver PCB into a <b>single 8-layer 2 oz board</b> (reducing cage PCB count from 8 to 4 and eliminating all 60 mm ribbon harnesses and 2.54 mm power headers). Each channel&apos;s dual-cooled TI <code>LMG2100R044</code> GaN H-bridge sits directly behind its own planar coil on <code>B.Cu (L8)</code>, reducing the FET-to-coil interconnect to a <b>7.15 mm straight vertical microstrip + 1&times;3 via array (~1.43 nH)</b>.</p>
<div class="warn-box"><b>Critical Bus Voltage Update (SPICE Overshoot Audit):</b> Behavioral SPICE verification of <code>LMG2100R044</code> (<code>90 V</code> cont / <code>100 V</code> pulsed abs max, <code>27 V/ns</code> slew) showed that a <code>72 V</code> bus peaks at <code>98.9 V</code> nominally and <code>117.8 V</code> at <code>+5% / 8 nH</code> worst-case. Rev 2.0 therefore targets a <b>48.0 V nominal bus (54&ndash;60 V max)</b>, keeping worst-case <code>V_SW,pk &lt; 85 V</code> while delivering <b>346 A/ms</b> coil slew (<code>8.7 &mu;s</code> for a <code>3 A</code> step) and cutting 500 kHz ripple to <b>0.173 A_pp</b>.</div>
<h2>2. Theory of Operation</h2>
<ul>
<li><b>6-Layer CW Additive Planar Coils (L1&ndash;L6):</b> 16 symmetric 48&times;48 mm square spirals on 55 mm pitch, 11 turns/layer &times; 6 layers = <b>66 turns</b>, 1.20 mm trace / 0.40 mm gap, 2 oz Cu (<code>L = 138.78 &mu;H</code>, <code>R_dc = 1.671 &Omega; @ 25 &deg;C</code>, <code>C_par = 40.7 pF</code>, <code>SRF = 2.12 MHz</code>). Five distinct non-overlapping 2&times;2 arrays of 0.80 mm vias (<code>T1&ndash;T5</code>) enforce additive CW winding with zero inter-layer bypass shorts.</li>
<li><b>Anti-Eddy Partitioned PGND Reference Plane (L7 In6.Cu):</b> Continuous <code>PGND</code> return strips sit <code>0.20 mm</code> directly beneath the <code>B.Cu</code> FET pockets (keeping GaN commutation loops <code>&lt; 1.5 nH</code>) while remaining strictly below each coil center so <code>L7</code> never forms a closed shorted turn around the 3 kHz magnetic flux.</li>
<li><b>GaN H-Bridge Power Stage (L8 B.Cu):</b> 32&times; <code>LMG2100R044</code> (<code>4.4 m&Omega;</code>, <code>R_thetaJC(top) = 0.7 &deg;C/W</code>, <code>0.89 mm</code> max height) with <code>0603</code> <code>100 nF 100 V X7R</code> decoupling directly across pins 6&ndash;7, <code>R_BST = 10 &Omega;</code> slew control, and <code>4.7 &Omega; / 330 pF 100 V C0G</code> RC snubbers on every switch node.</li>
<li><b>Bus Transient Clamp &amp; Bulk Energy Bank (Wing Top Bay):</b> <code>10&times; 220 &mu;F 100 V</code> radial electrolytics (<code>2200 &mu;F</code> total) + <code>4&times; SMDJ75A</code> TVS diodes clamp even a severe <code>200 A / 150 &mu;s</code> external bus fault strictly at <b>89.85 V (&lt; 90 V continuous)</b>.</li>
<li><b>Auxiliary Power (Wing Upper-Mid Bay):</b> Single <code>LM5164DDAR</code> 100 V 1 A sync buck (<code>48 V &rarr; 5.0 V</code>, <code>~250 mA</code> max @ 500 kHz; <code>LMG2100R044</code> needs only 5 V bias, eliminating the Rev 1.1 10 V rail), <code>TLV76733</code> <code>3.3 V</code> LDO, and <code>REF3025</code> <code>2.500 V</code> precision current-sense reference.</li>
<li><b>RP2040 Control, Hardware 20 ns Shoot-Through Interlock &amp; Telemetry (Wing Center/Lower Bay):</b> Per-wall <code>RP2040</code> + <code>W25Q16JV</code> + <code>USB-C</code> + <code>2&times;5 SPI/SYNC</code> header drives 16 channels via PIO. Because <code>LMG2100R044</code> has <b>no internal shoot-through interlock</b> (<code>135.2 A</code> bare overlap), <code>4&times; SN74LVC08ADR</code> hardware AND-gates + 20 ns RC dead-time + <code>LM393</code> <code>&plusmn;4.5 A</code> OC comparator (<code>0.68 &mu;s</code> trip) + <code>SN74LVC1G74</code> <code>EN_ALL</code> latch prevent cross-conduction in hardware. All <code>16&times; INA241A2ID</code> (<code>20 V/V</code>, <code>0.5 V/A</code> around <code>2.500 V</code>) + <code>2&times; MCP3208</code> 12-bit SPI ADCs sit on the wing, alongside <code>MCP3424</code> (4&times; <code>0603</code> NTCs) and <code>AT24C64D</code> EEPROM.</li>
</ul>
<h2>3. Component Selection, Tolerance &amp; Derating Justification</h2>
<ul>
<li><b>WSLP2512 25 m&Omega; 1% 3 W Shunts (vs. 1 W commodity):</b> At <code>3.0 A</code> ceiling, dissipation is <code>0.225 W</code> &rarr; <b>13.3&times; power safety factor</b> (far exceeding the 2&times; rule) and low <code>75 ppm/&deg;C</code> TCR keeps current-loop gain drift &lt;0.5% across temperature.</li>
<li><b>REF3025 2.500 V &plusmn;0.2% Reference (vs. resistive divider):</b> Bidirectional null steering requires sub-5 mA zero-current offset accuracy; a 1% divider from 5 V would introduce <code>&plusmn;100 mA</code> offset error, whereas <code>REF3025</code> holds offset within <code>&plusmn;10 mA</code>.</li>
<li><b>330 pF 100 V C0G/NP0 Snubber Caps (vs. X7R):</b> Under <code>48&ndash;60 V</code> / <code>500 kHz</code> hard-switched <code>27 V/ns</code> edges, X7R loses &gt;50% capacitance to DC bias and suffers high dielectric loss; C0G is lossless and voltage-invariant.</li>
<li><b>SMDJ75A + 2200 &mu;F (vs. Rev 1.1 SMDJ82A + 1320 &mu;F):</b> SPICE fault deck <code>02_hbridge_gan_fault_clamp.cir</code> proved <code>SMDJ82A + 1320 &mu;F</code> peaks at <code>98.9 V</code> (<code>121.1 V</code> degraded), risking GaN failure, while <code>4&times; SMDJ75A + 2200 &mu;F</code> clamps cleanly at <code>89.85 V</code>.</li>
</ul>
<h2>4. Full V / I / P / T Component Derating Table (25 &deg;C Ambient)</h2>
<table><thead><tr><th>Component (Qty)</th><th>Operating Stress</th><th>Worst-Case Stress</th><th>Rated Limit</th><th>Margin / Safety Factor</th><th>Status</th></tr></thead><tbody>
<tr><td><code>LMG2100R044</code> GaN Half-Bridge (32&times;)</td><td>48 V, 2.11 A RMS, 0.38 W, 52.3 &deg;C</td><td>60 V (85 V pk), 3.0 A DC, 0.42 W, 81.9 &deg;C</td><td>90 V cont / 100 V pk, 35 A, 125 &deg;C</td><td>1.5&times; V, 11.7&times; I, &Delta;T=18.1 &deg;C to 100 &deg;C</td><td class="pass">PASS</td></tr>
<tr><td><code>WSLP2512</code> 25 m&Omega; Shunt (16&times;)</td><td>2.11 A RMS, 0.111 W</td><td>3.0 A DC, 0.225 W (14.6 A / 0.7 &mu;s fault)</td><td>3.0 W cont, 170 &deg;C</td><td><b>13.3&times; power safety factor</b></td><td class="pass">PASS</td></tr>
<tr><td><code>C_BLK</code> 220 &mu;F 100 V Bulk (10&times;)</td><td>48 V DC, ~0.4 A_rms/cap</td><td>60 V DC (89.9 V transient)</td><td>100 V DC, 1.4 A_rms, 105 &deg;C</td><td>2.08&times; V nom, 3.5&times; ripple</td><td class="pass">PASS</td></tr>
<tr><td><code>C_IN</code> 100 nF 100 V 0603 X7R (32&times;)</td><td>48 V DC (~65 nF eff)</td><td>60 V DC (85 V pk)</td><td>100 V DC, 125 &deg;C</td><td>2.08&times; V nom (DC-bias checked)</td><td class="pass">PASS</td></tr>
<tr><td><code>R_SN</code> 4.7 &Omega; 0603 + <code>C_SN</code> 330 pF C0G (32&times;)</td><td>48 V, 250 kHz &rarr; 0.095 W/res</td><td>48 V, 500 kHz &rarr; 0.19 W/res (0.25 W 0603 pulse)</td><td>100 V C0G; 0.25 W pulse</td><td>2.6&times; @ 250 kHz; 1.3&times; @ 500 kHz</td><td class="pass">PASS</td></tr>
<tr><td><code>SMDJ75A</code> TVS Diode (4&times;)</td><td>48 V standoff (0 mA)</td><td>89.85 V @ 37.5 A / 150 &mu;s</td><td>75 V V_RWM, 3000 W (10/1000 &mu;s)</td><td>1.56&times; V_RWM, &lt;90 V clamp</td><td class="pass">PASS</td></tr>
<tr><td><code>LM5164DDAR</code> + <code>SRN6045-680M</code> (1&times;)</td><td>48 V &rarr; 5 V, 0.25 A, 0.2 W</td><td>60 V, 0.35 A, 0.3 W, ~42 &deg;C</td><td>100 V, 1.0 A, I_sat=1.5 A hot</td><td>2.1&times; V, 2.9&times; I, 4.3&times; I_sat</td><td class="pass">PASS</td></tr>
<tr><td>6-Layer 2 oz Planar Coils (16&times;)</td><td>2.11 A RMS, 8.7 W/coil, 68.0 &deg;C</td><td>3.0 A DC, 20.8 W/coil, 122.3 &deg;C</td><td>High-Tg FR-4 Tg &ge; 170 &deg;C</td><td>47.7 &deg;C below Tg @ 3 A DC</td><td class="pass">PASS</td></tr>
</tbody></table>
<h2>5. Coupled Thermal Analysis: How Coil &amp; FET Heat Exit the Single Board</h2>
<p>On a single consolidated board, <b>both</b> the <code>L1&ndash;L6</code> coil copper heat and the <code>L8</code> GaN FET heat conduct outward into one <b>stepped aluminum finned heatsink</b> through a uniform <b>1.0 mm electrically insulating compliant gap pad</b> (<code>5.0 W/m&middot;K</code>, compressed 15% to <code>0.85 mm</code>):</p>
<ul>
<li><b>Coil Heat Path:</b> Heat generated across <code>L1&ndash;L6</code> (thermal centroid at <code>L3.5</code>, <code>1.20 mm</code> from <code>B.Cu</code>) conducts straight through the High-Tg FR-4 (<code>k_eff = 0.385 W/m&middot;K</code> with copper spreading + 20&times; 0.8 mm transition vias) into the completely unobstructed <b>50 &times; 32 mm (1,600 mm&sup2;) flat B.Cu island</b> behind each coil, then across the <code>0.85 mm</code> gap pad into the raised aluminum heatsink island: <code>R_coil&rarr;sink = 1.95 (FR-4) + 0.106 (TIM) = <b>2.05 &deg;C/W per coil</b></code>.</li>
<li><b>GaN FET Heat Path:</b> Each <code>LMG2100R044</code> (<code>0.89 mm</code> tall) sits inside a <b>24 &times; 18 &times; 0.85 mm relief pocket</b> in the aluminum heatsink so its <code>0.7 &deg;C/W</code> exposed GaN top contacts the same <code>1.0 mm</code> insulating gap pad directly (parallel with bottom <code>PGND</code> path): <code>R_IC&rarr;sink = <b>5.73 &deg;C/W per IC</b></code>.</li>
</ul>
<table><thead><tr><th>Operating Point (48 V, 500 kHz)</th><th>Heatsink</th><th>Coils</th><th>Driver</th><th>Total Wall</th><th>T_sink</th><th>T_J (FET)</th><th>T_coil</th><th>&le;100 &deg;C FET</th></tr></thead><tbody>
{th_html}
</tbody></table>
<div class="pass-box"><b>Thermal &amp; Verification Verdict:</b> Water cooling is eliminated. A standard <b>0.15 &deg;C/W forced-air finned heatsink</b> keeps <code>LMG2100R044</code> at <b>52.3 &deg;C</b> (coils <b>68.0 &deg;C</b>) at <code>2.11 A RMS</code> and <b>81.9 &deg;C</b> even at full simultaneous <code>3.0 A DC</code> across all 16 coils. KiCad verification passed <b>8/8 engineering gates</b>: <b>0 DRC errors, 0 ERC errors, 0 courtyard overlaps, 0 unconnected nets</b>.</div>
</body></html>"""

dfm_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<h1>Design for Manufacturing (DfM) Report — Consolidated 8-Layer 2 oz Wall + GaN PCB</h1>
<div class="meta-box">
<b>Board:</b> <code>steerable_null_consolidated_8l.kicad_pcb</code> (Rev 2.0) &nbsp;|&nbsp; <b>Dimensions:</b> 280.0 &times; 238.0 &times; 2.00 mm (3.0 mm corner radius)<br>
<b>Fab Target:</b> JLCPCB Standard 8-Layer Heavy-Copper Service (zero blind/buried vias, 100% through-hole vias) &nbsp;|&nbsp; <b>Assembly:</b> Single-sided SMD/THT on <code>B.Cu (L8)</code> only!
</div>
<h2>1. 8-Layer 2 oz Stackup &amp; Process Summary</h2>
<table><thead><tr><th>Layer</th><th>Name</th><th>Copper Weight</th><th>Function</th></tr></thead><tbody>
<tr><td>L1</td><td><code>F.Cu</code></td><td>2 oz (70 &mu;m)</td><td>Bore-facing Coil Layer 1 (CW inward, 11 turns) &mdash; <b>ZERO components (100% flat)</b></td></tr>
<tr><td>L2&ndash;L5</td><td><code>In1.Cu&ndash;In4.Cu</code></td><td>2 oz (70 &mu;m)</td><td>Coil Layers 2&ndash;5 (CW alternating outward/inward, 11 turns each) + Wing power/signal routing</td></tr>
<tr><td>L6</td><td><code>In5.Cu</code></td><td>2 oz (70 &mu;m)</td><td>Coil Layer 6 (CW outward, 11 turns &rarr; 66 turns total) + Wing <code>+48V</code> distribution</td></tr>
<tr><td>L7</td><td><code>In6.Cu</code></td><td>2 oz (70 &mu;m)</td><td><b>Anti-Eddy Partitioned PGND Reference Plane</b> (0.20 mm below B.Cu for &lt;1.5 nH GaN return)</td></tr>
<tr><td>L8</td><td><code>B.Cu</code></td><td>2 oz (70 &mu;m)</td><td>Heatsink-facing GaN Power Stage (16&times; pockets &le;0.89 mm) + 48 mm Right Side Wing (all tall parts)</td></tr>
</tbody></table>
<p><b>Substrate:</b> High-Tg FR-4 (Tg &ge; 170 &deg;C, Shengyi S1000-2M or Isola 370HR) &nbsp;|&nbsp; <b>Finish:</b> ENIG (2 &mu;in Au / 120 &mu;in Ni) &nbsp;|&nbsp; <b>Soldermask:</b> Matte Black &nbsp;|&nbsp; <b>Silkscreen:</b> White (Blackout) &nbsp;|&nbsp; <b>Min Trace/Space:</b> 0.15 mm / 0.16 mm (coil traces 1.20 mm / 0.40 mm) &nbsp;|&nbsp; <b>Min Drill:</b> 0.30 mm.</p>
<h2>2. Engineering Justification of Special PCB Processes</h2>
<ul>
<li><b>2 oz (70 &mu;m) Copper on All 8 Layers (vs. standard 1 oz / 0.5 oz inner):</b> Standard 0.5 oz inner layers would quadruple coil resistance from <code>1.67 &Omega;</code> to <code>&gt;5.5 &Omega;</code>, pushing 2.11 A RMS wall dissipation above <code>450 W</code> and exceeding FR-4 thermal limits. Full 2 oz stays within JLCPCB&apos;s standard 8-layer capability (avoiding custom 3 oz quotes) while keeping 2.11 A RMS coil heat to <code>139 W/wall</code>.</li>
<li><b>High-Tg FR-4 (Tg &ge; 170 &deg;C vs. standard 130 &deg;C FR-4):</b> Under worst-case simultaneous <code>3.0 A DC</code> on all 16 coils, internal coil copper reaches <code>122.3 &deg;C</code> on forced air; standard 130 &deg;C FR-4 softens near Tg and risks Z-axis barrel cracking across 20&times; inter-layer coil vias per cell.</li>
<li><b>ENIG Surface Finish (vs. HASL):</b> Mandatory for coplanarity on the 32&times; <code>LMG2100R044</code> RAR-17 VQFN power pads and 0.40 mm pitch <code>RP2040</code> QFN-56, preventing tombstoning and ensuring uniform <code>0.89 mm</code> Z-height into the stepped heatsink pocket.</li>
<li><b>Single-Sided B.Cu Assembly &amp; 100% Through-Hole Vias:</b> Zero components on <code>F.Cu</code> eliminates a second reflow pass and keeps the bore face flush. Placing all <code>PGND</code> and <code>+5V</code> vias in the copper-free inter-coil corridors eliminates blind/buried vias completely.</li>
</ul>
<h2>3. Stepped Aluminum Heatsink Machining Spec &amp; Gap-Pad Cut List</h2>
<p>All stepped heatsink features align strictly to the <b>1 mm integer metric grid</b> (<code>User.1</code> = FET relief pockets, <code>User.2</code> = raised coil islands in Gerbers). Every single one of the <b>228 components</b> inside the <code>220 &times; 220 mm</code> heatsink footprint (<code>x = 8..228 mm, y = 8..228 mm</code>) is verified <b>&le; 0.89 mm tall</b>; all <b>53 tall components</b> (&gt;0.89 mm: <code>10&times; 220 &mu;F</code>, <code>J_PWR</code>, <code>4&times; SMDJ75A</code>, <code>LM5164</code>, <code>L_BUCK</code>, <code>RP2040</code>, <code>USB-C</code>, <code>J_SPI</code>, <code>16&times; INA241A2ID</code>, <code>2&times; MCP3208</code>) sit strictly on the right wing (<code>x &ge; 234 mm</code>, &ge;6 mm clear of the heatsink edge).</p>
<table><thead><tr><th>Feature / SKU</th><th>Qty / Wall</th><th>Exact Dimensions (mm)</th><th>Grid / Machining Tolerance</th><th>Notes</th></tr></thead><tbody>
<tr><td><b>Raised Coil Thermal Island</b></td><td>16 (4&times;4)</td><td><code>50.0 &times; 32.0</code> (datum Z = 0.00)</td><td>&plusmn;0.10 mm, flatness &le; 0.05 mm</td><td>Flat anodized/bare Al pressing 1.0 mm gap pad onto flat B.Cu over L1&ndash;L6 coils</td></tr>
<tr><td><b>FET Relief Pocket</b></td><td>16 (4&times;4)</td><td><code>24.0 &times; 18.0 &times; 0.85 deep</code></td><td>&plusmn;0.05 mm depth, R2.0 corner</td><td>Houses 2&times; LMG2100R044 (0.89 mm max) + WSLP2512 + 0603/0805 passives</td></tr>
<tr><td><b>Gap Pad SKU-1 (Coil Island)</b></td><td>16 pcs</td><td><code>50 &times; 32 &times; 1.0 mm</code></td><td>Pre-cut / sheared rectangle</td><td>Electrically insulating, k &ge; 5.0 W/m&middot;K (Fujipoly Sarcon XR-m / Laird Tflex HD90000), &ge;4 kV/mm</td></tr>
<tr><td><b>Gap Pad SKU-2 (FET Pocket)</b></td><td>16 pcs</td><td><code>24 &times; 18 &times; 1.0 mm</code></td><td>Pre-cut / sheared rectangle</td><td><b>MUST be electrically insulating</b> (LMG2100R044 exposed top is GaN die backside!)</td></tr>
</tbody></table>
<h2>4. Assembly, Inspection &amp; Step-by-Step Bring-Up Checklist</h2>
<ol>
<li><b>X-Ray / Paste Check:</b> Verify voiding &lt;25% on all 32&times; <code>LMG2100R044</code> central <code>PGND</code> pads (Pin 17) and <code>U_BUCK</code>/<code>U_MCU</code> thermal pads; confirm zero solder bridges on <code>RP2040</code> 0.4 mm pitch.</li>
<li><b>Pre-Heatsink Continuity &amp; Isolation:</b> Verify <code>+48V</code> to <code>PGND</code> &gt;10 k&Omega;; verify each coil <code>R_dc = 1.67 &Omega; &plusmn; 5%</code>; confirm zero parts exceed <code>0.89 mm</code> in <code>x = 8..228 mm</code>.</li>
<li><b>TIM &amp; Heatsink Mate:</b> Seat all 16&times; <code>50&times;32 mm</code> pads on raised islands and 16&times; <code>24&times;18 mm</code> pads in pockets; torque 8&times; M3 perimeter screws evenly in star pattern to 15% pad compression (~0.85 mm). Verify &gt;10 M&Omega; isolation from heatsink to <code>+48V</code> and <code>PGND</code>.</li>
<li><b>Low-Voltage Logic Bring-Up (No 48 V):</b> Power <code>+5V</code> bench supply (current limit 300 mA); verify <code>+3V3 = 3.30 V</code>, <code>VREF_2V5 = 2.500 V</code>, <code>RP2040</code> USB enumeration, <code>MCP3424</code> NTC reads ~25 &deg;C, and hardware shoot-through interlock blocks simultaneous <code>HI=LI=1</code>.</li>
<li><b>Staged Power Bring-Up:</b> Apply <code>+12 V</code> &rarr; <code>+24 V</code> &rarr; <code>+48 V</code> (1 A limit) with forced-air fan running; probe <code>CH01</code> switch node at 250&ndash;500 kHz to verify <code>V_SW,pk &lt; 65 V</code> before enabling all 16 channels.</li>
</ol>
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