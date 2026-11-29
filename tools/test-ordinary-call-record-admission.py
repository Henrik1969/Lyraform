#!/usr/bin/env python3
"""Ordinary record arguments must be checked before executable admission."""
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


with tempfile.TemporaryDirectory(prefix="lyraform-call-record-admission-") as directory:
    root = pathlib.Path(directory)

    def analyze(name, body, extra=""):
        path = root / (name + ".flow")
        path.write_text(source(body, extra))
        frontend = good([tools["front"], "--dump-frontend-bundle", path])
        result = run([tools["analyze"], "--lowering-plan-version", "2"], frontend)
        return path, result, json.loads(result.stdout)

    positives = {
        "value_name_shadow": ("shadow(first(7)) -> return",
            "fn shadow(p : First): int32 { First : int32(0)\nconsume(p) -> return\n}\n"),
        "local": ("a : First(first(7))\nconsume(a) -> return", ""),
        "nested": ("consume(first(7)) -> return", ""),
        "forwarded": ("forward(first(7)) -> return",
                      "fn forward(p : First): int32 { consume(p) -> return\n}\n"),
        "projection": ("w : Wrapper({payload: {value: 7}})\nconsume(w.payload) -> return", ""),
        "scalar": ("number(7) -> return", ""),
        "independent_reconstruction": (
            "a : First(first(7))\nb : First(a)\nc : First(replacement(b))\n"
            "b_value : int32(b.value)\nc_value : int32(c.value)\n"
            "if c_value == 8 { if b_value == 7 { consume(a) -> return } else { 0 -> return } } else { 0 -> return }",
            "fn replacement(p : First): First { result : First({value: 8})\nresult -> return\n}\n"),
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
        "same_layout": ("b : Second(second(8))\nconsume(b) -> return", ""),
        "swapped_parameters": ("pair(second(8), first(7)) -> return",
            "fn pair(a : First, b : Second): int32 { a.value -> return\n}\n"),
        "nested_wrong": ("consume(second(8)) -> return", ""),
        "scalar_for_record": ("consume(7) -> return", ""),
        "binary_for_record": ("consume(1 + 2) -> return", ""),
        "unary_for_record": ("consume(-1) -> return", ""),
        "record_for_scalar": ("number(first(7)) -> return", ""),
        "forwarded_wrong": ("forward(second(8)) -> return",
                            "fn forward(p : Second): int32 { consume(p) -> return\n}\n"),
        "projection_wrong": ("w : Wrapper({payload: {value: 7}})\nwrong(w.payload) -> return",
                             "fn wrong(p : Second): int32 { p.value -> return\n}\n"),
        "unused_wrong": ("consume(first(7)) -> return",
                         "fn unused(): int32 { consume(second(8)) -> return\n}\n"),
        "unreachable_wrong": ("if false { consume(second(8)) -> return } else { 7 -> return }", ""),
    }
    for name, (body, extra) in negatives.items():
        path, result, report = analyze(name, body, extra)
        assert result.returncode == 2 and report["status"] == "error", (name, report)
        assert report["lowering_plan"]["status"] == "blocked", (name, report)
        diagnostics = [d for d in report["diagnostics"] if d["code"] == "FLOWANALYST_CALL_ARGUMENT_TYPE"]
        assert diagnostics, (name, report["diagnostics"])
        for diagnostic in diagnostics:
            provenance = diagnostic["provenance"]
            assert pathlib.Path(provenance["source"]).resolve() == path.resolve(), diagnostic
            assert provenance["line"] > 0 and provenance["column"] > 0, diagnostic
        # An invalid source report must not become a ready execution plan.
        planned = run([tools["parallel"]], result.stdout)
        assert planned.returncode != 0 and json.loads(planned.stdout)["status"] == "blocked", name

    _, result, report = analyze("arity", "consume(first(7), first(8)) -> return")
    assert result.returncode == 2 and report["lowering_plan"]["status"] == "blocked", report
    assert any(d["code"] == "FLOWANALYST_CALL_ARITY" for d in report["diagnostics"]), report


print(json.dumps({"positive_native_and_tinyvm": len(positives), "type_refusals": len(negatives),
                  "arity_refusal": True, "type_lookup_shadow_control": True}))
