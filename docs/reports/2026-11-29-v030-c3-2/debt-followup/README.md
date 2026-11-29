# Authorized sanitizer-debt repair

The user authorized investigation and repair after the initial incomplete C3.2
gate. Original failed full-suite and unchanged-main control evidence is retained
in `../verification/`. This follow-up does not erase those observations.

## Text examples

The existing ABI returns owned storage and already exposes `flow_text_dispose`.
The two examples omitted final-owner cleanup. They now dispose each returned
value after its last use. The three test policies authorize exactly that existing
capability. This is example lifetime repair, not automatic compiler cleanup or
promotion of the later ownership-enforcement/forwarding experiment.

## Allocation-fault tests

Both tests deliberately throw before any CUDA operation, but previously loaded
host `libcudart.so.12`/`libcublas.so.12`. The supplied standalone control loads and
closes those libraries without Lyraform code: both closes return zero, yet LSan
reports 2,469,904 bytes in 25,703 allocations on this host. This is host-library
allocation behavior, not evidence that Lyraform failed to close its handles.

The fault tests now load private test-only libraries through the same production
`dlopen` path. Constructors/destructors record both acquisitions and exactly one
close per handle. The expected error code, empty stdout and JSON-only diagnostic
checks remain. No CUDA symbols are provided: reaching device execution would fail.
Normal CUDA executables retain their original providers; no runtime suppression,
provider behavior change, sanitizer exclusion or diagnostic filtering was added.
This proves allocation-failure unwinding, not CUDA execution or driver leak freedom.

The five formerly failing tests pass with ASan/UBSan and leak detection enabled.
Final whole-suite/fresh-checkout results are recorded in the parent report.

## Reproduce host-library control

```sh
clang++ -fsanitize=address,undefined -fno-omit-frame-pointer -g cuda-load-control.cpp -ldl -o /tmp/cuda-load-control
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 /tmp/cuda-load-control
```

Run outside a ptrace-based sandbox. It requires the host CUDA libraries; the
observed leak totals are host-specific, not portable assertions. The repaired
fault tests do not require those libraries or a GPU.
