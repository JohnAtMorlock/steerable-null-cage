import pcbnew
for name in ["CP_Elec_10x12.6", "CP_Elec_10x10.5", "LED_0603_1608Metric", "R_0805_2012Metric", "R_1206_3216Metric"]:
    lib = "LED_SMD" if name.startswith("LED") else ("Resistor_SMD" if name.startswith("R_") else "Capacitor_SMD")
    fp = pcbnew.FootprintLoad("/usr/share/kicad/footprints/" + lib + ".pretty", name)
    fp.BuildCourtyardCaches()
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    print(name, "crt", round(bb.GetWidth()/1e6,2), round(bb.GetHeight()/1e6,2), [(p.GetNumber(), round(p.GetPosition().x/1e6,2), round(p.GetPosition().y/1e6,2), round(p.GetSize().x/1e6,2), round(p.GetSize().y/1e6,2)) for p in fp.Pads()])
    print("   models", [m.m_Filename for m in fp.Models()])
