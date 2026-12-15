import pcbnew,sys,json,math
M=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1]); P=json.load(open("paths.json"))
def segd(p,a,c):
    ax,ay=a;bx,by=c;px,py=p;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L));return math.hypot(px-ax-t*dx,py-ay-t*dy)
for t in b.GetTracks():
    if t.GetClass()!="PCB_VIA" or t.GetNetname()!="GND": continue
    x,y=M(t.GetPosition().x),M(t.GetPosition().y)
    if x<245: continue
    for n,pts in P.items():
        d=min(segd((x,y),a,c) for a,c in zip(pts,pts[1:]))
        if d<0.45: print("GND via",(x,y),"vs",n,"centre dist",round(d,3))
