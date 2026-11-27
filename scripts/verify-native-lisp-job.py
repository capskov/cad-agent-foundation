"""Native smoke tests using an empty AutoCAD template and private scratch data."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "client"))
from lisp_job import cad_script, digest, run_console

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--cad", type=Path, required=True)
parser.add_argument("--template", type=Path, required=True)
parser.add_argument("--workspace", type=Path, required=True)
args = parser.parse_args()
work = args.workspace.resolve()
work.mkdir(parents=True, exist_ok=False)
seed = work / "seed.dwg"
shutil.copyfile(args.template, seed)
original = digest(seed)
line = "(entmake '((0 . \"LINE\") (10 0.0 0.0 0.0) (11 5.0 0.0 0.0)))"
error = "(/ 1 0)"
cli = [sys.executable, str(ROOT / "client/foundation.py")]
evidence = {}


def case(name, code, status, expected="LINE=1", extra=(), source=seed):
    script = work / (name + ".lsp")
    script.write_bytes(code.encode("cp936"))
    command = [*cli, "run-lisp", "--workspace", str(work), "--cad", str(args.cad),
               "--request-id", name, "--source", str(source), "--lisp-file", str(script),
               "--expect", expected, "--trust-lisp", *extra]
    result = subprocess.run(command, capture_output=True, encoding="utf-8", check=False)
    receipt = json.loads(result.stdout)
    assert receipt["status"] == status, receipt
    assert receipt["source_unchanged"] and digest(seed) == original
    assert ("output" in receipt) == (status == "verified")
    evidence[name] = {key: receipt[key] for key in (
        "status", "source_unchanged", "observed_in_memory_change", "working_copy_disk_changed",
        "before", "after", "disk", "seconds") if key in receipt}
    return receipt, command


good, command = case("success", line + '\n; 中文 CP936 注释\n(princ "成功")', "verified")
assert good["disk"]["counts"]["LINE"] == 1
large_code = '(setq jx:test "含中文;括号()")\n' + '(setq jx:counter 1)\n' * 2400 + line
long_job, _ = case("long_script", large_code, "verified")
assert len(large_code.encode("cp936")) > 33000 and long_job["disk"]["counts"]["LINE"] == 1
bad, _ = case("error", error, "lisp_error")
assert not bad["observed_in_memory_change"] and not bad["working_copy_disk_changed"]
partial, _ = case("partial", line + error, "lisp_error")
assert partial["observed_in_memory_change"] and not partial["working_copy_disk_changed"]
saved, _ = case("partial_saved", line + '(command-s "_.QSAVE")' + error, "lisp_error")
assert saved["observed_in_memory_change"] and saved["working_copy_disk_changed"]
case("timeout", "(while T (setq fj:spin 1))", "execution_timeout", extra=("--timeout", "2"))
case("source_mismatch", line, "source_identity_mismatch", extra=("--source-sha256", "0" * 64))
wrong, _ = case("readback_mismatch", line, "readback_mismatch", expected="LINE=2")
assert wrong["readback_mismatch"] == {
    "saved_snapshot_matches": True, "expected_count_differences": {"LINE": {"expected": 2, "actual": 1}},
}
receipt_path = work / "lisp-jobs" / "success" / "receipt.json"
receipt_hash = digest(receipt_path)
replay = subprocess.run(command, capture_output=True, check=False)
assert replay.returncode != 0 and digest(receipt_path) == receipt_hash
evidence["same_request_no_replay"] = True
unknown = subprocess.run(
    [*command, "--request-id", "retry", "--source", saved["working_copy"]],
    capture_output=True, check=False,
)
assert unknown.returncode != 0 and not (work / "lisp-jobs" / "retry").exists()
evidence["unverified_copy_cannot_be_reused"] = True
managed = work / "managed"
managed.mkdir()
(managed / "session.json").write_text("{}")
managed_source = managed / "work.dwg"
shutil.copyfile(seed, managed_source)
refused = subprocess.run(
    [*command, "--request-id", "managed-source", "--source", str(managed_source)],
    capture_output=True, check=False,
)
assert refused.returncode != 0 and not (work / "lisp-jobs" / "managed-source").exists()
evidence["managed_work_dwg_refused"] = True
syntax = work / "syntax.lsp"
syntax.write_text("(/ 1 0))")
refused = subprocess.run(
    [*command, "--request-id", "syntax", "--lisp-file", str(syntax)],
    capture_output=True, check=False,
)
assert refused.returncode != 0 and not (work / "lisp-jobs" / "syntax").exists()
evidence["unbalanced_script_refused"] = True

guard = work / "guard"
guard.mkdir()
marker = "FJL_" + uuid.uuid4().hex
probe = run_console(args.cad / "accoreconsole.exe", seed, guard, "wrong-dwg",
                    cad_script(guard / "wrong.dwg", marker, {}, line), marker, 30, readonly=True)
assert set(probe["events"]) == {"identity_mismatch"} and digest(seed) == original, probe
evidence["native_drawing_path_mismatch"] = True
print(json.dumps(evidence, ensure_ascii=False, indent=2))
