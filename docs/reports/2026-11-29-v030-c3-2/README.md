# C3.2 candidate evidence

Implementation commit: `0f6c15d5df1d0043c9ca73e0b15404cbfed6ec2c`, on
`integration/v030-c3-numeric-record-refinement`, based on canonical
`b50534c380879a5a70a77ed5c1dd442bfc4142bd`. No main merge or release is claimed.

See `verification.json` for final counts, toolchains, settings and log hashes;
`promoted-files.json` for every candidate path and its purpose; and
`candidate-payload.json` for content hashes of implementation, fixtures and tests.
Documentation/evidence are excluded from the payload hash to avoid self-reference.
`authority-inputs.json` identifies preserved experimental inputs.

## Evidence chronology

1. `initial-verification.json` and `initial-candidate-payload.json` identify the
   initial uncommitted candidate. Its sanitizer suite failed five tests; all five
   reproduced on unchanged main. Those original logs remain in `verification/`.
2. The user authorized investigation and repair of this debt. `debt-followup/`
   preserves the diagnosis, standalone CUDA-library control, focused repaired tests,
   Valgrind application checks and final complete-suite/fresh-worktree evidence.
3. The bounded implementation was committed after GCC, Clang and leak-enabled
   ASan/UBSan each passed 203/203. Fresh-worktree verification tests that exact commit.
   The subsequent checkpoint commit contains documentation/evidence only.

The Text examples now dispose their owned results using the existing capability.
Allocation-fault tests now verify the real handle-unwind path with isolated test
libraries, including both opens and closes. No sanitizer suppression was added.
The standalone host CUDA-library leak is documented, not claimed fixed. These
fault tests do not establish CUDA execution or third-party library leak freedom.

Historical experimental evidence, the initial failure and current repaired results
remain separate. Human review is required before any main integration.

## Log handling

Only selected textual evidence is retained. Local checkout/build/temp directory
prefixes are normalized to angle-bracket placeholders and trailing whitespace is
removed; the original and normalized
SHA-256 hashes are recorded. No binaries, build trees, or broad temporary outputs
are archived. Full Valgrind stage logs remain local; the 24-result summary is retained.
The initial sandbox sanitizer attempt could not use LeakSanitizer under ptrace;
it is not the acceptance run and remains local only.

## Reproduction

Use separate GCC, Clang and Clang ASan/UBSan build directories as described in the
checkpoint. Run `./igor doctor`, `./igor check`, `./igor build`, `./igor test` with
`LYRAFORM_BUILD_DIR` set to the chosen directory. For the sanitizer run export:

```sh
export ASAN_OPTIONS=detect_leaks=1:halt_on_error=1
export UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
```

Run the unchanged-main control after configuring/building that exact revision with
the same flags, using:

```sh
ctest --test-dir "$MAIN_SANITIZE_BUILD" --output-on-failure -R '^(text_runtime_boundary|text_recovery_boundary|tinyvm_runtime_text_parity|flowparallel_matrix_benchmark_allocation_fault|flowparallel_cuda_execute_allocation_fault)$'
```

The full candidate log records each test, including all sixteen focused suites.
Their commands can be reproduced with `ctest --test-dir "$CANDIDATE_BUILD" -V -R
lyraform_` or the narrower suite names printed in `focused-acceptance.txt`.

For the fresh-worktree gate, use an unused checkout path and build directory:

```sh
git worktree add --detach /tmp/lyraform-c3-2-checkout 0f6c15d5df1d0043c9ca73e0b15404cbfed6ec2c
cd /tmp/lyraform-c3-2-checkout
export LYRAFORM_BUILD_DIR=/tmp/lyraform-c3-2-fresh-build
export CMAKE_BUILD_PARALLEL_LEVEL=4
./igor doctor
./igor check
./igor build
./igor test
git status --short
```

The retained GCC/Clang/ASan suites each have 203 tests; the focused 16 suites are
included in that total. The earlier 24-stage Valgrind value checks and subsequent
two Text application checks are separate evidence sets, not 26 source programs.
