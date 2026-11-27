"""Run reviewed AutoLISP on a detached DWG copy using AutoCAD Core Console."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time
import uuid


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lisp_string(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def inline_forms(source):
    """Remove line comments and collapse line endings for a single SCR command."""
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    output = []
    in_string = escaped = comment = False
    depth = 0
    for char in source:
        if comment:
            if char == "\n":
                comment = False
                output.append(" ")
        elif in_string:
            if char == "\n":
                raise ValueError("Use escaped newlines inside AutoLISP strings")
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == ";":
            comment = True
        elif char == "\n":
            output.append(" ")
        else:
            output.append(char)
            in_string = char == '"'
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth < 0:
                    raise ValueError("Unexpected closing parenthesis in AutoLISP")
    if in_string or not "".join(output).strip():
        raise ValueError("Empty source or unterminated AutoLISP string")
    if depth:
        raise ValueError("Unclosed parenthesis in AutoLISP")
    return "".join(output)


def cad_script(drawing, marker, checks, forms=None):
    def emit(event, expression='""'):
        return f'(princ (strcat "\\n{marker} {event} " {expression} "\\n"))'

    def snapshot(event):
        fields = ['(itoa (getvar "DBMOD"))']
        for kind in ["*", *checks]:
            query = '(ssget "_X")' if kind == "*" else f'(ssget "_X" \'((0 . "{kind}")))'
            fields.append(f'(itoa (if (setq fj:ss {query}) (sslength fj:ss) 0))')
        return emit(event, '(strcat ' + ' " " '.join(fields) + ')')

    identity = f'(= (strcase (strcat (getvar "DWGPREFIX") (getvar "DWGNAME"))) (strcase {lisp_string(str(drawing))}))'
    if forms is None:
        work = snapshot("disk") + emit("done")
    else:
        work = (
            snapshot("before")
            + f"(setq fj:result (vl-catch-all-apply '(lambda () {forms}) nil))"
            + f'(if {identity} (progn {snapshot("after")}'
            + f'(if (vl-catch-all-error-p fj:result) {emit("lisp_error", "(vl-catch-all-error-message fj:result)")}'
            + f' (progn (command-s "_.QSAVE") (if (= 0 (getvar "DBMOD")) {emit("saved")} {emit("save_not_clean")}))))'
            + f' {emit("identity_changed")})'
            + emit("done")
        )
    return f'(progn (if {identity} (progn {work}) {emit("identity_mismatch")}) (princ))\r\n'


def run_console(exe, drawing, job, name, script, marker, timeout, readonly=False):
    scr = job / (name + ".scr")
    log = job / (name + ".log")
    scr.write_bytes(script.encode("cp936"))
    command = [str(exe), "/i", str(drawing), "/s", str(scr)]
    if readonly:
        command.append("/readonly")
    with log.open("wb") as output:
        process = subprocess.Popen(
            command, cwd=job, stdin=subprocess.DEVNULL, stdout=output,
            stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
    # Console text can mix narrow and wide output. Events use ASCII only.
    raw = log.read_bytes().replace(b"\x00", b"")
    events = {}
    for line in raw.decode("cp936", errors="replace").splitlines():
        if line.startswith(marker + " "):
            event, _, value = line[len(marker) + 1:].partition(" ")
            events[event] = value.strip()
    return {"pid": process.pid, "exit_code": process.returncode,
            "timed_out": timed_out, "events": events}


def snapshot(value, checks):
    numbers = [int(item) for item in value.split()]
    if len(numbers) != len(checks) + 2:
        raise ValueError("Unexpected Core Console snapshot")
    return {"dbmod": numbers[0], "entity_count": numbers[1],
            "counts": dict(zip(checks, numbers[2:]))}


def execute(args):
    source = args.source.resolve(strict=True)
    script = args.lisp_file.resolve(strict=True)
    workspace = args.workspace.resolve()
    if source.suffix.lower() != ".dwg" or not source.is_file() or script.suffix.lower() != ".lsp":
        raise ValueError("Expected an existing saved DWG and a .lsp file")
    if any((parent / "session.json").exists() for parent in source.parents):
        raise ValueError("Managed work DWG: reconcile its original requests and export a saved copy first")
    if "lisp-jobs" in {part.lower() for part in source.parts}:
        prior = json.loads((source.parent / "receipt.json").read_text(encoding="utf-8"))
        if prior.get("status") != "verified" or prior.get("output") != str(source):
            raise ValueError("Only a verified previous LISP job output may be reused")
        if prior.get("working_copy_sha256") != digest(source):
            raise ValueError("Previous LISP job output changed on disk")
    if any(source.with_suffix(suffix).exists() for suffix in (".dwl", ".dwl2")):
        raise ValueError("Source has an AutoCAD lock file; use a closed saved copy")
    if any((parent / "session.json").exists() for parent in (workspace, *workspace.parents)):
        raise ValueError("Use a separate workspace for detached LISP jobs")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.request_id):
        raise ValueError("Request ID must be 1–64 ASCII letters, digits, underscores or hyphens")
    if not 1 <= args.timeout <= 600:
        raise ValueError("Timeout must be 1–600 seconds")
    checks = {}
    for item in args.expect:
        kind, value = item.upper().split("=", 1)
        if not re.fullmatch(r"[A-Z0-9_]{1,32}", kind) or not value.isdecimal():
            raise ValueError("Expected TYPE=count, for example LINE=1")
        if kind in checks:
            raise ValueError(f"Duplicate entity type: {kind}")
        checks[kind] = int(value)
    if len(checks) > 12:
        raise ValueError("At most 12 entity-type counts per request")
    exe = (Path(args.cad) / "accoreconsole.exe").resolve(strict=True)
    code = script.read_bytes()
    if code.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")):
        raise ValueError("Save AutoLISP as CP936 without BOM")
    forms = inline_forms(code.decode("cp936"))
    job = workspace / "lisp-jobs" / args.request_id
    if not str(job).isascii():
        raise ValueError("Use an ASCII workspace path for the Core Console staging files")
    source_hash = digest(source)
    job.mkdir(parents=True, exist_ok=False)
    drawing = job / "work.dwg"
    marker = "FJL_" + uuid.uuid4().hex
    receipt = {"schema": "foundation-lisp-job-v1", "request_id": args.request_id,
               "status": "running", "source": str(source), "source_sha256": source_hash,
               "script_sha256": hashlib.sha256(code).hexdigest(), "engine": str(exe),
               "working_copy": str(drawing), "expected_counts": checks}

    def persist():
        temporary = job / "receipt.tmp"
        temporary.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(job / "receipt.json")

    persist()
    started = time.monotonic()
    try:
        if args.source_sha256 and source_hash.lower() != args.source_sha256.lower():
            receipt["status"] = "source_identity_mismatch"
            return receipt
        shutil.copyfile(source, drawing)
        (job / "input.lsp").write_bytes(code)
        if digest(drawing) != source_hash or digest(source) != source_hash:
            receipt["status"] = "source_identity_mismatch"
            return receipt
        result = run_console(exe, drawing, job, "execute",
                             cad_script(drawing, marker, checks, forms), marker, args.timeout)
        receipt["execution"] = result
        events = result["events"]
        for phase in ("before", "after"):
            if phase in events:
                receipt[phase] = snapshot(events[phase], checks)
        if "before" in receipt and "after" in receipt:
            receipt["observed_in_memory_change"] = receipt["before"] != receipt["after"]
        if result["timed_out"]:
            receipt["status"] = "execution_timeout"
        elif "identity_mismatch" in events or "identity_changed" in events:
            receipt["status"] = "drawing_identity_mismatch"
        elif "lisp_error" in events:
            receipt["status"] = "lisp_error"
        elif result["exit_code"] or not {"before", "after", "saved", "done"} <= events.keys():
            receipt["status"] = "execution_unconfirmed"
        else:
            verification = run_console(exe, drawing, job, "verify",
                                       cad_script(drawing, marker, checks), marker, args.timeout, readonly=True)
            receipt["verification"] = verification
            if not verification["exit_code"] and {"disk", "done"} <= verification["events"].keys():
                disk = snapshot(verification["events"]["disk"], checks)
                receipt["disk"] = disk
                after = receipt["after"]
                matched = disk["entity_count"] == after["entity_count"] and disk["counts"] == after["counts"]
                receipt["status"] = "verified" if matched and disk["counts"] == checks else "readback_mismatch"
            else:
                receipt["status"] = "readback_unconfirmed"
    except Exception as error:
        receipt.update(status="execution_unconfirmed", error=str(error))
    finally:
        receipt["seconds"] = round(time.monotonic() - started, 3)
        try:
            receipt["source_unchanged"] = source.is_file() and digest(source) == source_hash
            if not receipt["source_unchanged"]:
                receipt["status"] = "source_changed"
            if drawing.is_file():
                receipt["working_copy_sha256"] = digest(drawing)
                receipt["working_copy_disk_changed"] = receipt["working_copy_sha256"] != source_hash
        except OSError as error:
            receipt.update(status="disk_identity_unconfirmed", disk_error=str(error))
        if receipt["status"] == "verified":
            receipt["output"] = str(drawing)
        persist()
    return receipt


def main(argv, default_cad):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run-lisp", "lisp-status"])
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--request-id", required=True)
    parser.add_argument("--cad", default=default_cad)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--lisp-file", type=Path)
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--expect", action="append", default=[])
    parser.add_argument("--trust-lisp", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.request_id):
        parser.error("Invalid request ID")
    if args.action == "lisp-status":
        path = args.workspace / "lisp-jobs" / args.request_id / "receipt.json"
        receipt = json.loads(path.read_text(encoding="utf-8"))
    else:
        if not (args.trust_lisp and args.source and args.lisp_file):
            parser.error("run-lisp requires --source, --lisp-file and --trust-lisp")
        receipt = execute(args)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if args.action == "lisp-status" or receipt["status"] == "verified" else 1
