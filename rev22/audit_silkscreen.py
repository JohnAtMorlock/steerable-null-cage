
import pcbnew
b = pcbnew.LoadBoard("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/steerable_null_consolidated_8l.kicad_pcb")

pads_b, pads_f = [], []
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        r = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()), f"{ref}:{p.GetName()}")
        if p.IsOnLayer(pcbnew.B_Mask) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            pads_b.append(r)
        if p.IsOnLayer(pcbnew.F_Mask) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            pads_f.append(r)

def overlap(a, b, m=0.10):
    return (a[0]-m < b[2] and a[2]+m > b[0] and a[1]-m < b[3] and a[3]+m > b[1])

texts = []
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        bb = d.GetBoundingBox()
        kn = d.IsKnockout() if hasattr(d, "IsKnockout") else False
        pad_m = 0.40 if kn else 0.15
        texts.append(("PCB_TEXT", d.GetText(), d.GetLayerName(), d.IsMirrored(), d.GetTextAngleDegrees(), kn,
                      (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())), pad_m))

for fp in b.GetFootprints():
    for t in [fp.Reference(), fp.Value()]:
        if t.IsVisible() and t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            bb = t.GetBoundingBox()
            texts.append(("FP_TEXT", f"{fp.GetReference()}({t.GetText()})", t.GetLayerName(), t.IsMirrored(), t.GetTextAngleDegrees(), False,
                          (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())), 0.15))

print(f"Auditing {len(texts)} silkscreen text items against {len(pads_b)} B-pads & {len(pads_f)} F-pads...")
bad_orient, pad_hits, text_hits = [], [], []

for i, (kind, txt, lyr, mir, ang, kn, bb, pm) in enumerate(texts):
    ang_n = round(ang % 360, 1)
    if lyr == "B.Silkscreen" and (not mir or ang_n not in (0.0, 90.0)):
        bad_orient.append((kind, txt, lyr, mir, ang_n, (round((bb[0]+bb[2])/2,2), round((bb[1]+bb[3])/2,2))))
    if lyr == "F.Silkscreen" and (mir or ang_n not in (0.0, 90.0)):
        bad_orient.append((kind, txt, lyr, mir, ang_n, (round((bb[0]+bb[2])/2,2), round((bb[1]+bb[3])/2,2))))
    plist = pads_b if lyr == "B.Silkscreen" else pads_f
    for p in plist:
        if overlap(bb, p, pm):
            pad_hits.append((txt, lyr, kn, (round((bb[0]+bb[2])/2,2), round((bb[1]+bb[3])/2,2)), p[4]))
    for j in range(i+1, len(texts)):
        t2 = texts[j]
        if t2[2] == lyr and overlap(bb, t2[6], 0.12):
            text_hits.append((txt, t2[1], lyr, (round((bb[0]+bb[2])/2,2), round((bb[1]+bb[3])/2,2))))

print(f"=== ORIENTATION ISSUES: {len(bad_orient)} ===")
for x in bad_orient[:30]: print(" ", x)
print(f"=== SILK-OVER-PAD HITS: {len(pad_hits)} ===")
for x in pad_hits[:40]: print(" ", x)
print(f"=== SILK-OVER-SILK TEXT HITS: {len(text_hits)} ===")
for x in text_hits[:30]: print(" ", x)
