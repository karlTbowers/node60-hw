import pcbnew,sys
mm=pcbnew.ToMM
A=pcbnew.LoadBoard(sys.argv[1]); B=pcbnew.LoadBoard(sys.argv[2])
def fills(b):
    d={}
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        for l in z.GetLayerSet().Seq(): d[(z.GetZoneName() or z.GetNetname(), b.GetLayerName(l))]=z.GetFilledPolysList(l).CloneDropTriangulation()
    return d
fa,fb=fills(A),fills(B)
for k in sorted(fa):
    a,b=fa[k],fb[k]
    for name,x,y in (('gained',b,a),('lost',a,b)):
        p=x.CloneDropTriangulation(); p.BooleanSubtract(y)
        ar=p.Area()/1e12
        if ar>0.001:
            for i in range(p.OutlineCount()):
                o=p.Outline(i); bb=o.BBox(); a2=abs(o.Area())/1e12
                if a2>0.0005: print(k, name, f'{a2:.3f} mm2', 'x %.2f..%.2f y %.2f..%.2f'%(mm(bb.GetLeft()),mm(bb.GetRight()),mm(bb.GetTop()),mm(bb.GetBottom())))
