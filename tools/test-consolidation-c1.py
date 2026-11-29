#!/usr/bin/env python3
"""C1 source refusal and independent artifact relationship regression probes."""
import argparse
import copy
import json
import pathlib
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--build', type=pathlib.Path, required=True)
build = parser.parse_args().build.resolve()
repo = pathlib.Path(__file__).resolve().parents[1]

def run(tool, arguments=(), data=None):
    return subprocess.run([str(build / tool), *map(str, arguments)], input=data,
                          text=True, capture_output=True, timeout=40)

def good(tool, arguments=(), data=None):
    r = run(tool, arguments, data)
    assert r.returncode == 0, (tool, r.returncode, r.stdout, r.stderr)
    return r.stdout

with tempfile.TemporaryDirectory(prefix='lyraform-c1-') as directory:
    root = pathlib.Path(directory)
    def analyze(name, source):
        p = root / (name + '.flow')
        p.write_text('program c1_probe\n' + source + '\n')
        frontend = good('flowmini/flowmini', ['--dump-frontend-bundle', p])
        r = run('flowanalyst/flowanalyst', ['--lowering-plan-version', '2'], frontend)
        return r, json.loads(r.stdout)

    positives = {
        'bool': 'fn choose(x : Bool): int32 { if x { 7 -> return } else { 0 -> return } }\nmain { choose(true) -> return }',
        'float': 'fn choose(x : float64): int32 { if x > 0.0 { 7 -> return } else { 0 -> return } }\nmain { choose(2.5) -> return }',
        'initialized_branch': 'main { a : int32(7)\nif a > 0 { a -> return } else { 0 -> return } }',
        'guard': 'main { a : int32(7)\nguard positive : a > 0\n8 -> a\nunguard positive\n7 -> return }',
    }
    reports = {}
    prepared_reports = {}
    for name, source in positives.items():
        r, report = analyze(name, source)
        assert r.returncode == 0 and report['lowering_plan']['status'] == 'ready', (name, report)
        reports[name] = report
        good('flowcontracts/flowvalidate', data=r.stdout)
        planned = good('flowtools/flowparallel/flowparallel', data=r.stdout)
        optimized = good('flowoptimize/flowoptimize', data=planned)
        prepared = good('flowlower/flowprepare', data=optimized)
        prepared_reports[name] = json.loads(prepared)
        ll = root / (name + '.ll')
        good('flowlower/flowlower', ['--emit-llvm', ll], optimized)
        exe = root / name
        linked = subprocess.run(['clang', str(ll), '-o', str(exe)], capture_output=True, text=True)
        assert linked.returncode == 0, linked.stderr
        assert subprocess.run([exe], timeout=10).returncode == 7, name
        tvm = root / (name + '.tvm')
        good('tinyvm/flowtinylower', ['-', tvm], prepared)
        result = json.loads(good('tinyvm/flowtinyrun', [tvm]))
        assert result['result'] == 7 and result['trap'] == 0 and result['status'] == 'completed', result

    negatives = {
        'indexed_write': 'fn change(items : list<string>): int32 { "x" -> items[0]\n7 -> return }\nmain { 7 -> return }',
        'integer_for_bool': 'fn use(x : Bool): int32 { 7 -> return }\nmain { use(7) -> return }',
        'bool_for_float': 'fn use(x : float64): int32 { 7 -> return }\nmain { use(true) -> return }',
        'integer_for_text': 'fn use(x : Text): int32 { 7 -> return }\nmain { use(7) -> return }',
        'float_for_bool': 'fn use(x : Bool): int32 { 7 -> return }\nmain { use(1.5) -> return }',
        'wrong_nested': 'fn make(): Bool { true -> return }\nfn use(x : float64): int32 { 7 -> return }\nmain { use(make()) -> return }',
        'wrong_return': 'fn make(): float64 { true -> return }\nmain { 7 -> return }',
        'unused_bad_call': 'fn use(x : Bool): int32 { 7 -> return }\nfn unused(): int32 { use(7) -> return }\nmain { 7 -> return }',
        'scalar_read': 'fn use(x : int32): int32 { x -> return }\nmain { a : int32\nuse(a) -> return }',
        'bool_read': 'main { a : Bool\nif a { 7 -> return } else { 0 -> return } }',
        'self_read': 'main { a : int32(a)\na -> return }',
        'forward_read': 'main { a -> return\na : int32(7) }',
        'branch_write': 'main { a : int32\nif true { 7 -> a }\na -> return }',
        'zero_loop': 'main { a : int32\nwhile false { 7 -> a }\na -> return }',
        'elided_read': 'main { a : int32\na + 1\n7 -> return }',
        'guard_read': 'main { a : int32\nguard positive : a > 0\n7 -> return }',
    }
    for name, source in negatives.items():
        r, report = analyze(name, source)
        assert r.returncode == 2 and report['status'] == 'error' and report['lowering_plan']['status'] == 'blocked', (name, report)
        assert any(d.get('provenance', {}).get('line', 0) > 0 or d['code'] == 'FLOWMINI_PARSE_NOT_EXECUTABLE'
                   for d in report['diagnostics']), (name, report)
        assert run('flowtools/flowparallel/flowparallel', data=r.stdout).returncode != 0, name

    # Existing archived source, not a reconstructed research result.
    source = repo / 'docs/checkpoints/2026-11-12-kiss-baseline/sources/slice2/B_mutate.flow'
    frontend = good('flowmini/flowmini', ['--dump-frontend-bundle', source])
    r = run('flowanalyst/flowanalyst', ['--lowering-plan-version', '2'], frontend)
    report = json.loads(r.stdout)
    assert r.returncode == 2 and report['lowering_plan']['status'] == 'blocked', report
    assert any(d['code'] == 'FLOWANALYST_SOURCE_OPERATION_GAP' for d in report['diagnostics']), report

    mutation_count = 0
    def refuse(report, label):
        global mutation_count
        data = json.dumps(report)
        assert run('flowcontracts/flowvalidate', data=data).returncode != 0, label
        assert run('flowtools/flowparallel/flowparallel', data=data).returncode != 0, label
        assert run('flowoptimize/flowoptimize', data=data).returncode != 0, label
        mutation_count += 1

    for field in ['predicate_expression_id', 'scope_id', 'guard_symbol_id']:
        report = copy.deepcopy(reports['guard'])
        for fact in report['lowering_plan']['guard_facts']:
            fact[field] = 999999
        refuse(report, field)
    for field, value in [('symbol_kind', 'Variable'), ('contract_role', 'predicate'),
                         ('scope_id', 999999), ('function_symbol_id', 999999)]:
        report = copy.deepcopy(reports['guard'])
        report['lowering_plan']['guard_predicates'][0][field] = value
        refuse(report, field)
    report = copy.deepcopy(reports['guard'])
    report['lowering_plan']['guard_predicates'][0]['predicate']['kind'] = 'integer_literal'
    refuse(report, 'predicate kind')
    report = copy.deepcopy(reports['guard'])
    del report['lowering_plan']['guard_predicates']
    refuse(report, 'missing declarations')
    for field, value in [('type', 'float64'), ('kind', 'integer_literal')]:
        report = copy.deepcopy(reports['bool'])
        call = next(op for op in report['lowering_plan']['operations'] if op['kind'] == 'call')
        call['operands'][0][field] = value
        refuse(report, 'call ' + field)

    report = copy.deepcopy(reports['bool'])
    function = next(fn for fn in report['lowering_plan']['functions'] if fn['name'] == 'choose')
    function['parameters'][0]['input_projection'] = 'immutable_failure_envelope'
    refuse(report, 'payload is not an envelope')

    report = copy.deepcopy(reports['initialized_branch'])
    returned = next(op for op in report['lowering_plan']['operations']
                    if op['kind'] == 'return_value' and op['operands'][0]['kind'] == 'identifier')
    returned['operands'][0]['symbol_id'] = 999999
    refuse(report, 'uninitialized artifact identifier')

    prepared = copy.deepcopy(prepared_reports['guard'])
    for fact in prepared['lowering_plan']['guard_facts']:
        fact['predicate_expression_id'] = 999999
    data = json.dumps(prepared)
    assert run('flowcontracts/flowvalidate', data=data).returncode != 0
    assert run('tinyvm/flowtinylower', ['-', root / 'forbidden.tvm'], data).returncode != 0
    mutation_count += 1

print(json.dumps({'native_and_tinyvm': len(positives), 'invalid_sources': len(negatives),
                  'archived_member_placement_refused': True, 'hostile_artifacts': mutation_count}))
