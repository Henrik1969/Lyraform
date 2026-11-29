#!/usr/bin/env python3
"""Replay unchanged selected KISS sources against the candidate, not historical results."""
import argparse
import json
import pathlib
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--build', required=True, type=pathlib.Path)
build = parser.parse_args().build.resolve()
repo = pathlib.Path(__file__).resolve().parents[1]
archive = repo / 'docs/checkpoints/2026-11-12-kiss-baseline/sources/slice2'

def run(tool, arguments=(), data=None, expected=0):
    p = subprocess.run([str(build / tool), *map(str, arguments)], input=data,
                       text=True, capture_output=True, timeout=40)
    assert p.returncode == expected, (tool, p.returncode, p.stdout, p.stderr)
    return p.stdout

with tempfile.TemporaryDirectory(prefix='lyraform-c3-2-replay-') as directory:
    work = pathlib.Path(directory)
    positives = {'B_box': 8, 'B_direct': 8, 'C_literal': 9,
                 'C_composed': 9, 'C_identity': 9, 'C_local': 9}
    for name, expected in positives.items():
        front = run('flowmini/flowmini', ['--dump-frontend-bundle', archive / (name + '.flow')])
        semantic = run('flowanalyst/flowanalyst', ['--lowering-plan-version', '2'], front)
        assert json.loads(semantic)['lowering_plan']['status'] == 'ready'
        run('flowcontracts/flowvalidate', data=semantic)
        planned = run('flowtools/flowparallel/flowparallel', data=semantic)
        optimized = run('flowoptimize/flowoptimize', data=planned)
        target = ['--target', 'Demo'] if name.startswith('B_') else []
        prepared = run('flowlower/flowprepare', target, optimized)
        run('flowcontracts/flowvalidate', data=prepared)
        ll = work / (name + '.ll')
        run('flowlower/flowlower', ['--emit-llvm', ll], prepared)
        native = work / name
        subprocess.run(['clang', str(ll), '-o', str(native)], check=True, capture_output=True)
        assert subprocess.run([native], timeout=10).returncode == expected
        tvm = work / (name + '.tvm')
        run('tinyvm/flowtinylower', ['-', tvm], prepared)
        result = json.loads(run('tinyvm/flowtinyrun', [tvm]))
        assert result['result'] == expected and result['trap'] == 0, result
    for name in ['B_missing_field', 'B_uninitialized', 'B_mutate']:
        front = run('flowmini/flowmini', ['--dump-frontend-bundle', archive / (name + '.flow')])
        result = json.loads(run('flowanalyst/flowanalyst', ['--lowering-plan-version', '2'], front, expected=2))
        assert result['status'] == 'error' and result['lowering_plan']['status'] == 'blocked', result
    unsupported = subprocess.run([build / 'flowmini/flowmini', '--dump-frontend-bundle', archive / 'B_refined_box.flow'],
                                 text=True, capture_output=True, timeout=40)
    assert unsupported.returncode != 0 and 'unsupported clause in ordinary record declaration' in unsupported.stderr, unsupported
    assert not unsupported.stdout.strip(), 'refused structure must not produce an executable bundle'
print(json.dumps({'positive_native_and_tinyvm': 6, 'semantic_refusals': 3,
                  'unsupported_structural_refusals': 1, 'historical_results_reused': False}))
