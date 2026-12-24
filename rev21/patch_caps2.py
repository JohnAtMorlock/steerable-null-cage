p = "build_pcb.py"
s = open(p).read()
old = "cy_b = 12.0 + (k // 2) * 13.8"
assert old in s
s = s.replace(old, "cy_b = 15.0 + (k // 2) * 13.8")
a = s.index("for cb in blk_fps:")
bnd = s.index("# 5B. Upper-Mid Bay")
new_routes = '''for cb in blk_fps:
    pa, pb_ = pad_xy(cb, 1), pad_xy(cb, 2)
    p_pos, p_neg = (pa, pb_) if pa[1] < pb_[1] else (pb_, pa)   # + terminal on the top (smaller y)
    for pad in cb.Pads():
        py = pad.GetPosition().y / 1e6
        pad.SetNet(get_net("+48V" if abs(py - p_pos[1]) < 1e-3 else "PGND"))
    cx_ = cb.GetPosition().x / 1e6
    # + terminal -> B.Cu stub right -> via -> In5.Cu horizontal feed -> wing +48V spine x = 235
    vp = (cx_ + 2.4, p_pos[1])
    add_track(p_pos, vp, DRV_LAYER, 1.00, "+48V")
    add_via(vp, 1.00, 0.50, "+48V")
    add_track(vp, (235.0, vp[1]), pcbnew.In5_Cu, 1.00, "+48V")
    # - terminal -> B.Cu stub left -> via -> In6.Cu horizontal feed -> PGND spine x = 232.5
    vn = (cx_ - 2.4, p_neg[1])
    add_track(p_neg, vn, DRV_LAYER, 1.00, "PGND")
    add_via(vn, 1.00, 0.50, "PGND")
    add_track(vn, (232.5, vn[1]), PGND_LAYER, 1.00, "PGND")

'''
s = s[:a] + new_routes + s[bnd:]
open(p, "w").write(s)
print("ok")
