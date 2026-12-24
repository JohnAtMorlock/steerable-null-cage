"""DRC-safe multi-layer A* grid router (pure stdlib array, zero external deps).
Routes all signal nets across In1.Cu, In2.Cu, In4.Cu, In5.Cu (plus 0.10 mm micro-escape on B.Cu),
never breaking In6.Cu (PGND plane), In3.Cu (+3V3 zone), or any 6L planar coil copper.
"""
from array import array
import heapq
import math
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM

BOARD_W = 280.0
BOARD_H = 238.0
RES = 0.25
NX = int(round(BOARD_W / RES)) + 1
NY = int(round(BOARD_H / RES)) + 1
PLANE = NX * NY
TRK_W = 0.125
CLR_TRK = 0.122
VIA_D = 0.48
VIA_DRILL = 0.22
HOLE_CLR = 0.27     # >= 0.25 mm KiCad hole_clearance constraint!

ROUTE_LAYERS = [pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.In5_Cu, pcbnew.F_Cu]
NL = len(ROUTE_LAYERS)
LYR_TO_IDX = {l: i for i, l in enumerate(ROUTE_LAYERS)}

def P(x, y):
    return VECTOR2I(MM(x), MM(y))

def gx(x):
    v = int(round(x / RES))
    return 0 if v < 0 else (NX - 1 if v >= NX else v)

def gy(y):
    v = int(round(y / RES))
    return 0 if v < 0 else (NY - 1 if v >= NY else v)

def mark_disc(arr, base, cx, cy, rad_mm, nc):
    rad_eff = rad_mm + 0.03
    r = int(math.ceil(rad_eff / RES)) + 1
    ix, iy = gx(cx), gy(cy)
    x0, x1 = max(0, ix - r), min(NX - 1, ix + r)
    y0, y1 = max(0, iy - r), min(NY - 1, iy + r)
    r2 = rad_eff * rad_eff
    for y in range(y0, y1 + 1):
        dy = y * RES - cy
        dy2 = dy * dy
        row = base + y * NX
        for x in range(x0, x1 + 1):
            dx = x * RES - cx
            if dx * dx + dy2 <= r2:
                idx = row + x
                cur = arr[idx]
                if cur == 0:
                    arr[idx] = nc
                elif cur != nc:
                    arr[idx] = -1

def mark_rect(arr, base, x1, y1, x2, y2, pad_mm, nc):
    ix0 = max(0, int(math.ceil((min(x1, x2) - pad_mm) / RES - 1e-9)))
    ix1 = min(NX - 1, int(math.floor((max(x1, x2) + pad_mm) / RES + 1e-9)))
    iy0 = max(0, int(math.ceil((min(y1, y2) - pad_mm) / RES - 1e-9)))
    iy1 = min(NY - 1, int(math.floor((max(y1, y2) + pad_mm) / RES + 1e-9)))
    for y in range(iy0, iy1 + 1):
        row = base + y * NX
        for x in range(ix0, ix1 + 1):
            idx = row + x
            cur = arr[idx]
            if cur == 0:
                arr[idx] = nc
            elif cur != nc:
                arr[idx] = -1

def mark_seg(arr, base, x1, y1, x2, y2, rad_mm, nc):
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-4:
        mark_disc(arr, base, x1, y1, rad_mm, nc)
        return
    if abs(dx) < 1e-3 or abs(dy) < 1e-3:
        mark_rect(arr, base, x1, y1, x2, y2, rad_mm, nc)
        return
    steps = max(2, int(math.ceil(dist / (RES * 0.6))))
    for k in range(steps + 1):
        t = k / steps
        mark_disc(arr, base, x1 + dx * t, y1 + dy * t, rad_mm, nc)

