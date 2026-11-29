# C3.2 — bounded numeric, refinement and record integration

Date: 2026-11-29. Selected mission:
[bounded values integration](../tasks/lyraform-v030-c3-2-values-integration.md).
Target release v0.30; this does not bump the version or merge main.

## Baseline and integration order

Canonical main, fetched origin/main and the C3.1 integration branch were all
`b50534c380879a5a70a77ed5c1dd442bfc4142bd`. The protected experiment remains at
`be190a94daa18678da58d19e66537dfae10bdf04` plus its existing uncommitted C1/C2
and other experimental work. No experiment history, PR, main branch or previous
checkpoint was changed.

C3.1's checkpoint explicitly recorded a prerequisite conflict; it contained no
promoted correctness implementation. This candidate therefore extracts the bounded
value prerequisites together with the five reviewed C1 admission relationships.
It does not claim that those relationships were already implemented on the base.
The branch is `integration/v030-c3-numeric-record-refinement`, in the isolated
`worktrees/v030-c3-values` worktree. Exact reviewed input hashes are preserved in
[authority-inputs.json](../reports/2026-11-29-v030-c3-2/authority-inputs.json).
All 32 protected C1/C2 input hashes matched during this mission.

## Selected law and implementation boundary

The reviewed C2 classifications, not experiment execution alone, select ADR 0052
and bounded ADR 0068 ordinary values/construction, ADR 0071 explicit source widths,
ADR 0072 explicit value-preserving conversions, ADR 0074 division/quotient, and
ADR 0075 binary64. Numeric implementation was extracted from the experimental
checkpoint `e9524fc38fbabb7dd6bd8bb7008246d1fb7a4514`; the C1 working-tree evidence
provides the additional admission relationships. Mixed foundational commit
`33e12bbaef6438187be7bf46713cb37b15490699` was not merged or cherry-picked.

- Numeric: admitted explicit `int32`/`int64` identities; bare source `int` refused.
  Backend i32/i64 representations and explicit ABI types remain distinct from
  source types. Selected unsigned ABI carriers do not establish general unsigned
  source-language families. Explicit typed initialization must prove conversion
  authorization and exact representability. Unproved width/range or implicit
  conversion is refused; no general overflow route is introduced.
- `/` produces float64; `div` truncates integer quotient toward zero; `%` retains
  dividend-sign remainder. Integer zero divisors and minimum/-1 overflow are
  refused. Unproved integer safety remains refused in this slice, including graph
  receivers lacking the excluded later runtime route. Floating division follows
  binary64 exceptional-value law instead of integer refusal rules.
- Floating: finite source literals, bounded binary64 operations/comparisons,
  nearest/ties-even rounding, signed zero, arithmetic infinities and NaNs. No NaN
  payload identity, extra precision, implicit mixed integer-width conversions or
  source aliasing of ABI `c_double` is claimed.
- Refinement: declaration/predicate identity, bounded static integer construction,
  literal arguments/returns, assignment checks, finite/nested field refinement,
  and C1 unchanged-parameter/local/return forwarding. Conservative written-binding
  exclusion and all-path producer checks remain. There is no general serialized
  mutation-epoch calculus, implication/conjunction inference, or runtime guard law.
  A stored Boolean is not continuing evidence.
- Records: complete finite scalar/nested construction; nominal field/type identity;
  independent value copies; parameter/return/projection support; replacement by
  constructing another value. Executable record admission remains bounded to the
  existing single-target form. Untargeted record declarations can retain inspection
  facts without becoming executable. Whole-binding overwrite experiments and
  member/index mutation are not promoted.

The five C1 relationships are present in shared admission: callable identity/arity/
type and result boundaries; read availability across operand forms; early unsupported
placement refusal; retained guard predicate reference integrity; and bounded
refinement continuity. Guard reference integrity proves no predicate truth.
Flowbind, Flowparallel and Flowoptimize gain no independent source validator.

## Extraction corrections and exclusions

The cross-field-invariant prototype was deliberately excluded. Replaying archived
`B_refined_box.flow` then exposed main's structural record parser skipping its
unrepresented clause and producing a ready plan. The candidate now refuses unknown
record-body clauses using the existing structural diagnostic mechanism. This is
an extraction safety correction, not acceptance of invariant syntax or semantics.
The unchanged archived probe is retained as a regression and fails before a frontend
bundle/ready plan exists.

