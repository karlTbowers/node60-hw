import pcbnew,sys,math
M=pcbnew.ToMM;F=pcbnew.FromMM
b=pcbnew.LoadBoard(sys.argv[1])
mhs=[(f.GetReference(),M(f.GetPosition().x),M(f.GetPosition().y)) for f in b.GetFootprints() if f.GetReference().startswith("MH")]
for ref,x,y in mhs:
    c=pcbnew.VECTOR2I(F(x),F(y)); hits=[]
    for t in b.GetTracks():
        lays=[pcbnew.F_Cu,pcbnew.B_Cu] if t.GetClass()=="PCB_VIA" else ([t.GetLayer()] if t.GetLayer() in (pcbnew.F_Cu,pcbnew.B_Cu) else [])
        for l in lays:
            if t.GetEffectiveShape(l).Collide(c,F(3.7)): hits.append((t.GetClass(),t.GetNetname(),round(M(t.GetPosition().x),2),round(M(t.GetPosition().y),2))); break
    for f in b.GetFootprints():
        if f.GetReference()==ref: continue
        for p in f.Pads():
            for l in (pcbnew.F_Cu,pcbnew.B_Cu):
                if p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(c,F(3.7)): hits.append(("pad",f.GetReference(),p.GetNumber())); break
        cy=f.GetCourtyard(pcbnew.B_CrtYd if f.GetLayer()==pcbnew.B_Cu else pcbnew.F_CrtYd)
        if cy.OutlineCount() and cy.Collide(c,F(3.7)): hits.append(("courtyard",f.GetReference()))
    # inner layers: anything within 0.5 of the hole wall
    for t in b.GetTracks():
        if t.GetClass()!="PCB_VIA" and t.GetLayer() not in (pcbnew.F_Cu,pcbnew.B_Cu) and t.GetEffectiveShape().Collide(c,F(2.1)): hits.append(("inner",t.GetNetname()))
    print(ref,(x,y),hits or "clear")