def build_grids(b):
    grid = array('i', [0]) * (NL * PLANE)
    via_blk = array('i', [0]) * PLANE
    existing_vias = []

    edge = int(math.ceil(1.0 / RES))
    for li in range(NL):
        base = li * PLANE
        for y in list(range(edge)) + list(range(NY - edge, NY)):
            row = base + y * NX
            for x in range(NX):
                grid[row + x] = -1
        for y in range(NY):
            row = base + y * NX
            for x in list(range(edge)) + list(range(NX - edge, NX)):
                grid[row + x] = -1
    for y in list(range(edge)) + list(range(NY - edge, NY)):
        row = y * NX
        for x in range(NX):
            via_blk[row + x] = -1
    for y in range(NY):
        row = y * NX
        for x in list(range(edge)) + list(range(NX - edge, NX)):
            via_blk[row + x] = -1

    half_trk = TRK_W / 2.0 + CLR_TRK
    v_pad_clr = max(VIA_D / 2.0 + CLR_TRK, VIA_DRILL / 2.0 + HOLE_CLR)

    for t in b.GetTracks():
        nc = t.GetNetCode()
        if nc == 0:
            nc = -1
        if isinstance(t, pcbnew.PCB_VIA):
            x = pcbnew.ToMM(t.GetPosition().x)
            y = pcbnew.ToMM(t.GetPosition().y)
            d = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))
            existing_vias.append((x, y, nc))
            r_t = d / 2.0 + half_trk
            for li in range(NL):
                mark_disc(grid, li * PLANE, x, y, r_t, nc)
            mark_disc(via_blk, 0, x, y, max(d / 2.0 + VIA_D / 2.0 + CLR_TRK, d / 2.0 + VIA_DRILL / 2.0 + HOLE_CLR), -1)
        else:
            l = t.GetLayer()
            x1, y1 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            x2, y2 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            w = pcbnew.ToMM(t.GetWidth())
            if l in LYR_TO_IDX:
                mark_seg(grid, LYR_TO_IDX[l] * PLANE, x1, y1, x2, y2, w / 2.0 + half_trk, nc)
            mark_seg(via_blk, 0, x1, y1, x2, y2, w / 2.0 + v_pad_clr, nc)

    for fp in b.GetFootprints():
        for pad in fp.Pads():
            nc = pad.GetNetCode()
            if nc == 0:
                nc = -1
            bb = pad.GetBoundingBox()
            x1, y1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
            x2, y2 = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
            attr = pad.GetAttribute()
            if attr in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                pad_clr = HOLE_CLR + half_trk
                for li in range(NL):
                    mark_rect(grid, li * PLANE, x1, y1, x2, y2, pad_clr, nc)
                mark_rect(via_blk, 0, x1, y1, x2, y2, HOLE_CLR + VIA_D / 2.0 + 0.05, nc)
            else:
                mark_rect(via_blk, 0, x1, y1, x2, y2, v_pad_clr + 0.05, nc)
    # Block In3.Cu inside the wing +3V3 zone (x=238.0..278.5, y=63.0..228.0) with 0.65 mm clearance!
    in3_i = LYR_TO_IDX[pcbnew.In3_Cu]
    mark_rect(grid, in3_i * PLANE, 238.0, 63.0, 278.5, 228.0, 0.65, -1)
    # Block F.Cu everywhere outside the empty control wing (x <= 238.0) so coils/buses on F.Cu are 100% untouched!
    fcu_i = LYR_TO_IDX[pcbnew.F_Cu]
    mark_rect(grid, fcu_i * PLANE, 0.0, 0.0, 238.0, BOARD_H, 0.65, -1)
    return grid, via_blk, existing_vias

