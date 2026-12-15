# Rebuild the east-edge In2 bundle (22 nets) at even pitch round MH904 at (260,110).
import pcbnew,sys,math
M=pcbnew.ToMM;F=pcbnew.FromMM
src,dst=sys.argv[1],sys.argv[2]
b=pcbnew.LoadBoard(src)
L2=b.GetLayerID("In2.Cu.PWR"); BC=pcbnew.B_Cu
def V(x,y): return pcbnew.VECTOR2I(F(x),F(y))
W=0.15
# west group: lanes 253.3+0.5k ; north c0=-192.29 step -0.778 ; south c' 385.9 step 0.636
west=["/SW2_FLT_L","/SW1_FLT_L","/SW1_SNS","/NTC_SW1","/SW2_SNS","/NTC_SW3","/SW3_SNS","/SPI3_SWITCH3_SCK","/SW3_FLT_L","/SPI5_SWITCH2_MISO"]
east=[("/SPI4_SWITCH1_CS_L",-201.934),("/SPI5_SWITCH2_MOSI",-202.712),("/SPI4_SWITCH1_MOSI",-203.49),("/SPI5_SWITCH2_SCK",-204.267),
      ("/SPI4_SWITCH1_MISO",-205.045),("/SPI4_SWITCH1_SCK",-205.823),("/SW_LHI",-206.601),("/SPI3_SWITCH3_MISO",-207.379),
      ("/NTC_SW2",-208.157),("/SPI3_SWITCH3_MOSI",-208.934),("/SPI5_SWITCH2_CS_L",-209.712),("/SPI3_SWITCH3_CS_L",-210.49)]
spec={}
for k,n in enumerate(west):
    spec[n]=dict(lane=round(253.3+0.5*k,3),c=-192.29-0.778*k)
for i,(n,c) in enumerate(east):
    spec[n]=dict(lane=round(262.4+0.55*i,3),c=c)
for k,n in enumerate(west[:4]): spec[n]["cs"]=385.9+0.636*k
jog={"/SW2_SNS":(137.8,260.75,394.781),"/NTC_SW3":(138.578,261.3,None),"/SPI5_SWITCH2_MISO":(139.356,261.85,396.053)}
vias={"/SW3_SNS":(256.68,114.5,256.3,114.5),"/SPI3_SWITCH3_SCK":(257.23,105.78,256.8,105.78),"/SW3_FLT_L":(257.17,116.13,257.3,116.2),
      "/SPI3_SWITCH3_MISO":(265.97,104.17,266.25,104.17),"/SPI3_SWITCH3_MOSI":(267.35,102.32,267.35,102.32),"/SPI3_SWITCH3_CS_L":(267.97,105.24,268.45,105.24),"/SW_LHI":(266.21,117.6,265.7,117.6)}
nets=set(spec)
trk=[t for t in b.GetTracks()]
RM=[];N={};S={}
for t in trk:
    if t.GetClass()=="PCB_VIA" and t.GetNetname()=="GND":
        p=(round(M(t.GetPosition().x),2),round(M(t.GetPosition().y),2))
        if p in ((266.37,59.34),(266.38,103.44),(257.23,106.46),(261.88,133.65)): RM.append(t); print("deleted GND via",p)
    n=t.GetNetname()
    if n not in nets or t.GetClass()=="PCB_VIA" or t.GetLayer()!=L2: continue
    s,e=(M(t.GetStart().x),M(t.GetStart().y)),(M(t.GetEnd().x),M(t.GetEnd().y))
    if not(47<s[1]<139.5 and 47<e[1]<139.5): continue
    if max(s[0],e[0])<252: continue
    w,ea=(s,e) if s[0]<e[0] else (e,s)
    if w[0]<252:
        assert abs(w[1]-ea[1])<1e-3, (n,s,e)
        if w[1]<70: N[n]=w
        else: S[n]=(w,ea)
    RM.append(t)
for n in nets:
    assert n in N,("no N",n)
print("removed",len(RM),"In2 segments")
for t in RM: b.Remove(t)
net=lambda n:b.FindNet(n)
def seg(p,q,n,layer=L2,w=W):
    if math.dist(p,q)<1e-4: return
    t=pcbnew.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetLayer(layer); t.SetWidth(F(w)); t.SetNet(net(n)); b.Add(t)
total={}
for n,sp in spec.items():
    lane,c=sp["lane"],sp["c"]; yh=N[n][1]
    pts=[N[n],(round(yh-c,3),yh),(lane,round(lane+c,3))]
    if n in vias and n!="/SW_LHI":
        ox,oy,nx,ny=vias[n]; pts.append((nx,ny))
    else:
        if n in jog:
            kj,l2,cs=jog[n]
            pts+= [(lane,round(lane-kj,3)),(l2,round(l2-kj,3))]; lane=l2
        else: cs=sp.get("cs")
        (wx,ys),ea=S[n]
        if cs is None: cs=ea[0]+ys   # keep the existing south corner
        pts+=[(lane,round(cs-lane,3)),(round(cs-ys,3),ys),(wx,ys)]
    for p,q in zip(pts,pts[1:]): seg(p,q,n)
    total[n]=pts
# vias and their B.Cu ends
for n,(ox,oy,nx,ny) in vias.items():
    for t in b.GetTracks():
        if t.GetNetname()!=n: continue
        if t.GetClass()=="PCB_VIA":
            if abs(M(t.GetPosition().x)-ox)<0.02 and abs(M(t.GetPosition().y)-oy)<0.02: t.SetPosition(V(nx,ny))
        elif t.GetLayer()==BC:
            for get,set_ in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
                p=get()
                if abs(M(p.x)-ox)<0.02 and abs(M(p.y)-oy)<0.02: set_(V(nx,ny))
# SW3_FLT: the short B.Cu dogleg from the old via now has both ends... tidy: segment ending at (257.1,116.2)
for t in list(b.GetTracks()):
    if t.GetNetname()=="/SW3_FLT_L" and t.GetLayer()==BC and t.GetClass()!="PCB_VIA":
        s,e=(M(t.GetStart().x),M(t.GetStart().y)),(M(t.GetEnd().x),M(t.GetEnd().y))
        if {tuple(map(lambda v:round(v,2),s)),tuple(map(lambda v:round(v,2),e))}=={(257.3,116.2),(257.1,116.2)}: b.Remove(t)
for t in b.GetTracks():
    if t.GetNetname()=="/SW3_FLT_L" and t.GetLayer()==BC and t.GetClass()!="PCB_VIA":
        for get,set_ in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
            p=get()
            if abs(M(p.x)-257.1)<0.01 and abs(M(p.y)-116.2)<0.01: set_(V(257.3,116.2))
import json; json.dump(total,open("paths.json","w"),indent=0)
b.Save(dst)
print("saved",dst)
