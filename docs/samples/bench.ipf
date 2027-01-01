#pragma rtGlobals=3
Macro Demo()
    Variable/G gain=2
    Make/O/D/N=201 signal,reference
    SetScale/P x,0,0.005,"s",signal,reference
    SetScale d,0,0,"mV",signal,reference
    reference=sin(2*pi*3*x)
    signal=gain*reference*exp(-2*x)
    Display/N=Response signal,reference
    Label left "Voltage (mV)"
    Label bottom "Time (s)"
    ModifyGraph rgb(signal)=(0,36000,35000),lsize(signal)=2
    ModifyGraph rgb(reference)=(61000,27000,10000)
    Legend
    Edit/N=Readings signal,reference
    NewPanel/N=Controls /W=(40,50,390,190) as "Acquisition"
    Button boost,pos={16,20},size={142,32},title="Gain +1",proc=Boost
    Button reset,pos={174,20},size={142,32},title="Reset",proc=ResetGain
    DrawText 16,88,"Adjust gain to update both windows."
    Print "Gain",gain
EndMacro

Function Boost(ctrlName) : ButtonControl
    String ctrlName
    NVAR gain
    gain+=1
    Recompute()
End

Function ResetGain(ctrlName) : ButtonControl
    String ctrlName
    NVAR gain
    gain=2
    Recompute()
End

Function Recompute()
    NVAR gain
    Wave signal,reference
    signal=gain*reference*exp(-2*x)
    Print "Gain",gain
End
