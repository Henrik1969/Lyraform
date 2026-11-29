#!/usr/bin/env python3
"""Bounded R3 refinement function-argument and return boundaries."""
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
    "frontend": "flowmini/flowmini", "analyze": "flowanalyst/flowanalyst",
    "bind": "flowbind/flowbind", "parallel": "flowtools/flowparallel/flowparallel",
    "optimize": "flowoptimize/flowoptimize", "prepare": "flowlower/flowprepare",
    "lower": "flowlower/flowlower", "validate": "flowcontracts/flowvalidate",
    "tiny_lower": "tinyvm/flowtinylower", "tiny_run": "tinyvm/flowtinyrun",
}.items()}


def run(command, data=None):
    return subprocess.run(list(map(str, command)), input=data, text=True,
                          capture_output=True, timeout=30)


def good(command, data=None):
    result = run(command, data)
    assert result.returncode == 0, (command, result.returncode, result.stdout, result.stderr)
    return result.stdout


def source(argument="7", returned="7"):
    return ("program refinement_function_boundaries\n"
            "type Positive32 refines int32 {\n"
            " invariant value > 0\n"
            "}\n"
            "fn accept(x : Positive32): int32 {\n"
            " 0 -> return\n"
            "}\n"
            "fn make(): Positive32 {\n"
            f" {returned} -> return\n"
            "}\n"
            "main {\n"
            f"a : c_int(accept({argument}))\n"
            "b : c_int(make())\n"
            "0 -> return\n"
            "}\n")


def parameter_rebinding_source(replacement):
    return f"""program refined_parameter_rebinding
type Positive32 refines int32 {{
 invariant value > 0
}}
fn use(x : Positive32, replacement : int32): int32 {{
 {replacement} -> x
 x -> return
}}
main {{
 result : c_int(use(7, 4))
 result -> return
}}
"""


def check_backends(root, semantic, expected):
    good([tools["bind"]], semantic)
    parallel = good([tools["parallel"]], semantic)
    optimized = good([tools["optimize"]], parallel)
    optimized_path = root / "optimized.json"
    optimized_path.write_text(optimized)
    prepared = good([tools["prepare"], optimized_path])
    good([tools["validate"]], prepared)
    llvm = root / "valid.ll"
    good([tools["lower"], "--emit-llvm", llvm], optimized)
    native_ir = root / "native.ll"
    native_ir.write_text(llvm.read_text().replace("@main(", "@review_entry("))
    driver = root / "driver.c"
    driver.write_text("#include <stdio.h>\nextern int review_entry(void);\n"
                      "int main(void) { printf(\"%d\\n\", review_entry()); return 0; }\n")
    native = root / "native"
    good(["clang-18", native_ir, driver, "-o", native])
    assert good([native]).strip() == str(expected)
    tiny = root / "valid.tvm"
    good([tools["tiny_lower"], "-", tiny], prepared)
    observed = json.loads(good([tools["tiny_run"], tiny]))
    assert observed["status"] == "completed" and observed["result"] == expected, observed


with tempfile.TemporaryDirectory(prefix="lyraform-refinement-function-boundaries-") as directory:
    root = pathlib.Path(directory)

    valid_path = root / "valid.flow"
    valid_path.write_text(source())
    frontend = good([tools["frontend"], "--dump-frontend-bundle", valid_path])
    semantic = good([tools["analyze"], "--lowering-plan-version", "2"], frontend)
    report = json.loads(semantic)
    assert report["status"] == "ok" and report["lowering_plan"]["status"] == "ready", report
    assert not any("REFINED_" in item["code"] for item in report["diagnostics"]), report["diagnostics"]
    functions = {item["name"]: item for item in report["lowering_plan"]["functions"]}
    assert functions["accept"]["parameters"][0]["type"] == "int32", functions
    assert functions["make"]["return_type"] == "int32", functions

    check_backends(root, semantic, 0)

    rebound_path = root / "parameter-rebinding.flow"
    rebound_path.write_text(parameter_rebinding_source("4"))
    frontend = good([tools["frontend"], "--dump-frontend-bundle", rebound_path])
    semantic = good([tools["analyze"], "--lowering-plan-version", "2"], frontend)
    assert json.loads(semantic)["lowering_plan"]["status"] == "ready", semantic
    check_backends(root, semantic, 4)

    archive = pathlib.Path(__file__).resolve().parents[1] / (
        "docs/checkpoints/2026-11-12-kiss-baseline/sources/slice2"
    )
    for name in ("C_composed", "C_identity", "C_local"):
        parsed = good([tools["frontend"], "--dump-frontend-bundle", archive / (name + ".flow")])
        semantic = good([tools["analyze"], "--lowering-plan-version", "2"], parsed)
        report = json.loads(semantic)
        assert report["lowering_plan"]["status"] == "ready", report
        check_backends(root, semantic, 9)

    local = (archive / "C_local.flow").read_text()
    composed = (archive / "C_composed.flow").read_text()
    for name, text, code in (
        ("bad-argument", source(argument="-1"), "FLOWANALYST_REFINED_ARGUMENT_VIOLATION"),
        ("bad-return", source(returned="-1"), "FLOWANALYST_REFINED_RETURN_VIOLATION"),
        ("unknown-return", source(returned="source_value"), "FLOWANALYST_REFINED_RETURN_UNPROVEN"),
        ("bad-rebinding", local.replace(" result :", " -1 -> v\n result :"),
         "FLOWANALYST_REFINED_ASSIGNMENT_VIOLATION"),
        ("unknown-rebinding", local.replace(" result :", " make() -> v\n result :"),
         "FLOWANALYST_REFINED_ARGUMENT_UNPROVEN"),
        ("invalid-parameter-rebinding", parameter_rebinding_source("-1"),
         "FLOWANALYST_REFINED_ASSIGNMENT_VIOLATION"),
        ("unproven-parameter-rebinding", parameter_rebinding_source("replacement"),
         "FLOWANALYST_REFINED_ASSIGNMENT_UNPROVEN"),
        ("invalid-composed-return", composed.replace(" 7 -> return", " -1 -> return"),
         "FLOWANALYST_REFINED_ARGUMENT_UNPROVEN"),
        ("missing-return-path", composed.replace(" 7 -> return", " if 7 > 0 { 7 -> return }"),
         "FLOWANALYST_REFINED_ARGUMENT_UNPROVEN"),
        ("circular-return", composed.replace(" 7 -> return", " make() -> return"),
         "FLOWANALYST_REFINED_RETURN_UNPROVEN"),
    ):
        path = root / (name + ".flow")
        path.write_text(text)
        parsed = good([tools["frontend"], "--dump-frontend-bundle", path])
        result = run([tools["analyze"], "--lowering-plan-version", "2"], parsed)
        assert result.returncode == 2, (name, result.stdout, result.stderr)
        report = json.loads(result.stdout)
        assert report["lowering_plan"]["status"] == "blocked", report
        diagnostic = next(item for item in report["diagnostics"] if item["code"] == code)
        assert diagnostic["provenance"]["line"] > 0 and diagnostic["provenance"]["column"] > 0, diagnostic
        assert pathlib.Path(diagnostic["provenance"]["source"]).name == path.name, diagnostic

    print(json.dumps({"valid": "admitted", "bad_argument": "refused",
                      "bad_return": "refused", "unknown_return": "refused",
                      "llvm": "checked", "tinyvm": "checked"}))
