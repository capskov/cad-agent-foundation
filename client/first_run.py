"""Prove the detached AutoLISP workflow on a stock template."""

import argparse
import os
from pathlib import Path
import shutil
import tempfile

import lisp_job


def main(argv, default_cad):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cad", type=Path, default=Path(default_cad))
    parser.add_argument("--template", type=Path)
    parser.add_argument("--workspace", type=Path, default=Path(tempfile.gettempdir()))
    args = parser.parse_args(argv)
    engine = args.cad / "accoreconsole.exe"
    if not engine.is_file():
        parser.error(f"Core Console not found at {engine}; pass --cad with the installed AutoCAD folder")
    template = args.template
    if template is None:
        local = Path(os.environ["LOCALAPPDATA"]) / "Autodesk" / args.cad.name
        candidates = sorted(local.glob("*/**/Template/acadiso.dwt"))
        if not candidates:
            parser.error("Stock acadiso.dwt not found; pass --template with its full path")
        template = candidates[0]
    template = template.resolve(strict=True)
    if template.suffix.lower() != ".dwt":
        parser.error("--template must be a DWT")
    workspace = args.workspace.resolve()
    if not str(workspace).isascii():
        parser.error("Choose an ASCII --workspace path")
    workspace.mkdir(parents=True, exist_ok=True)
    sample = Path(tempfile.mkdtemp(prefix="foundation-first-run-", dir=workspace))
    source = sample / "sample.dwg"
    script = sample / "draw-line.lsp"
    shutil.copyfile(template, source)
    script.write_text(
        "(entmake '((0 . \"LINE\") (10 0.0 0.0 0.0) (11 50.0 0.0 0.0)))\n",
        encoding="ascii",
    )
    return lisp_job.main(
        ["run-lisp", "--workspace", str(sample), "--source", str(source),
         "--lisp-file", str(script), "--request-id", "first-line",
         "--expect", "LINE=1", "--source-sha256", lisp_job.digest(template), "--trust-lisp"],
        str(args.cad),
    )
