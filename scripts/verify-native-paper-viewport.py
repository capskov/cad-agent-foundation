
"""Create two floating viewports through the signed complete AutoCAD runtime.

The fixture is synthetic. Test runner uses fresh workspaces; it never replays a
write, forces a fence, changes security settings or operates on project drawings.
Fixture preparation requires ezdxf; optional PDF proof uses PyMuPDF.
"""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser()
p.add_argument("--package", type=Path, required=True)
p.add_argument("--root", type=Path, required=True)
p.add_argument("--cad", type=Path,
               default=Path("C:/Program Files/Autodesk/AutoCAD 2026"))
a = p.parse_args()
root = a.root.resolve()
root.mkdir(parents=True, exist_ok=False)
client = a.package.resolve() / "client"
sys.path.insert(0, str(client))
f = importlib.import_module("foundation")
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
layout_name = "Paper-A3"
layer_name = "CAF-Paper-Nonplot"


def dump(name, value):
    (root / (name + ".json")).write_text(
        json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def cli(work, action, *args):
    run = subprocess.run(
        [sys.executable, str(client / "foundation.py"), action,
         "--workspace", str(work), *map(str, args)], capture_output=True,
        env=env, text=True, encoding="utf-8", timeout=125)
    if run.returncode:
        raise RuntimeError(f"{action} failed: {run.stderr}")
    response = json.loads(run.stdout)
    dump(work.name + "-" + action, response)
    return response


def fixture():
    import ezdxf
    doc = ezdxf.new("R2018", units=4)
    doc.layers.new(layer_name, dxfattribs={"plot": 0})
    doc.layers.new("CAF-Plottable")
    page = doc.layouts.get("Layout1")
    doc.layouts.rename("Layout1", layout_name)
    page.page_setup(size=(420, 297), margins=(0, 0, 0, 0))
    page.add_viewport(center=(390, 250), size=(25, 25), view_center_point=(5000, 5000),
                      view_height=250, dxfattribs={"layer": layer_name})
    page.add_lwpolyline([(6, 6), (414, 6), (414, 291), (6, 291)], close=True)
    doc.layouts.set_active_layout(layout_name)
    model = doc.modelspace()
    model.add_circle((1000, 2000), 100, dxfattribs={"color": 1})
    model.add_circle((9000, 8000), 150, dxfattribs={"color": 5})
    dxf = root / "fixture.dxf"
    dwg = root / "fixture.dwg"
    doc.saveas(dxf)
    scr = root / "seed.scr"
    scr.write_text('(setvar "FILEDIA" 0)\n'
                   f'(setvar "CTAB" "{layout_name}")\n'
                   f'(command-s "_.SAVEAS" "2018" "{dwg.as_posix()}")\n(princ)\n',
                   encoding="ascii", newline="\r\n")
    conversion = subprocess.run(
        [str(a.cad / "accoreconsole.exe"), "/i", str(dxf), "/s", str(scr)],
        capture_output=True, timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)
    (root / "fixture-core.log").write_bytes(conversion.stdout + conversion.stderr)
    assert dwg.is_file() and dwg.stat().st_size > 1000, "synthetic fixture conversion failed"
    return dwg


def setup(work, source, *, write):
    cli(work, "install", "--cad", a.cad)
    return cli(work, "start", "--source", source, *(("--write",) if write else ()))


def step(i, digest, **override):
    row = dict(id=f"vp{i+1}", op="create_paper_viewport", paper_layout=layout_name,
               expected_layout_sha256=digest, layer=layer_name, width_paper=150,
               height_paper=85, view_height=(850, 1700)[i], locked=(True, False)[i],
               center_paper=[110 + i * 200, 160], view_center=([1000, 2000], [9000, 8000])[i])
    return dict(row, **override)


def apply(g, name, rows, *, success=True):
    plan = dict(schema="foundation-drawing-plan-v1", source_role="test",
                units="raw_drawing_units", expected_insunits=4, steps=rows)
    result = g.apply(plan, "viewport-acceptance-" + name)
    dump(name, result)
    assert result.get("write_fence_released") is True, result.get("outcome_summary")
    job = result.get("job", {})
    if success:
        assert result.get("verification") == "passed", (result.get("outcome_summary"),
                                                          job.get("error_message"))
    else:
        assert result.get("effects") == "none", result.get("outcome_summary")
    payload = job.get("result_json") or result.get("result_json")
    return json.loads(payload) if payload else {}


source = fixture()
source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
work = root / "gui"
running = setup(work, source, write=True)
with f.lease(work), f.Gateway(work) as g:
    binding = g.bound["document_info"]
    catalog = binding["foundation_catalog"]
    dump("binding", g.bound)
    assert "create_paper_viewport" in catalog["plan_operations"]
    assert binding["current_layout"] == layout_name, binding["current_layout"]
    digest = catalog["layout_digests"][layout_name]
    old = catalog["paper_entity_catalog"][layout_name]
    before = catalog["paper_viewports"]
    assert len(before) >= 1 and old["complete"]
    copy = apply(g, "reject-plot-layer-atomic", [
        step(0, digest), step(1, digest, layer="CAF-Plottable")], success=False)
    assert not copy.get("commit_returned")
    stale = apply(g, "reject-stale-layout", [step(0, "0" * 64)], success=False)
    assert not stale.get("commit_returned")
    mk = apply(g, "create", [step(i, digest) for i in range(2)])
    hs = [mk["objects"][f"vp{i+1}"]["entity"] for i in range(2)]
    assert len(set(hs)) == 2
    assert mk["model_handles_after"] == mk["model_handles_before"]
    after = mk["symbols_after"]["paper_viewports"]
    for h, v in before.items():
        assert after[h] == v, (after[h], v)
    for i, h in enumerate(hs):
        expected = step(i, digest)
        record = after[h]
        for k in ("view_center", "view_height", "width_paper", "height_paper", "locked"):
            assert record[k] == expected[k], (k, record[k], expected[k])
        assert abs(record["custom_scale"] - (0.1, 0.05)[i]) < 1e-10
        assert record["center_paper"] == [*expected["center_paper"], 0]
    plot = apply(g, "plot", [dict(
        id="plot", op="plot_pdf", layout=layout_name, expected_sha256=digest,
        file_name="two_viewports.pdf",
        window_settings=dict(device="DWG To PDF.pc3",
                             media="ISO_full_bleed_A3_(420.00_x_297.00_MM)",
                             plot_style="acad.ctb", rotation=0, min=[0, 0],
                             max=[420, 297], scale_numerator=1, scale_denominator=1,
                             center=True))])
    slots = {h: after[h] for h in hs}
    work_dwg = Path(running["drawing"])
    matches = sorted(work_dwg.parent.rglob("two_viewports.pdf"))
    assert len(matches) == 1 and matches[0].read_bytes().startswith(b"%PDF")
    pdf = matches[0]
    try:
        import pymupdf
    except ImportError:
        pdf_verified = False
    else:
        with pymupdf.open(pdf) as document:
            assert len(document) == 1
            page = document[0]
            colors = [x["color"] for x in page.get_drawings() if x["color"]]
            assert any(r > .8 and max(g,b) < .2 for r,g,b in colors), colors
            assert any(b > .8 and max(r,g) < .2 for r,g,b in colors), colors
        pdf_verified = True

cli(work, "save", "--handles", ",".join(hs))
assert cli(work, "stop")["stopped"]
assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
fresh = root / "reopen"
setup(fresh, work_dwg, write=False)
with f.lease(fresh), f.Gateway(fresh) as g:
    catalog = g.bound["document_info"]["foundation_catalog"]
    for h, record in slots.items():
        assert catalog["paper_viewports"][h] == record, (h, catalog["paper_viewports"][h], record)
assert cli(fresh, "stop")["stopped"]
dump("summary", dict(passed=True, handles=hs, scales=[0.1, 0.05], guarded_layout=True,
                     plottable_layer_rejected_atomically=True, verified_pdf=str(pdf),
                     pdf_contents_verified=pdf_verified, independently_reopened=True,
                     source_unchanged=True))
print("Signed native GUI viewport apply, guarded failures, PDF and independent saved-DWG readback passed.",
      flush=True)