def astar_route(grid, via_blk, nc, sx, sy, s_layers, tx, ty, t_layers, max_exp=600000, base_grid=None, base_via_blk=None, ripup_pen=0, hist=None):
    gxs, gys = gx(sx), gy(sy)
    gxt, gyt = gx(tx), gy(ty)
    t_set = set(t_layers)
    pref_h = (True, False, True, True, False, False)

    pq = []
    gscore = {}
    parent = {}
    for li in s_layers:
        st = (li * PLANE) + gys * NX + gxs
        gscore[st] = 0
        h = abs(gxt - gxs) + abs(gyt - gys)
        heapq.heappush(pq, (h * 11, 0, li, gxs, gys, st))

    exp = 0
    goal = None
    heappop = heapq.heappop
    heappush = heapq.heappush
    while pq and exp < max_exp:
        f, g, li, x, y, st = heappop(pq)
        if g > gscore.get(st, 10**9):
            continue
        if x == gxt and y == gyt and li in t_set:
            goal = st
            break
        exp += 1
        base = li * PLANE
        ph = pref_h[li]
        for dx, dy, step_h in ((1, 0, True), (-1, 0, True), (0, 1, False), (0, -1, False)):
            nx, ny = x + dx, y + dy
            if nx <= 0 or nx >= NX - 1 or ny <= 0 or ny >= NY - 1:
                continue
            nst = base + ny * NX + nx
            v = grid[nst]
            pen = 0
            if v != 0 and v != nc:
                if not (nx == gxt and ny == gyt and li in t_set):
                    if ripup_pen > 0 and base_grid is not None:
                        bv = base_grid[nst]
                        if bv != 0 and bv != nc:
                            continue
                        pen = ripup_pen
                    else:
                        continue
            step = (10 if (step_h == ph) else 11) + pen + (hist[nst] if hist is not None else 0)
            ng = g + step
            if ng < gscore.get(nst, 10**9):
                gscore[nst] = ng
                parent[nst] = st
                h = abs(gxt - nx) + abs(gyt - ny)
                heappush(pq, (ng + h * 11, ng, li, nx, ny, nst))

        xy = y * NX + x
        vb = via_blk[xy]
        vb_ok = (vb == 0 or vb == nc)
        v_pen = 0
        if not vb_ok and ripup_pen > 0 and base_via_blk is not None:
            bvb = base_via_blk[xy]
            if bvb == 0 or bvb == nc:
                vb_ok = True
                v_pen = ripup_pen * 2
        if vb_ok:
            for nli in range(NL):
                if nli == li:
                    continue
                nst = nli * PLANE + xy
                v = grid[nst]
                l_pen = 0
                if v != 0 and v != nc:
                    if ripup_pen > 0 and base_grid is not None:
                        bv = base_grid[nst]
                        if bv != 0 and bv != nc:
                            continue
                        l_pen = ripup_pen
                    else:
                        continue
                ng = g + 42 + v_pen + l_pen
                if ng < gscore.get(nst, 10**9):
                    gscore[nst] = ng
                    parent[nst] = st
                    h = abs(gxt - x) + abs(gyt - y)
                    heappush(pq, (ng + h * 11, ng, nli, x, y, nst))

    if goal is None:
        return None
    path = []
    cur = goal
    while cur is not None:
        li = cur // PLANE
        rem = cur - li * PLANE
        y = rem // NX
        x = rem - y * NX
        path.append((li, x, y))
        cur = parent.get(cur)
    path.reverse()
    return path

