import pcbnew,sys
from PIL import Image,ImageDraw
M=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1]); out=sys.argv[2]
X0,Y0,X1,Y1=map(float,sys.argv[3:7]); S=float(sys.argv[7]) if len(sys.argv)>7 else 8
NETS=set(sys.argv[8].split(",")) if len(sys.argv)>8 else None
W,H=int((X1-X0)*S),int((Y1-Y0)*S)
im=Image.new("RGB",(W,H),"white");d=ImageDraw.Draw(im)
def P(x,y):return ((x-X0)*S,(y-Y0)*S)
L2=b.GetLayerID("In2.Cu.PWR") if b.GetLayerID("In2.Cu.PWR")>=0 else b.GetLayerID("In2.Cu")
# In2 zone fills light
for z in b.Zones():
    if z.GetIsRuleArea() or not z.IsOnLayer(L2): continue
    fp=z.GetFilledPolysList(L2)
    col=(225,235,255) if z.GetNetname()=="GND" else (255,225,225)
    for i in range(fp.OutlineCount()):
        o=fp.Outline(i); pts=[P(M(o.CPoint(k).x),M(o.CPoint(k).y)) for k in range(o.PointCount())]
        if len(pts)>2: d.polygon(pts,fill=col)
        for h in range(fp.HoleCount(i)):
            hh=fp.Hole(i,h); pts=[P(M(hh.CPoint(k).x),M(hh.CPoint(k).y)) for k in range(hh.PointCount())]
            if len(pts)>2: d.polygon(pts,fill="white")
pal=[(200,0,0),(0,120,0),(0,0,200),(180,0,180),(0,150,150),(200,120,0),(90,90,90),(120,60,0)]
cmap={}
for t in b.GetTracks():
    if t.GetClass()=="PCB_VIA":
        p=t.GetPosition();r=M(t.GetWidth(pcbnew.F_Cu))/2*S
        x,y=P(M(p.x),M(p.y)); d.ellipse([x-r,y-r,x+r,y+r],outline=(0,0,0) if t.GetNetname()!="GND" else (0,160,255))
    elif t.GetLayer()==L2:
        n=t.GetNetname()
        c=cmap.setdefault(n,pal[len(cmap)%len(pal)]) if (NETS is None or n in NETS) else (190,190,190)
        d.line([P(M(t.GetStart().x),M(t.GetStart().y)),P(M(t.GetEnd().x),M(t.GetEnd().y))],fill=c,width=max(1,int(M(t.GetWidth())*S)))
for f in b.GetFootprints():
    if f.GetReference().startswith("MH"):
        p=f.GetPosition();x,y=P(M(p.x),M(p.y));r=3.7*S;d.ellipse([x-r,y-r,x+r,y+r],outline=(255,0,0),width=2)
    for p in f.Pads():
        if p.IsOnLayer(L2):
            bb=p.GetBoundingBox(); d.rectangle([P(M(bb.GetLeft()),M(bb.GetTop())),P(M(bb.GetRight()),M(bb.GetBottom()))],outline=(120,120,120))
# grid labels
for gx in range(int(X0)//5*5,int(X1)+1,5):
    d.text(P(gx,Y0+0.5),str(gx),fill=(0,0,0)); d.line([P(gx,Y0),P(gx,Y0+1)],fill=(0,0,0))
for gy in range(int(Y0)//5*5,int(Y1)+1,5):
    d.text(P(X0+0.2,gy),str(gy),fill=(0,0,0))
im.save(out)
