using System;
using Bimwright.Dwg.Plugin;

const string app="Autodesk AutoCAD 2026", doc=" - [work.dwg]", other=" - [other.dwg]";
string marker=AcadBindingCaption.Marker;
void Assert(string label, string actual, string want)
{
    if (actual!=want) throw new InvalidOperationException(label+": "+actual);
}
Assert("bound", AcadBindingCaption.Apply(app+doc,true), app+marker+doc);
Assert("Autodesk appended document suffix", AcadBindingCaption.Apply(app+doc+marker+other,true), app+doc+marker+other);
Assert("existing duplicate markers", AcadBindingCaption.Apply(app+marker+doc+marker,true), app+marker+doc);
Assert("unbind", AcadBindingCaption.Apply(app+marker+doc+marker,false), app+doc);
Assert("unbound", AcadBindingCaption.Apply(app+doc,false), app+doc);
Console.WriteLine("5 caption assertions passed");
