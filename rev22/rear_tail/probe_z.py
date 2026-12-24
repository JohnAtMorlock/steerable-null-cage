
import FreeCAD as App, Part
B="/workspace/weekly-john/hardware/steerable-null-consolidated-8l/"
pcb=Part.read(B+"fab/steerable_null_consolidated_8l.step")
pcb.rotate(App.Vector(0,0,0), App.Vector(0,0,1), 90.0)
pcb.translate(App.Vector(-119.0,0,0))
rows=[]
for sol in pcb.Solids:
    b=sol.BoundBox
    rows.append((round(b.ZMin,2), round(b.ZMax,2), round(b.XMin,1), round(b.XMax,1), round(b.YMin,1), round(b.YMax,1), round(sol.Volume,1)))
# bottom side components Z<0
bot=[r for r in rows if r[0]< -0.01]
print("bottom solids", len(bot))
import collections
# deepest by region
def region(r):
    y0,y1=r[4],r[5]
    if y0>=231.5: return 'tail'
    if y1<=232.5: return 'coil'
    return 'cross'
agg=collections.defaultdict(lambda: [0,-99,-99])
for r in bot:
    g=region(r); agg[g][0]+=1; agg[g][1]=max(agg[g][1], -r[0])
print({k:(v[0], 'max drop', v[1]) for k,v in agg.items()})
# deepest items in coil region
deep=sorted([r for r in bot if region(r)=='coil'], key=lambda r:r[0])[:8]
for r in deep: print(" deep coil", r)
deep=sorted([r for r in bot if region(r)=='tail'], key=lambda r:r[0])[:8]
for r in deep: print(" deep tail", r)
# top side
top=[r for r in rows if r[1]>2.01]
print("top solids", len(top))
for r in sorted(top, key=lambda r:-r[1])[:6]: print(" top", r)
# tail lateral extents of components
tl=[r for r in rows if r[4]>=231.5 and (r[0]<0 or r[1]>2)]
print("tail comp X range", min(r[2] for r in tl), max(r[3] for r in tl), "Y", min(r[4] for r in tl), max(r[5] for r in tl))