The existing source-graph validator receives only recognition of int32/int64
carriers needed to preserve numeric identity. No graph identity, policy, scheduling
or runtime route is added. Internal range arithmetic uses the same compiler 128-bit
integer extension through a named internal typedef to avoid new pedantic warnings;
this is neither a source type nor an ABI carrier.

Excluded: cross-field record invariant execution, owned-response/disposition-response
extension, provider Text cleanup/one-hop extension, Graph v3, disposition/policy
expansion, runtime bridges, scheduling, general generics/aliasing/member mutation,
v0.31 admission designs, governance migration, C5 reconstruction and version bump.
Legacy parser/runtime remains an oracle; its acceptance is not canonical evidence.

## Artifact impact

Ordinary-record catalogs, operands and bounded execution metadata are preserved
through shared validators and existing stages. C1 retains guard predicate declaration
records plus scope/function identity on source coverage rows. Guard-bearing artifacts
without required retained declarations are refused, not assigned invented evidence.
TinyVM adds existing experimental F64 carrier 6 and floating/remainder opcodes 25–30;
existing numeric identifiers remain unchanged. No global artifact-version migration
or historical proof upgrade is performed. Refinement predicate checking and evidence
reuse remain producer-side admission obligations; later artifacts use the accepted
base-carrier projection. Artifact consistency is not an independently checkable
certificate of predicate truth. This slice adds no general proof-carrying schema.

## Compatibility and experiment comparison

Active numeric fixtures are migrated by the already reviewed width/carrier decisions.
Where dynamic arithmetic intentionally uses an ABI carrier, tests state `c_int` or
`c_long`; they do not relabel it as proven source int32 arithmetic. Existing implicit
ABI-width comparisons in flowcat are made explicit. Pager tests now demonstrate
bounded semantic refusal for unproved division, not runtime paging success. The
later graph failure route that can change that boundary remains excluded.

The ten unchanged KISS replay inputs and hashes are inventoried in
[replay-inputs.json](../reports/2026-11-29-v030-c3-2/replay-inputs.json). Historical
outputs were not substituted for current executions.

A fresh probe of `if record.value == 7` reaches the valid semantic/backend boundary
but LLVM reports `unsupported structured branch condition`. This reproduces both
in this candidate and the pre-existing C1 experimental build. Projecting into a scalar
local first executes correctly. The comparison used existing experimental binaries,
not a fresh experimental rebuild; the exact probe and stage outcomes are retained
[here](../reports/2026-11-29-v030-c3-2/direct-member-condition-parity.json).
No missing semantic primitive is inferred from this backend limitation.

## Final verification and candidate revision

Implementation/test commit: **`0f6c15d5df1d0043c9ca73e0b15404cbfed6ec2c`** on
`integration/v030-c3-numeric-record-refinement`. The follow-up checkpoint commit
contains documentation/evidence only. Canonical main remains
`b50534c380879a5a70a77ed5c1dd442bfc4142bd`. No push, merge or v0.30 publication.

| Gate | Current evidence |
|---|---|
| Igor doctor / check / build | PASS, including fresh checkout; 203 registered tests |
| GCC 13.3.0 full suite after debt repair | 203/203; 74.54 seconds |
| Clang 18.1.3 full suite after debt repair | 203/203; 67.84 seconds |
| Clang ASan + UBSan, leak detection enabled | 203/203; 205.89 seconds |
| Fresh worktree/empty GCC build at the implementation commit | 203/203; 74.65 seconds; clean worktree after tests |
| Focused C3.2/C1 suites | 16/16 before debt follow-up; included in all subsequent full suites |
| Formerly failing sanitizer tests after repair | 5/5; 3.60 seconds |
| Valgrind 3.22.0 value paths | 24/24 clean stages/applications |
| Additional repaired native Text applications under Valgrind | 2/2; zero errors, zero live bytes at exit |
| AST / symbol / frontend goldens | 28/28, 14/14, 8/8; compiler unchanged by debt follow-up |
| Projection determinism | 16 byte-identical runs with four workers |
| Protected experiment C1/C2 input hashes | 32 checked, zero mismatches |
| Diff hygiene | PASS |

