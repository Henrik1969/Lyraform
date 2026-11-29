#!/usr/bin/env python3
"""Record reads require initialization before executable admission."""
import argparse
import json
import pathlib
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--build", type=pathlib.Path, required=True)
args = parser.parse_args()
build = args.build.resolve()
tools = {name: build / path for name, path in {
    "front": "flowmini/flowmini", "analyze": "flowanalyst/flowanalyst",
    "parallel": "flowtools/flowparallel/flowparallel", "optimize": "flowoptimize/flowoptimize",
    "prepare": "flowlower/flowprepare", "lower": "flowlower/flowlower",
    "validate": "flowcontracts/flowvalidate", "tiny_lower": "tinyvm/flowtinylower",
    "tiny_run": "tinyvm/flowtinyrun",
}.items()}


def run(command, data=None):
    return subprocess.run(list(map(str, command)), input=data, text=True,
                          capture_output=True, timeout=30)


def good(command, data=None):
    result = run(command, data)
    assert result.returncode == 0, (command, result.returncode, result.stdout, result.stderr)
    return result.stdout


def source(body, extra=""):
    # First and Second deliberately have identical layouts but different identities.
    return """program ordinary_call_records
record First { value : int32
}
record Second { value : int32
}
record Wrapper { payload : First
}
target Demo {
fn first(x : int32): First { v : First({value: x})
 v -> return
}
fn second(x : int32): Second { v : Second({value: x})
 v -> return
}
fn consume(x : First): int32 { x.value -> return
}
fn number(x : int32): int32 { x -> return
}
""" + extra + "main {\n" + body + "\n}\n}\n"


with tempfile.TemporaryDirectory(prefix="lyraform-record-initialization-") as directory:
    root = pathlib.Path(directory)

    def analyze(name, body, extra=""):
        path = root / (name + ".flow")
        path.write_text(source(body, extra))
        frontend = good([tools["front"], "--dump-frontend-bundle", path])
        result = run([tools["analyze"], "--lowering-plan-version", "2"], frontend)
        return path, result, json.loads(result.stdout)

    positives = {
        "initialized": ("a : First(first(7))\nconsume(a) -> return", ""),
        "copy": ("a : First(first(7))\nb : First(a)\nconsume(b) -> return", ""),
        "parameter_return": ("consume(identity(first(7))) -> return",
            "fn identity(p : First): First { p -> return\n}\n"),
        "branch_local": ("if true { a : First(first(7))\nconsume(a) -> return } else { 7 -> return }", ""),
        "outer_in_branch": ("a : First(first(7))\nif true { consume(a) -> return } else { 7 -> return }", ""),
        "unused_declaration": ("a : First\n7 -> return", ""),
        "loop_control": ("a : First(first(7))\nwhile false { consume(a) -> return }\nconsume(a) -> return", ""),
    }
    for name, (body, extra) in positives.items():
        _, result, report = analyze(name, body, extra)
        assert result.returncode == 0 and report["status"] == "ok", report
        assert report["lowering_plan"]["status"] == "ready", report
        planned = good([tools["parallel"]], result.stdout)
        optimized = good([tools["optimize"]], planned)
        good([tools["validate"]], optimized)
        artifact = root / (name + ".json")
        artifact.write_text(optimized)
        prepared = good([tools["prepare"], "--target", "Demo", artifact])
        good([tools["validate"]], prepared)
        llvm = root / (name + ".ll")
        good([tools["lower"], "--target", "Demo", "--emit-llvm", llvm], optimized)
        executable = root / name
        good(["clang", llvm, "-o", executable])
        assert run([executable]).returncode == 7, name
        tiny = root / (name + ".tvm")
        good([tools["tiny_lower"], "-", tiny], prepared)
        execution = json.loads(good([tools["tiny_run"], tiny]))
        assert execution["status"] == "completed" and execution["result"] == 7, execution
        assert execution["trap"] == 0, execution

    negatives = {
        "call": ("a : First\nconsume(a) -> return", ""),
        "projection": ("a : First\na.value -> return", ""),
        "copy": ("a : First\nb : First(a)\nconsume(b) -> return", ""),
        "self": ("a : First(a)\nconsume(a) -> return", ""),
        "forward": ("consume(a) -> return\na : First(first(7))", ""),
        "nested": ("a : First\nnumber(consume(a)) -> return", ""),
        "nested_field": ("w : Wrapper\nconsume(w.payload) -> return", ""),
        "unused_function": ("7 -> return", "fn bad(): First { a : First\na -> return\n}\n"),
        "unreachable": ("a : First\nif false { consume(a) -> return } else { 7 -> return }", ""),
        "branch_shadow": ("a : First\nif true { a : First(first(7)) }\nconsume(a) -> return", ""),
        "loop_shadow": ("a : First\nwhile false { a : First(first(7)) }\nconsume(a) -> return", ""),
        "branch_write": ("a : First\nif true { first(7) -> a }\nconsume(a) -> return", ""),
        "loop_write": ("a : First\nwhile false { first(7) -> a }\nconsume(a) -> return", ""),
        "condition": ("a : First\nif consume(a) == 7 { 7 -> return } else { 0 -> return }", ""),
        "else_if": ("a : First\nif false { 0 -> return } else if consume(a) == 7 { 7 -> return } else { 0 -> return }", ""),
    }
    for name, (body, extra) in negatives.items():
        path, result, report = analyze(name, body, extra)
        assert result.returncode == 2 and report["status"] == "error", (name, report)
        assert report["lowering_plan"]["status"] == "blocked", (name, report)
        diagnostics = [d for d in report["diagnostics"] if d["code"] == "FLOWANALYST_RECORD_UNINITIALIZED_READ"]
        assert diagnostics, (name, report["diagnostics"])
        for diagnostic in diagnostics:
            provenance = diagnostic["provenance"]
            assert pathlib.Path(provenance["source"]).resolve() == path.resolve(), diagnostic
            assert provenance["line"] > 0 and provenance["column"] > 0, diagnostic
        planned = run([tools["parallel"]], result.stdout)
        assert planned.returncode != 0 and json.loads(planned.stdout)["status"] == "blocked", name

    historical = pathlib.Path(__file__).resolve().parents[1] / "docs/checkpoints/2026-11-12-kiss-baseline/sources/slice2/B_uninitialized.flow"
    frontend = good([tools["front"], "--dump-frontend-bundle", historical])
    result = run([tools["analyze"], "--lowering-plan-version", "2"], frontend)
    report = json.loads(result.stdout)
    assert result.returncode == 2 and report["lowering_plan"]["status"] == "blocked", report
    assert any(d["code"] == "FLOWANALYST_RECORD_UNINITIALIZED_READ" for d in report["diagnostics"]), report

print(json.dumps({"positive_native_and_tinyvm": len(positives), "initialization_refusals": len(negatives),
                  "historical_probe_refused": True}))
