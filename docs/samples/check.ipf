#pragma rtGlobals=3

// Load current.ibw or current.itx into a fresh experiment, then call
// ShikigorCheck(current). Run on each file separately.
Function ShikigorCheck(w)
    Wave w
    if (DimSize(w,0) != 3 || DimSize(w,1) != 2)
        Abort "Shape mismatch"
    endif
    if (DimOffset(w,0) != -1 || DimDelta(w,0) != 0.25)
        Abort "Scale mismatch"
    endif
    if (cmpstr(WaveUnits(w,0),"s") != 0 || cmpstr(WaveUnits(w,-1),"mA") != 0)
        Abort "Unit mismatch"
    endif
    if (cmpstr(GetDimLabel(w,1,0),"A") != 0 || cmpstr(GetDimLabel(w,1,1),"B") != 0)
        Abort "Label mismatch"
    endif
    Variable i
    for (i=0; i<3; i+=1)
        if (w[i][0] != i+1 || w[i][1] != -(i+1))
            Abort "Sample mismatch"
        endif
    endfor
    Print "shikigor sample OK"
    return 0
End
