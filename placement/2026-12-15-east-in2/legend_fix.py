import pcbnew,sys
M=pcbnew.ToMM;F=pcbnew.FromMM
b=pcbnew.LoadBoard(sys.argv[1])
T={"AWAKE":(249.0,48.54),"STATUS":(float(sys.argv[3]),38.9)}
for d in b.GetDrawings():
    if d.GetClass()=="PCB_TEXT" and d.GetText() in T and d.GetLayer()==pcbnew.F_SilkS:
        bb=d.GetBoundingBox(); cx,cy=M(bb.GetCenter().x),M(bb.GetCenter().y)
        tx,ty=T[d.GetText()]; d.Move(pcbnew.VECTOR2I(F(tx-cx),F(ty-cy)))
        print(d.GetText(),"size",M(d.GetTextHeight()),"moved",round(tx-cx,3),round(ty-cy,3),"group",d.GetParentGroup().GetName() if d.GetParentGroup() else None)
b.Save(sys.argv[2])
