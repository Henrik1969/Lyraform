#!/bin/sh
set -eu

bin=${FLOWPARALLEL_MATRIX_BENCHMARK_ALLOCATION_FAULT_BIN:?FLOWPARALLEL_MATRIX_BENCHMARK_ALLOCATION_FAULT_BIN is required}
test -x "$bin"
tmpdir=$(mktemp -d)
trap 'rm -rf "$tmpdir"' EXIT

library_dir=${FLOWPARALLEL_FAULT_LIBRARY_DIR:?test library directory is required}
test -f "$library_dir/libcudart.so.12"
test -f "$library_dir/libcublas.so.12"
export LD_LIBRARY_PATH="$library_dir${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export FLOWPARALLEL_FAULT_LIBRARY_TRACE="$tmpdir/library-trace"

set +e
"$bin" --size 32 --iterations 2 --diagnostics json >"$tmpdir/stdout" 2>"$tmpdir/stderr"
status=$?
set -e

test "$status" -eq 1
test ! -s "$tmpdir/stdout"
jq -e '.status == "failed" and .code == "FLOWPARALLEL_MATRIX_BENCHMARK_RESOURCE_EXHAUSTED" and .stage == "runtime" and .disposition == "no_artifact"' \
  "$tmpdir/stderr" >/dev/null
printf '%s\n' 'open cudart' 'open cublas' 'close cudart' 'close cublas' > "$tmpdir/expected-trace"
cmp "$tmpdir/expected-trace" "$FLOWPARALLEL_FAULT_LIBRARY_TRACE"
echo 'Flowparallel matrix-benchmark allocation-fault containment: PASS'
