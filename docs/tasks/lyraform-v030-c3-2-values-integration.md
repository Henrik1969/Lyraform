# C3.2 bounded values integration

Selected by the user on 2026-11-29. Authority: C3.2 only; no merge or C3.3.

## Convergence contract

Extract accepted numeric, finite ordinary-record and bounded refinement implementation
from the protected experiment onto b50534c380879a5a70a77ed5c1dd442bfc4142bd.
The C3.1 branch is at this same commit: its checkpoint is a prerequisite report,
not an implementation. This slice must include the existing C1 admission repairs
required to keep the promoted values safe; it must not claim prior C3.1 completion.

Accepted meaning: ADR 0052, bounded 0068, explicit-width 0071, conversions 0072,
arithmetic 0074 and floating 0075, bounded refinement law and the C1 correctness
relationships reviewed in the C2 ledger. Frontend owns structure; Flowanalyst owns
source facts; shared Flowcontracts validates; lowerers preserve and execute.

Reuse existing experiment implementations and regression harnesses. No new semantic
mechanism. Exclude owned-response, policy, graph/runtime, provider cleanup expansion,
cross-field invariants, generic records, member mutation and v0.31 designs.
Stop dependent work if accepted law requires a new choice.

Positive evidence: explicit-width arithmetic, finite record construction/copy/calls,
refined literals and unchanged forwarding through LLVM and TinyVM. Negative evidence:
wrong signatures/fields, uninitialized reads, violated refinements and member placement.
Hostile evidence: mutated type, predicate, owner and initialization artifacts.

Run focused tests then Igor doctor/check/build/test and applicable Clang, ASan,
UBSan and Valgrind; repeat from a fresh candidate checkout. Any changed result,
ready invalid plan, backend disagreement or unrelated extracted hunk falsifies promotion.
Record exact counts and exclusions in the dated checkpoint. Commit only coherent,
independently green work. No push or main merge is needed for this gate.

## Authorized verification-debt follow-up

After the incomplete gate, the user explicitly authorized finding and paying the
sanitizer debt. Repair existing Text example cleanup and make allocation-fault
cleanup tests independent of host CUDA library allocations. Reuse the current
explicit dispose contract and real dynamic-library close boundary. Do not import
general provider ownership/forwarding or owned-response extensions. Preserve the
failed baseline evidence, rerun full leak-enabled sanitizer and normal gates,
then perform the previously required fresh-checkout verification. No merge.

CONSOLIDATION GATE C3.2:
WAITING FOR HUMAN REVIEW
