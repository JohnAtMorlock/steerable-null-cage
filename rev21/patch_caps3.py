p = "build_pcb.py"
s = open(p).read()
def rep(old, new, count=1):
    global s
    assert s.count(old) >= 1, old
    s = s.replace(old, new)

rep("cx_b = 244.0 + (k % 2) * 12.0\n    cy_b = 15.0 + (k // 2) * 13.8", "cx_b = 241.5 + (k % 2) * 14.0\n    cy_b = 14.0 + (k // 2) * 12.0")
rep('cx_b, cy_b, angle=90.0, side="B", show_ref=(k == 0), ref_offset=(0, -7.6),', 'cx_b, cy_b, angle=0.0, side="B", show_ref=(k == 0), ref_offset=(0, -6.4),')
# move +48V wing spine left to x = 232.8 to clear the PGND pads of the left SMD polymer column
rep("add_track((COIL_CENTERS[0] - 11.5, y_bus), (235.0, y_bus), DRV_LAYER, 2.00, \"+48V\")",
    "add_track((COIL_CENTERS[0] - 11.5, y_bus), (232.8, y_bus), DRV_LAYER, 2.00, \"+48V\")")
rep("add_track((235.0, 10.0), (235.0, 222.0), DRV_LAYER, 2.40, \"+48V\")", "add_track((232.8, 10.0), (232.8, 222.0), DRV_LAYER, 2.40, \"+48V\")")
rep("add_track((235.0, 10.0), (235.0, 74.0), pcbnew.In5_Cu, 2.40, \"+48V\")", "add_track((232.8, 10.0), (232.8, 74.0), pcbnew.In5_Cu, 2.40, \"+48V\")")
rep("add_via((235.0, 10.0), VIA_D, VIA_DRILL, \"+48V\")", "add_via((232.8, 10.0), VIA_D, VIA_DRILL, \"+48V\")")
rep("add_via((235.0, 70.0), VIA_D, VIA_DRILL, \"+48V\")", "add_via((232.8, 70.0), VIA_D, VIA_DRILL, \"+48V\")")
rep("(275.5, 19.5), (235.0, 19.5)], pcbnew.In5_Cu", "(275.5, 19.5), (232.8, 19.5)], pcbnew.In5_Cu")
rep("add_ortho([vp_b48, (235.0, vp_b48[1]), (235.0, 70.0)], pcbnew.In5_Cu, 0.70, \"+48V\")",
    "add_ortho([vp_b48, (232.8, vp_b48[1]), (232.8, 70.0)], pcbnew.In5_Cu, 0.70, \"+48V\")")
a = s.index("for cb in blk_fps:")
bnd = s.index("# 5B. Upper-Mid Bay")
new_routes = '''for cb in blk_fps:
    pa, pb_ = pad_xy(cb, 1), pad_xy(cb, 2)
    p_pos, p_neg = (pa, pb_) if pa[0] > pb_[0] else (pb_, pa)   # + terminal on the right
    for pad in cb.Pads():
        px = pad.GetPosition().x / 1e6
        pad.SetNet(get_net("+48V" if abs(px - p_pos[0]) < 1e-3 else "PGND"))
    cx_ = cb.GetPosition().x / 1e6
    cy_ = cb.GetPosition().y / 1e6
    # + terminal (right) -> B.Cu stub -> via above the row -> In5.Cu feed -> +48V spine x = 232.8
    sp = (p_pos[0] + 1.0, p_pos[1])
    vp = (sp[0], cy_ - 4.0)
    add_ortho([p_pos, sp, vp], DRV_LAYER, 1.00, "+48V")
    add_via(vp, 1.00, 0.50, "+48V")
    add_track(vp, (232.8, vp[1]), pcbnew.In5_Cu, 1.00, "+48V")
    # - terminal (left) -> B.Cu stub -> via below the row -> In6.Cu feed -> PGND spine x = 232.5
    sn = (p_neg[0] - 1.0, p_neg[1])
    vn = (sn[0], cy_ + 4.0)
    add_ortho([p_neg, sn, vn], DRV_LAYER, 1.00, "PGND")
    add_via(vn, 1.00, 0.50, "PGND")
    add_track(vn, (232.5, vn[1]), PGND_LAYER, 1.00, "PGND")

'''
s = s[:a] + new_routes + s[bnd:]
open(p, "w").write(s)
print("ok")
