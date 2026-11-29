#!/usr/bin/env python3
"""Optional Valgrind replay of the bounded value paths; no language authority."""
import argparse
import json
import pathlib
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--build', required=True, type=pathlib.Path)
parser.add_argument('--output', required=True, type=pathlib.Path)
args = parser.parse_args()
build = args.build.resolve()
repo = pathlib.Path(__file__).resolve().parents[1]
args.output.mkdir(parents=True, exist_ok=True)
results = []


def checked(case, name, command, data=None, expected=0):
    log = args.output / (case + '-' + name + '.log')
    run = subprocess.run(['valgrind', '--error-exitcode=99', '--leak-check=full',
                          '--errors-for-leak-kinds=definite,indirect',
                          '--log-file=' + str(log.resolve()), *map(str, command)],
                         input=data, text=True, capture_output=True, timeout=120)
    (args.output / (case + '-' + name + '.stdout')).write_text(run.stdout)
    assert run.returncode == expected, (case, name, run.returncode, run.stdout, run.stderr)
    assert 'ERROR SUMMARY: 0 errors' in log.read_text(), log
    results.append({'case': case, 'stage': name, 'exit': run.returncode,
                    'valgrind_errors': 0})
    return run.stdout


with tempfile.TemporaryDirectory(prefix='lyraform-c3-2-memory-') as directory:
    work = pathlib.Path(directory)
    record = work / 'record.flow'
    record.write_text('''program value_replay
record Box { value : int32 }
target Demo {
fn unchanged(x : Box): Box { x -> return }
main {
 a : Box({value: 7})
 b : Box(unchanged(a))
 b.value -> return
}
}
''')
    refined = repo / 'docs/checkpoints/2026-11-12-kiss-baseline/sources/slice2/C_identity.flow'
    for case, source, expected in [('record', record, 7), ('refinement', refined, 9)]:
        frontend = checked(case, 'frontend', [build / 'flowmini/flowmini', '--dump-frontend-bundle', source])
        semantic = checked(case, 'analyst', [build / 'flowanalyst/flowanalyst', '--lowering-plan-version', '2'], frontend)
        checked(case, 'validate', [build / 'flowcontracts/flowvalidate'], semantic)
        checked(case, 'bind', [build / 'flowbind/flowbind'], semantic)
        planned = checked(case, 'parallel', [build / 'flowtools/flowparallel/flowparallel'], semantic)
        optimized = checked(case, 'optimize', [build / 'flowoptimize/flowoptimize'], planned)
        target = ['--target', 'Demo'] if case == 'record' else []
        prepared = checked(case, 'prepare', [build / 'flowlower/flowprepare', *target], optimized)
        ll = work / (case + '.ll')
        checked(case, 'llvm-lower', [build / 'flowlower/flowlower', '--emit-llvm', ll], prepared)
        backend = work / (case + '.json')
        backend.write_text(prepared)
        tvm = work / (case + '.tvm')
        checked(case, 'tiny-lower', [build / 'tinyvm/flowtinylower', backend, tvm])
        checked(case, 'tiny-validate', [build / 'tinyvm/flowtinyvalidate', tvm])
        executed = checked(case, 'tiny-run', [build / 'tinyvm/flowtinyrun', tvm])
        result = json.loads(executed)
        assert result['result'] == expected and result['trap'] == 0, result
        native = work / case
        subprocess.run(['clang', str(ll), '-o', str(native)], check=True, capture_output=True)
        checked(case, 'native-run', [native], expected=expected)
(args.output / 'summary.json').write_text(json.dumps(results, indent=2) + '\n')
print(f'Valgrind: {len(results)}/{len(results)} clean stage/application runs across 2 value paths')