Build tooling: CMake 3.28.3, Ninja 1.11.1. Combined sanitizer flags were
`-fsanitize=address,undefined -fno-omit-frame-pointer -g`, with
`ASAN_OPTIONS=detect_leaks=1:halt_on_error=1` and
`UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1`. No suppression or leak-detection
exclusion. The existing unused `json_escape` warning appears twice in the fresh
build's graph CUDA translation unit; no new warning was introduced. ConfigResolve
remains disabled without its separately supplied external root.

The fresh worktree contains only committed inputs and uses an initially absent
build directory. It does not borrow experiment files, generated artifacts or
untracked regression inputs. Exact commands, normalized logs and hashes are in
[verification.json](../reports/2026-11-29-v030-c3-2/verification.json) and the
[reproduction notes](../reports/2026-11-29-v030-c3-2/README.md).

This supports the bounded C3.2 review gate, not language maturity, general memory
correctness, external CUDA-library leak freedom, or release acceptance.

## Initial verification — historical failed attempt

Before the authorized debt follow-up, the candidate was uncommitted and the
full leak-enabled ASan/UBSan run passed 198/203 tests. All five failures reproduced
in an independent build of unchanged canonical main:

- `text_runtime_boundary`: 36 bytes in two allocations;
- `text_recovery_boundary`: 9 bytes in one allocation;
- `tinyvm_runtime_text_parity`: 36 bytes in two allocations on the LLVM leg;
- both Flowparallel allocation-fault tests: valid error JSON followed by leak
  diagnostics, causing JSON checks to fail.

That attempt stopped without a commit or fresh-checkout acceptance. Its exact
counts and input hashes remain in
[initial-verification.json](../reports/2026-11-29-v030-c3-2/initial-verification.json)
and [initial-candidate-payload.json](../reports/2026-11-29-v030-c3-2/initial-candidate-payload.json).
The sandbox's initial ptrace/LSan failure is not acceptance evidence. The real
failure and later successful sanitizer runs execute outside that tracing sandbox.
Baseline reproduction was not treated as a waiver.

## Authorized verification-debt repair

The user authorized paying the sanitizer debt after reviewing the initial gate.
The existing Text runtime ABI already requires final-owner disposal. Two examples
omitted it; they now call the existing `dispose` capability after last use, with
matching test policy authorization. No compiler or runtime ownership semantics
were added. General enforcement/forwarding and owned-response extensions remain
excluded.

The two allocation-fault tests loaded host CUDA libraries before their intentional
`bad_alloc`. A standalone control containing no Lyraform code reproduces the LSan
report while both `dlclose` calls return zero. Those tests now load private test-only
libraries through the unchanged production load/unwind path and assert both opens
and exactly one close per handle. Expected refusal codes and JSON-only output
checks remain intact. This isolates the intended test without suppressing sanitizer
reports. Hardware CUDA execution and third-party library leak freedom are not
established by these fault tests.

The five repaired tests pass with leak-enabled ASan/UBSan; both Text applications
also pass Valgrind with zero errors and zero bytes live at exit. The full sanitizer
suite passes **203/203 in 205.89 seconds**, with the original halt-on-error and
leak-detection settings. Original failures and the standalone control remain
preserved in the [debt evidence](../reports/2026-11-29-v030-c3-2/debt-followup/README.md).
Final GCC/Clang and fresh-checkout results are recorded above and in `verification.json`.

## Files and focused evidence

Every candidate file and its obligation is listed in
[promoted-files.json](../reports/2026-11-29-v030-c3-2/promoted-files.json).
The name denotes proposed promotion, not completed integration. Content hashes for
implementation/tests/fixtures are in
[candidate-payload.json](../reports/2026-11-29-v030-c3-2/candidate-payload.json).
The manifest covers the full proposed integration delta from canonical main, including evidence files.

