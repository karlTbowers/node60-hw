import sys,math
src,dst=sys.argv[1],sys.argv[2]
sys.argv=['x',src];exec(open('gndchk.py').read().split('if __name__')[0])
def search(cx,cy,rmin,rmax,ref=None):
    ref=ref or (cx,cy); best=None
    s=0.05
    for i in range(-int(rmax/s),int(rmax/s)+1):
        for j in range(-int(rmax/s),int(rmax/s)+1):
            x,y=round(cx+i*s,3),round(cy+j*s,3)
            d=math.hypot(x-ref[0],y-ref[1])
            if d<rmin or math.hypot(x-cx,y-cy)>rmax: continue
            if best and d>=best[0]: continue
            if not bad(x,y,0.225,0.125,"GND"): best=(d,x,y)
    return best
ops=[]
# move the stitching via that SW2_FLT now touches
r=search(252.91,69.09,0,1.0); print("move (252.91,69.09) ->",r); ops.append(("move",(252.91,69.09),r[1:]))
r=search(261.88,133.65,0,1.2); print('relocate (261.88,133.65) ->',r); ops.append(('add',None,r[1:])) if r else None
for sv in [(266.25,104.17),(256.8,105.78)]:
    r=search(sv[0],sv[1],0.6,1.3); print("return for",sv,"->",r); ops.append(("add",None,r[1:]))
import pcbnew
B=pcbnew.LoadBoard(src)
for op,old,new in ops:
    if op=="move":
        for t in B.GetTracks():
            if t.GetClass()=="PCB_VIA" and abs(M(t.GetPosition().x)-old[0])<0.01 and abs(M(t.GetPosition().y)-old[1])<0.01: t.SetPosition(pcbnew.VECTOR2I(F(new[0]),F(new[1])))
    else:
        v=pcbnew.PCB_VIA(B); v.SetPosition(pcbnew.VECTOR2I(F(new[0]),F(new[1]))); v.SetWidth(F(0.45)); v.SetDrill(F(0.25)); v.SetNet(B.FindNet("GND")); v.SetViaType(pcbnew.VIATYPE_THROUGH); B.Add(v)
B.Save(dst)
