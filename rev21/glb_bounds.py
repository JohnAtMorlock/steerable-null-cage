import json, struct, sys
d = open(sys.argv[1],"rb").read()
ln = struct.unpack("<I", d[12:16])[0]
j = json.loads(d[20:20+ln])
nodes = j["nodes"]; meshes = j["meshes"]; acc = j["accessors"]
def mm(n):
    M = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
    if "matrix" in n:
        a = n["matrix"]; M = [[a[c*4+r] for c in range(4)] for r in range(4)]
    else:
        t = n.get("translation",[0,0,0]); s = n.get("scale",[1,1,1])
        x,y,z,w = n.get("rotation",[0,0,0,1])
        R = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],[2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],[2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
        M = [[R[r][c]*s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0,0,0,1]]
    return M
def mul(A,B): return [[sum(A[i][k]*B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def tp(M,p): return [sum(M[i][k]*p[k] for k in range(3)) + M[i][3] for i in range(3)]
res = {}
def walk(i, P, comp):
    n = nodes[i]; M = mul(P, mm(n)); nm = n.get("name","")
    if nm and not nm.startswith("=>") and nm not in ("",):
        comp = nm
    boxes = res.setdefault(comp, []) if comp else None
    if "mesh" in n and comp:
        for pr in meshes[n["mesh"]]["primitives"]:
            a = acc[pr["attributes"]["POSITION"]]
            for X in (a["min"][0], a["max"][0]):
                for Y in (a["min"][1], a["max"][1]):
                    for Z in (a["min"][2], a["max"][2]):
                        boxes.append(tp(M, [X,Y,Z]))
    for c in n.get("children", []):
        walk(c, M, comp)
I = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
for r in j["scenes"][j.get("scene",0)]["nodes"]:
    walk(r, I, None)
out = {}
for k, pts in res.items():
    if not pts: continue
    mn = [min(p[a] for p in pts) for a in range(3)]; mx = [max(p[a] for p in pts) for a in range(3)]
    out[k] = (mn, mx)
for k in sys.argv[2:]:
    print(k, [[round(v,2) for v in x] for x in out.get(k, [])])
print("components with geometry:", len(out))
import json as J
J.dump(out, open(sys.argv[1] + ".bounds.json", "w"))
