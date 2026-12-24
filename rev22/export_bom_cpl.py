import csv, json, os
import pcbnew

BASE = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
PCB = os.path.join(BASE, "kicad/steerable_null_consolidated_8l.kicad_pcb")
META = os.path.join(BASE, "pcb_build_meta.json")

meta = json.load(open(META))
mpn_by_ref = {p["ref"]: p.get("mpn", "") for p in meta.get("bom", [])}

# Verified common LCSC codes for key Jellybean/IC parts (blank = Mouser/DigiKey/direct MPN)
LCSC_MAP = {
    "SMDJ58A": "C113984",
    "B5819W-7-F": "C8598",
    "TCA9535PWR": "C130016",
    "REF3025AIDBZR": "C36655",
    "LM5164DDAR": "C2687166",
    "INA241A2IDGKR": "C5381054",
    "TMP1075NDRLR": "C2687237",
    "W25Q128JVSIQ": "C97521",
    "AT24C256C-SSHL-T": "C6482",
    "Si2301CDS-T1-GE3": "C10487",
}

b = pcbnew.LoadBoard(PCB)
bom_rows = {}
cpl_rows = []
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.GetReference()
    val = fp.GetValue()
    fpid = str(fp.GetFPID().GetLibItemName())
    pos = fp.GetPosition()
    x_mm = pcbnew.ToMM(pos.x)
    y_mm = pcbnew.ToMM(pos.y)
    rot = fp.GetOrientationDegrees()
    side = "bottom" if fp.GetLayer() == pcbnew.B_Cu else "top"
    if not ref or ref.startswith("H") or ref.startswith("FID"):
        continue
    mpn = mpn_by_ref.get(ref, "")
    lcsc = LCSC_MAP.get(mpn, "")
    cpl_rows.append((ref, val, fpid, f"{x_mm:.3f}", f"{y_mm:.3f}", f"{rot:.1f}", side))
    key = (val, fpid, mpn, lcsc)
    bom_rows.setdefault(key, []).append(ref)

with open(os.path.join(BASE, "fab/bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Qty", "Value", "Footprint", "MPN", "LCSC", "Designators"])
    for (val, fpid, mpn, lcsc), refs in sorted(bom_rows.items(), key=lambda kv: (-len(kv[1]), kv[0][0])):
        w.writerow([len(refs), val, fpid, mpn, lcsc, " ".join(refs)])

with open(os.path.join(BASE, "fab/cpl.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
    for r in cpl_rows:
        w.writerow(r)

print(f"Exported BOM ({len(bom_rows)} unique line items, {len(cpl_rows)} placed parts) & CPL")