Core changes are in Flowanalyst source fact/admission production, shared
Flowcontracts numeric/record/callable/guard validation, the structural frontend,
Flowlower's bounded execution plan, and TinyVM carrier/opcode/lowering support.
Fixtures and ABI examples require reviewed width migration; AST/symbol/frontend
goldens track those structures. No production implementation changes were made to Flowbind,
Flowparallel, Flowoptimize or the provider Text runtime; Flowparallel test infrastructure
was repaired under the follow-up authority.

Focused C1 evidence: four positive programs execute natively and on TinyVM;
16 invalid sources and 14 hostile artifacts refuse, plus the historical member
placement witness. Callable tests add seven dual-backend positives, 11 type
refusals, an arity refusal and the shadowed-name control. Initialization tests
add seven dual-backend positives and 15 refusals. Conversion coverage contains
10 positives, 19 negatives and 41 hostile boundaries, with O0/O2 native and TinyVM
full-value comparisons. Explicit-width coverage has six negatives and 29 hostile
artifacts. These counts belong to separate suites and are not summed as unique
source programs.

The KISS replay executes six positive inputs on both backends, refuses three
semantically, and refuses the unsupported record invariant structurally. Record
catalog tests also inspect deliberately non-executable records: 24 shape, 64 scalar
type, 12 finiteness/purity cases, preservation across four stages and 48 hostile
catalog mutations. These inspection counts do not imply runtime support.

## Experiment to candidate comparison

| Family | Experimental evidence used | Current candidate result |
|---|---|---|
| Integer widths | ADR 0071 and explicit-width suite | Focused positive/refusal/hostile checks pass |
| Division/remainder | ADR 0074 and numeric suites at e9524fc | Both backends pass bounded division/remainder tests; later graph failure route excluded |
| Floating | ADR 0075 exceptional/precision suite | Binary64, signed-zero and ties-even tests pass |
| Record construction | C1 record admission and preserved KISS inputs | Finite single-target construction/calls execute; invalid types/fields refuse |
| Record value behavior | ADR 0052/0068 and record operands | Independent copy/reconstruction witnesses pass; whole-binding overwrite extension excluded |
| Refinement admission | Preserved construction/assignment/function/field tests | Valid cases pass; invalid assignments/returns/fields refuse |
| Refinement continuity | C1 unchanged forwarding/return witnesses | C1 suite passes; general propagation not claimed |

The direct-member branch-condition backend limitation is shared with the cached
experimental build as described above. Unknown record-body clauses now refuse
structurally rather than silently disappearing after the invariant prototype was
excluded. This extraction correction requires human review. Initial sanitizer failures
were reproduced baseline debt; the follow-up repaired examples and isolated fault
tests without promoting experimental ownership enforcement. Historical totals or archived output were not reused as current proof.

## Reproduction

From an integration checkout, choose separate empty build directories:

```sh
LYRAFORM_BUILD_DIR=/tmp/lyraform-c3-2-gcc ./igor doctor
LYRAFORM_BUILD_DIR=/tmp/lyraform-c3-2-gcc ./igor check
LYRAFORM_BUILD_DIR=/tmp/lyraform-c3-2-gcc ./igor build
LYRAFORM_BUILD_DIR=/tmp/lyraform-c3-2-gcc ./igor test
python3 tools/test-consolidation-c3-2-replay.py --build /tmp/lyraform-c3-2-gcc
python3 tools/test-consolidation-c3-2-memory.py --build /tmp/lyraform-c3-2-gcc --output /tmp/lyraform-c3-2-valgrind
```

For Clang use a separate CMake tree with `-DCMAKE_C_COMPILER=clang` and
`-DCMAKE_CXX_COMPILER=clang++`. For combined ASan/UBSan add
`-fsanitize=address,undefined -fno-omit-frame-pointer -g` to both C/C++ flags.
Run build and tests sequentially within each tree. The legacy ABI test dependency
copy must not run concurrently between trees; see the existing verification guide.

## Remaining limits and review gate

This is bounded value integration, not language maturity or v0.30 publication.
Current-status/manual/source-form reconstruction remains C5 work. No new syntax,
proof authority or runtime failure mechanism is authorized by the findings.
No C3.3 work or main integration follows automatically.

CONSOLIDATION GATE C3.2:
WAITING FOR HUMAN REVIEW
