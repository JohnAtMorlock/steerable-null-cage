import pcbnew, os, sys
base = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l"
b = pcbnew.LoadBoard(os.path.join(base, "kicad/steerable_null_consolidated_8l.kicad_pcb"))
info = {}
for fp in b.GetFootprints():
    lib = str(fp.GetFPIDAsString())
    ok = []
    for m in fp.Models():
        p = m.m_Filename.replace("$" + "{KICAD9_3DMODEL_DIR}", "/usr/share/kicad/3dmodels").replace("$" + "{KICAD8_3DMODEL_DIR}", "/usr/share/kicad/3dmodels").replace("$" + "{KIPRJMOD}", os.path.join(base,"kicad"))
        cands = [p, os.path.splitext(p)[0] + ".step", os.path.splitext(p)[0] + ".wrl"]
        ok.append((m.m_Filename, any(os.path.exists(c) for c in cands)))
    info.setdefault(lib, [0, ok, []])
    info[lib][0] += 1
    info[lib][2].append(fp.GetReference())
for lib,(n,ok,refs) in sorted(info.items()):
    print(n, lib, ok, refs[:5])
print("total", len(b.GetFootprints()))
