"""Compare two aligned CAD plots without opening or changing a DWG."""

import argparse
import json
from pathlib import Path


def lines(page):
    grouped = {}
    for x0, y0, _, _, word, block, line, _ in page.get_text("words"):
        grouped.setdefault((block, line), []).append((x0, y0, word))
    result = []
    for words in grouped.values():
        words.sort()
        result.append({"x": round(words[0][0], 2), "y": round(min(w[1] for w in words), 2),
                       "text": " ".join(w[2] for w in words)})
    return result


def text_diff(before, after, tolerance):
    available = set(range(len(after)))
    changed, removed = [], []
    for a in before:
        candidates = []
        for index in available:
            b = after[index]
            distance = (a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2
            if distance <= tolerance ** 2:
                candidates.append((a["text"] != b["text"], distance, index))
        if not candidates:
            removed.append(a)
            continue
        different, _, index = min(candidates)
        available.remove(index)
        if different:
            changed.append({"before": a, "after": after[index]})
    return {"before_lines": len(before), "after_lines": len(after), "changed": changed,
            "removed": removed, "added": [after[i] for i in sorted(available)]}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--before-page", type=int, default=1)
    parser.add_argument("--after-page", type=int, default=1)
    parser.add_argument("--dpi", type=int, default=100)
    parser.add_argument("--tolerance-mm", type=float, default=1.5)
    args = parser.parse_args(argv)
    if not 36 <= args.dpi <= 200 or not 0 <= args.tolerance_mm <= 20:
        parser.error("Use 36–200 dpi and 0–20 mm tolerance")
    try:
        import pymupdf as pdf
    except ImportError:
        parser.error('Optional PDF dependency missing. Run: python -m pip install "PyMuPDF>=1.24,<2"')
    with pdf.open(args.before) as old, pdf.open(args.after) as new:
        if not 1 <= args.before_page <= len(old) or not 1 <= args.after_page <= len(new):
            parser.error("Page numbers must refer to existing pages (starting at 1)")
        a, b = old[args.before_page - 1], new[args.after_page - 1]
        if a.rotation != b.rotation or any(abs(x-y) > 0.1 for x, y in zip(a.rect, b.rect)):
            parser.error("Page size or orientation differs; plot both versions with the same settings")
        if a.rect.width * a.rect.height * (args.dpi / 72)**2 > 24_000_000:
            parser.error("Rendered page is too large; lower --dpi")
        pa, pb = [page.get_pixmap(dpi=args.dpi, colorspace=pdf.csGRAY, alpha=False)
                  for page in (a,b)]
        if (pa.width, pa.height) != (pb.width, pb.height):
            parser.error("Rendered page sizes differ")
        overlay = bytearray(pa.width * pa.height * 3)
        changed_pixels = 0
        for i, (old_gray, new_gray) in enumerate(zip(pa.samples, pb.samples)):
            j = i * 3
            if abs(old_gray - new_gray) <= 12:
                overlay[j:j+3] = bytes((old_gray, old_gray, old_gray))
            else:
                changed_pixels += 1
                overlay[j:j+3] = bytes((new_gray, min(old_gray, new_gray), old_gray))
        report = text_diff(lines(a), lines(b), args.tolerance_mm * 72 / 25.4)
        report.update(before_page=args.before_page, after_page=args.after_page,
                      changed_pixels=changed_pixels, dpi=args.dpi,
                      text_layer_available_on_both=bool(report["before_lines"] and report["after_lines"]))
        args.out.mkdir(parents=True, exist_ok=False)
        pdf.Pixmap(pdf.csRGB, pa.width, pa.height, bytes(overlay), False).save(args.out / "overlay.png")
        (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"overlay": str(args.out / "overlay.png"),
                          "report": str(args.out / "report.json"),
                          "changed_pixels": changed_pixels}, ensure_ascii=False))
    return 0
