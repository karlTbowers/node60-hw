import pcbnew,sys,math
mm=pcbnew.ToMM
for p in sys.argv[1:]:
    b=pcbnew.LoadBoard(p); z=[z for z in b.Zones() if z.GetZoneName()=='PWR_GND_B'][0]; f=z.GetFilledPolysList(pcbnew.B_Cu)
    best=(9e9,None)
    for t in b.GetTracks():
        if t.GetClass()=='PCB_TRACK' and t.GetNetname().endswith(('T1S_PHY_P','T1S_PHY_N')) and t.GetLayer()==pcbnew.B_Cu:
            a,e=t.GetStart(),t.GetEnd(); n=max(2,int(mm((e-a).EuclideanNorm())/0.01))
            for i in range(n+1):
                q=pcbnew.VECTOR2I(int(a.x+(e.x-a.x)*i/n),int(a.y+(e.y-a.y)*i/n))
                d=math.sqrt(f.SquaredDistance(q))-t.GetWidth()/2
                if d<best[0]: best=(d,(round(mm(q.x),2),round(mm(q.y),2)),t.GetNetname().split('/')[-1])
    print(p.split('/')[-1], 'closest GND pour to the PHY pair: %.3f mm at %s on %s'%(mm(best[0]),best[1],best[2]))
