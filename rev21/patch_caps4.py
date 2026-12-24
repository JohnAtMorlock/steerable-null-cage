p = "build_pcb.py"
s = open(p).read()
def rep(old, new):
    global s
    assert old in s, old
    s = s.replace(old, new)
rep('add_track((232.5, 7.5), (232.5, 230.0), PGND_LAYER, 1.20, "PGND")', 'add_track((231.3, 7.5), (231.3, 230.0), PGND_LAYER, 1.00, "PGND")')
rep('add_track((232.5, 7.5), (263.0, 7.5), PGND_LAYER, 1.20, "PGND")', 'add_track((231.3, 7.5), (263.0, 7.5), PGND_LAYER, 1.20, "PGND")')
rep('add_track((232.5, 230.0), (263.0, 230.0), PGND_LAYER, 1.20, "PGND")', 'add_track((231.3, 230.0), (263.0, 230.0), PGND_LAYER, 1.20, "PGND")')
rep('(263.0 if vp[0] > 250.0 else 232.5, vp[1])', '(263.0 if vp[0] > 250.0 else 231.3, vp[1])')
rep('add_track((232.8, 10.0), (232.8, 222.0), DRV_LAYER, 2.40, "+48V")', 'add_track((233.4, 10.0), (233.4, 222.0), DRV_LAYER, 2.00, "+48V")')
rep('add_track((232.8, 10.0), (232.8, 74.0), pcbnew.In5_Cu, 2.40, "+48V")', 'add_track((233.4, 10.0), (233.4, 74.0), pcbnew.In5_Cu, 2.00, "+48V")')
s = s.replace("(232.8,", "(233.4,")
rep('add_track((COIL_CENTERS[0] - 11.5, y_bus), (232.8, y_bus), DRV_LAYER, 2.00, "+48V")', 'add_track((COIL_CENTERS[0] - 11.5, y_bus), (233.4, y_bus), DRV_LAYER, 2.00, "+48V")')
rep('''    sn = (p_neg[0] - 1.0, p_neg[1])
    vn = (sn[0], cy_ + 4.0)
    add_ortho([p_neg, sn, vn], DRV_LAYER, 1.00, "PGND")''', '''    vn = (p_neg[0], cy_ + 4.0)
    add_track(p_neg, vn, DRV_LAYER, 1.00, "PGND")''')
rep('add_track(vn, (232.5, vn[1]), PGND_LAYER, 1.00, "PGND")', 'add_track(vn, (231.3, vn[1]), PGND_LAYER, 1.00, "PGND")')
open(p, "w").write(s)
print("ok")
