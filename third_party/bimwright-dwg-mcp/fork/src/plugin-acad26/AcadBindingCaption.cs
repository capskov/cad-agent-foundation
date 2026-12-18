using System;

namespace Bimwright.Dwg.Plugin
{
    internal static class AcadBindingCaption
    {
        internal const string Marker = "（智能底座已绑定）";

        internal static string Apply(string title, bool bound)
        {
            int first = title.IndexOf(Marker, StringComparison.Ordinal);
            if (!bound)
                return first < 0 ? title : title.Replace(Marker, "", StringComparison.Ordinal);

            // AutoCAD can append or regenerate its MDI document suffix after our Idle
            // handler. An existing marker anywhere is enough, not just at the end.
            if (first >= 0)
            {
                int rest = first + Marker.Length;
                string tail = title[rest..];
                return !tail.Contains(Marker, StringComparison.Ordinal) ? title :
                    title[..rest] + tail.Replace(Marker, "", StringComparison.Ordinal);
            }

            // Keep the marker with the application name instead of the document suffix.
            int separator = title.IndexOf(" - [", StringComparison.Ordinal);
            return separator < 0 ? title + Marker : title.Insert(separator, Marker);
        }
    }
}
