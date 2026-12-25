"""Attach the Power.FCStd envelope models to the placed components on Power."""


def model_name(ref, package):
    if ref.startswith(('J','H')):
        return None  # Unpopulated wire lands or locating holes.
    if ref in ('Q502','Q503'):
        return 'CSD19536KCS_formed'
    if ref in ('D503','D504'):
        return 'STPS30100ST_formed'
    if ref in ('R512','R513','R514','R515'):
        return 'R_0805_gate'
    return package


def install(board):
    import pcbnew
    count=0
    for fp in board.GetFootprints():
        name=model_name(fp.GetReference(),str(fp.GetFPID().GetLibItemName()))
        if not name:
            continue
        model=pcbnew.FP_3DMODEL()
        model.m_Filename='${KIPRJMOD}/Shapes/'+name+'.step'
        fp.Models().clear()
        fp.Models().push_back(model)
        count+=1
    assert count==64,count