def commit_path(b, grid, via_blk, existing_vias, net, path, sx, sy, tx, ty, added=None):
    nc = net.GetNetCode()
    half_trk = TRK_W / 2.0 + CLR_TRK
    v_pad_clr = max(VIA_D / 2.0 + CLR_TRK, VIA_DRILL / 2.0 + HOLE_CLR)

    def add_seg(p1, p2, lyr):
        if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 1e-4:
            return
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(p1[0], p1[1]))
        t.SetEnd(P(p2[0], p2[1]))
        t.SetWidth(MM(TRK_W))
        t.SetLayer(lyr)
        t.SetNet(net)
        b.Add(t)
        if added is not None: added.append(t)
        mark_seg(grid, LYR_TO_IDX[lyr] * PLANE, p1[0], p1[1], p2[0], p2[1], half_trk, nc)
        mark_seg(via_blk, 0, p1[0], p1[1], p2[0], p2[1], TRK_W / 2.0 + v_pad_clr, nc)

    def add_v(x, y):
        for ex, ey, enc in existing_vias:
            if math.hypot(x - ex, y - ey) < 0.10:
                return
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(P(x, y))
        v.SetWidth(MM(VIA_D))
        v.SetDrill(MM(VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(net)
        b.Add(v)
        if added is not None: added.append(v)
        existing_vias.append((x, y, nc))
        for li in range(NL):
            mark_disc(grid, li * PLANE, x, y, VIA_D / 2.0 + half_trk, nc)
        mark_disc(via_blk, 0, x, y, VIA_D + CLR_TRK + 0.06, -1)

    li0, x0, y0 = path[0]
    add_seg((sx, sy), (x0 * RES, y0 * RES), ROUTE_LAYERS[li0])

    i = 0
    while i < len(path) - 1:
        li, x, y = path[i]
        nli, nx, ny = path[i + 1]
        if nli != li:
            add_v(x * RES, y * RES)
            i += 1
            continue
        dx, dy = nx - x, ny - y
        j = i + 1
        while j + 1 < len(path):
            pli, px, py = path[j]
            qli, qx, qy = path[j + 1]
            if qli == li and (qx - px) == dx and (qy - py) == dy:
                j += 1
            else:
                break
        _, ex, ey = path[j]
        add_seg((x * RES, y * RES), (ex * RES, ey * RES), ROUTE_LAYERS[li])
        i = j

    li_end, xe, ye = path[-1]
    add_seg((xe * RES, ye * RES), (tx, ty), ROUTE_LAYERS[li_end])

def route_point_pairs(b, net_pairs):
    """Pass 1 shortest-first strict A*, then PathFinder targeted rip-up-and-reroute with
    per-pair owner_grid (never rips unrelated segments of multi-pin nets) and congestion history."""
    from collections import deque
    ordered = sorted(net_pairs, key=lambda item: math.hypot(item[1][0]-item[2][0], item[1][1]-item[2][1]))
    all_inner = [0, 1, 2, 3, 4, 5]

    base_grid, base_via_blk, base_existing_vias = build_grids(b)
    grid = array('i', base_grid)
    via_blk = array('i', base_via_blk)
    owner_grid = array('i', [0]) * (NL * PLANE)
    via_owner = array('i', [0]) * PLANE
    hist = array('H', [0]) * (NL * PLANE)
    existing_vias = list(base_existing_vias)

    items = []
    for net_name, p1, p2 in ordered:
        net = b.FindNet(net_name)
        if p2[0] > p1[0]:
            p1, p2 = p2, p1
        items.append((net_name, p1, p2, net, net.GetNetCode() if net else 0))

    half_trk = TRK_W / 2.0 + CLR_TRK
    v_pad_clr = max(VIA_D / 2.0 + CLR_TRK, VIA_DRILL / 2.0 + HOLE_CLR)

    def mark_owner_seg(arr, offset, x1, y1, x2, y2, pad, val):
        ix0 = max(0, min(NX - 1, int(math.floor((min(x1, x2) - pad) / RES))))
        ix1 = max(0, min(NX - 1, int(math.ceil((max(x1, x2) + pad) / RES))))
        iy0 = max(0, min(NY - 1, int(math.floor((min(y1, y2) - pad) / RES))))
        iy1 = max(0, min(NY - 1, int(math.ceil((max(y1, y2) + pad) / RES))))
        for y in range(iy0, iy1 + 1):
            r = offset + y * NX
            for x in range(ix0, ix1 + 1):
                arr[r + x] = val

    def mark_owner_disc(arr, offset, cx, cy, rad, val):
        ix0 = max(0, min(NX - 1, int(math.floor((cx - rad) / RES))))
        ix1 = max(0, min(NX - 1, int(math.ceil((cx + rad) / RES))))
        iy0 = max(0, min(NY - 1, int(math.floor((cy - rad) / RES))))
        iy1 = max(0, min(NY - 1, int(math.ceil((cy + rad) / RES))))
        r2 = rad * rad
        for y in range(iy0, iy1 + 1):
            dy2 = (y * RES - cy) ** 2
            r = offset + y * NX
            for x in range(ix0, ix1 + 1):
                if (x * RES - cx) ** 2 + dy2 <= r2:
                    arr[r + x] = val

    def rasterize_pid(pid, rpath, also_board=False):
        net_name, p1, p2, net, nc = items[pid]
        sx, sy = p1
        tx, ty = p2
        objs = [] if also_board else None
        if also_board:
            commit_path(b, grid, via_blk, existing_vias, net, rpath, sx, sy, tx, ty, objs)
        # Mark owner_grid / via_owner (and grid/via_blk if not also_board)
        opid = pid + 1
        li0, x0, y0 = rpath[0]
        if not also_board:
            mark_seg(grid, li0 * PLANE, sx, sy, x0 * RES, y0 * RES, half_trk, nc)
            mark_seg(via_blk, 0, sx, sy, x0 * RES, y0 * RES, TRK_W / 2.0 + v_pad_clr, nc)
        mark_owner_seg(owner_grid, li0 * PLANE, sx, sy, x0 * RES, y0 * RES, half_trk, opid)
        mark_owner_seg(via_owner, 0, sx, sy, x0 * RES, y0 * RES, TRK_W / 2.0 + v_pad_clr, opid)
        i = 0
        while i < len(rpath) - 1:
            li, x, y = rpath[i]
            nli, nx, ny = rpath[i + 1]
            if nli != li:
                vx, vy = x * RES, y * RES
                if not also_board:
                    existing_vias.append((vx, vy, nc))
                    for lii in range(NL):
                        mark_disc(grid, lii * PLANE, vx, vy, VIA_D / 2.0 + half_trk, nc)
                    mark_disc(via_blk, 0, vx, vy, VIA_D + CLR_TRK + 0.06, -1)
                for lii in range(NL):
                    mark_owner_disc(owner_grid, lii * PLANE, vx, vy, VIA_D / 2.0 + half_trk, opid)
                mark_owner_disc(via_owner, 0, vx, vy, VIA_D + CLR_TRK + 0.06, opid)
                i += 1
                continue
            dx, dy = nx - x, ny - y
            j = i + 1
            while j + 1 < len(rpath):
                pli, px, py = rpath[j]
                qli, qx, qy = rpath[j + 1]
                if qli == li and (qx - px) == dx and (qy - py) == dy:
                    j += 1
                else:
                    break
            _, ex, ey = rpath[j]
            if not also_board:
                mark_seg(grid, li * PLANE, x * RES, y * RES, ex * RES, ey * RES, half_trk, nc)
                mark_seg(via_blk, 0, x * RES, y * RES, ex * RES, ey * RES, TRK_W / 2.0 + v_pad_clr, nc)
            mark_owner_seg(owner_grid, li * PLANE, x * RES, y * RES, ex * RES, ey * RES, half_trk, opid)
            mark_owner_seg(via_owner, 0, x * RES, y * RES, ex * RES, ey * RES, TRK_W / 2.0 + v_pad_clr, opid)
            i = j
        li_end, xe, ye = rpath[-1]
        if not also_board:
            mark_seg(grid, li_end * PLANE, xe * RES, ye * RES, tx, ty, half_trk, nc)
            mark_seg(via_blk, 0, xe * RES, ye * RES, tx, ty, TRK_W / 2.0 + v_pad_clr, nc)
        mark_owner_seg(owner_grid, li_end * PLANE, xe * RES, ye * RES, tx, ty, half_trk, opid)
        mark_owner_seg(via_owner, 0, xe * RES, ye * RES, tx, ty, TRK_W / 2.0 + v_pad_clr, opid)
        return objs

    def rebuild_grids():
        nonlocal grid, via_blk, owner_grid, via_owner, existing_vias
        grid = array('i', base_grid)
        via_blk = array('i', base_via_blk)
        owner_grid = array('i', [0]) * (NL * PLANE)
        via_owner = array('i', [0]) * PLANE
        existing_vias = list(base_existing_vias)
        for rpid, rpath in routed_paths.items():
            rasterize_pid(rpid, rpath, also_board=False)

    routed_paths = {}
    pending = deque()
    for pid, (net_name, p1, p2, net, nc) in enumerate(items):
        if net is None:
            continue
        path = astar_route(grid, via_blk, nc, p1[0], p1[1], all_inner, p2[0], p2[1], all_inner, max_exp=800000)
        if path is not None:
            routed_paths[pid] = path
            rasterize_pid(pid, path, also_board=False)
        else:
            pending.append(pid)
    print(f"[wing_router] Initial strict pass: Routed {len(routed_paths)}/{len(items)}, pending={len(pending)}", flush=True)

    best_routed = dict(routed_paths)
    best_pending = list(pending)

    steps = 0
    max_steps = 600
    while pending and steps < max_steps:
        steps += 1
        pid = pending.popleft()
        net_name, p1, p2, net, nc = items[pid]
        # 1. Try strict A* first
        path = astar_route(grid, via_blk, nc, p1[0], p1[1], all_inner, p2[0], p2[1], all_inner, max_exp=1500000, hist=hist)
        if path is not None:
            routed_paths[pid] = path
            rasterize_pid(pid, path, also_board=False)
            if len(routed_paths) > len(best_routed):
                best_routed = dict(routed_paths)
                best_pending = list(pending)
            continue
        # 2. Rip-up A*: cross routed nets at high penalty, NEVER fixed obstacles
        rpath = astar_route(grid, via_blk, nc, p1[0], p1[1], all_inner, p2[0], p2[1], all_inner,
                            max_exp=1200000, base_grid=base_grid, base_via_blk=base_via_blk, ripup_pen=600, hist=hist)
        if rpath is None:
            print(f"[wing_router] rpath=None for {net_name} {p1}->{p2}", flush=True)
            pending.append(pid)
            continue
        # 3. Collect ALL blocking pids within the 3x3 track envelope (and 5x5 via envelope) of rpath!
        blockers = set()
        for k, (li, x, y) in enumerate(rpath):
            st = li * PLANE + y * NX + x
            if grid[st] != 0 and grid[st] != nc and hist[st] < 600:
                hist[st] += 40
            for dy in (-1, 0, 1):
                ny = y + dy
                if 0 <= ny < NY:
                    row_off = li * PLANE + ny * NX
                    for dx in (-1, 0, 1):
                        nx = x + dx
                        if 0 <= nx < NX:
                            op = owner_grid[row_off + nx]
                            if op > 0 and (op - 1) in routed_paths and items[op - 1][4] != nc:
                                blockers.add(op - 1)
            if k + 1 < len(rpath) and rpath[k + 1][0] != li:
                for dy in (-2, -1, 0, 1, 2):
                    ny = y + dy
                    if 0 <= ny < NY:
                        for dx in (-2, -1, 0, 1, 2):
                            nx = x + dx
                            if 0 <= nx < NX:
                                vop = via_owner[ny * NX + nx]
                                if vop > 0 and (vop - 1) in routed_paths and items[vop - 1][4] != nc:
                                    blockers.add(vop - 1)
                                for lii in range(NL):
                                    op2 = owner_grid[lii * PLANE + ny * NX + nx]
                                    if op2 > 0 and (op2 - 1) in routed_paths and items[op2 - 1][4] != nc:
                                        blockers.add(op2 - 1)
        if not blockers:
            if all(grid[li * PLANE + y * NX + x] in (0, nc) for li, x, y in rpath):
                routed_paths[pid] = rpath
                rasterize_pid(pid, rpath, also_board=False)
                if len(routed_paths) > len(best_routed):
                    best_routed = dict(routed_paths)
                    best_pending = list(pending)
                continue
            pending.append(pid)
            continue
        # Rip up ONLY those exact blocking pids
        for bpid in blockers:
            routed_paths.pop(bpid, None)
            pending.append(bpid)
        rebuild_grids()
        # Try strict A* first (cleaner), falling back to rpath itself (guaranteed clear of fixed obstacles!)
        spath = astar_route(grid, via_blk, nc, p1[0], p1[1], all_inner, p2[0], p2[1], all_inner, max_exp=600000, hist=hist)
        chosen = spath if spath is not None else rpath
        routed_paths[pid] = chosen
        rasterize_pid(pid, chosen, also_board=False)
        if len(routed_paths) > len(best_routed):
            best_routed = dict(routed_paths)
            best_pending = list(pending)
        if steps % 25 == 0 or not pending:
            print(f"[wing_router] Step {steps}: Routed {len(routed_paths)}/{len(items)}, best={len(best_routed)}, pending={len(pending)} (ripped {len(blockers)} for {net_name})", flush=True)

    # Commit the BEST routing solution onto the actual KiCad board!
    grid = array('i', base_grid)
    via_blk = array('i', base_via_blk)
    existing_vias = list(base_existing_vias)
    for pid, rpath in best_routed.items():
        net_name, p1, p2, net, nc = items[pid]
        commit_path(b, grid, via_blk, existing_vias, net, rpath, p1[0], p1[1], p2[0], p2[1])

    failed = []
    for pid in best_pending:
        net_name, p1, p2, net, nc = items[pid]
        failed.append((net_name, p1, p2, "no_path"))
    print(f"[wing_router] Final committed: Routed {len(best_routed)}/{len(items)}, failed={len(failed)}", flush=True)
    return failed

def micro_escape_bcu(b, box, pads_to_escape, via_zones):
    """0.10 mm fine-grid A* on B.Cu inside a local box (x0, y0, x1, y1) to route each
    (tag, net_name, (px, py)) out to a DRC-clean via inside via_zones [(zx0, zy0, zx1, zy1), ...].
    Returns dict {tag: (pts_list, via_xy)}."""
    MRES = 0.10
    bx0, by0, bx1, by1 = box
    mx = int(round((bx1 - bx0) / MRES)) + 1
    my = int(round((by1 - by0) / MRES)) + 1
    obs = array('i', [0]) * (mx * my)
    vblk = array('i', [0]) * (mx * my)

    def mxi(x): return max(0, min(mx - 1, int(round((x - bx0) / MRES))))
    def myi(y): return max(0, min(my - 1, int(round((y - by0) / MRES))))

    def m_rect(arr, x1, y1, x2, y2, pad, nc):
        ix0, ix1 = mxi(min(x1, x2) - pad), mxi(max(x1, x2) + pad)
        iy0, iy1 = myi(min(y1, y2) - pad), myi(max(y1, y2) + pad)
        for y in range(iy0, iy1 + 1):
            r = y * mx
            for x in range(ix0, ix1 + 1):
                cur = arr[r + x]
                if cur == 0: arr[r + x] = nc
                elif cur != nc: arr[r + x] = -1

    def m_disc(arr, cx, cy, rad, nc):
        rr = int(math.ceil(rad / MRES))
        ix, iy = mxi(cx), myi(cy)
        r2 = (rad / MRES) ** 2
        for y in range(max(0, iy - rr), min(my - 1, iy + rr) + 1):
            dy2 = (y - iy) ** 2
            r = y * mx
            for x in range(max(0, ix - rr), min(mx - 1, ix + rr) + 1):
                if (x - ix) ** 2 + dy2 <= r2:
                    cur = arr[r + x]
                    if cur == 0: arr[r + x] = nc
                    elif cur != nc: arr[r + x] = -1

    half_trk = TRK_W / 2.0 + 0.165
    v_clr = max(VIA_D / 2.0 + 0.17, VIA_DRILL / 2.0 + HOLE_CLR)

    for t in b.GetTracks():
        nc = t.GetNetCode() or -1
        if isinstance(t, pcbnew.PCB_VIA):
            x, y = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
            if bx0 - 2 <= x <= bx1 + 2 and by0 - 2 <= y <= by1 + 2:
                d = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))
                m_disc(obs, x, y, d / 2.0 + half_trk, nc)
                m_disc(vblk, x, y, d / 2.0 + v_clr, nc)
        else:
            x1, y1 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            x2, y2 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            if max(x1, x2) < bx0 - 2 or min(x1, x2) > bx1 + 2 or max(y1, y2) < by0 - 2 or min(y1, y2) > by1 + 2:
                continue
            w = pcbnew.ToMM(t.GetWidth())
            if t.GetLayer() == pcbnew.B_Cu:
                m_rect(obs, x1, y1, x2, y2, w / 2.0 + half_trk, nc)
            m_rect(vblk, x1, y1, x2, y2, w / 2.0 + v_clr, nc)

    for fp in b.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            x1, y1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
            x2, y2 = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
            if x2 < bx0 - 2 or x1 > bx1 + 2 or y2 < by0 - 2 or y1 > by1 + 2:
                continue
            nc = pad.GetNetCode() or -1
            if pad.IsOnLayer(pcbnew.B_Cu):
                m_rect(obs, x1, y1, x2, y2, half_trk, nc)
            m_rect(vblk, x1, y1, x2, y2, v_clr + 0.04, nc)

    in_zone = bytearray(mx * my)
    for zx0, zy0, zx1, zy1 in via_zones:
        for y in range(myi(zy0), myi(zy1) + 1):
            r = y * mx
            for x in range(mxi(zx0), mxi(zx1) + 1):
                in_zone[r + x] = 1

    results = {}
    for tag, net_name, (px, py) in pads_to_escape:
        net = b.FindNet(net_name)
        nc = net.GetNetCode()
        sx, sy = mxi(px), myi(py)
        pq = [(0, sx, sy)]
        dist = {sy * mx + sx: 0}
        par = {}
        goal = None
        while pq:
            g, x, y = heapq.heappop(pq)
            st = y * mx + x
            if g > dist.get(st, 10**9):
                continue
            if in_zone[st] and (vblk[st] == 0):
                goal = st
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if nx < 1 or nx >= mx - 1 or ny < 1 or ny >= my - 1:
                    continue
                nst = ny * mx + nx
                v = obs[nst]
                if v != 0 and v != nc:
                    if abs(nx - sx) > 7 or abs(ny - sy) > 7:
                        continue
                ng = g + 1
                if ng < dist.get(nst, 10**9):
                    dist[nst] = ng
                    par[nst] = st
                    heapq.heappush(pq, (ng, nx, ny))
        if goal is None:
            print(f"[micro_escape] FAILED {tag} ({net_name}) at ({px:.2f},{py:.2f})")
            continue
        path = []
        cur = goal
        while cur is not None:
            y = cur // mx
            x = cur - y * mx
            path.append((bx0 + x * MRES, by0 + y * MRES))
            cur = par.get(cur)
        path.reverse()
        path[0] = (px, py)
        comp = [path[0]]
        for k in range(1, len(path) - 1):
            a, c, d = comp[-1], path[k], path[k + 1]
            if not ((abs(a[0] - c[0]) < 1e-4 and abs(c[0] - d[0]) < 1e-4) or (abs(a[1] - c[1]) < 1e-4 and abs(c[1] - d[1]) < 1e-4)):
                comp.append(c)
        comp.append(path[-1])
        vxy = comp[-1]
        for a, c in zip(comp, comp[1:]):
            m_rect(obs, a[0], a[1], c[0], c[1], half_trk, nc)
            m_rect(vblk, a[0], a[1], c[0], c[1], TRK_W / 2.0 + v_clr, nc)
        m_disc(obs, vxy[0], vxy[1], VIA_D / 2.0 + half_trk, nc)
        m_disc(vblk, vxy[0], vxy[1], VIA_D + 0.18, nc)
        results[tag] = (comp, vxy)
    return results
