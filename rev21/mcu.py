import pcbnew
b = pcbnew.LoadBoard("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/kicad/steerable_null_consolidated_8l.kicad_pcb")
for fp in b.GetFootprints():
    if fp.GetReference() == "U_MCU":
        for p in sorted(fp.Pads(), key=lambda p: int(p.GetNumber()) if p.GetNumber().isdigit() else 99):
            print(p.GetNumber(), round(p.GetPosition().x/1e6,2), round(p.GetPosition().y/1e6,2), p.GetNetname(), round(p.GetSize().x/1e6,2), round(p.GetSize().y/1e6,2))
