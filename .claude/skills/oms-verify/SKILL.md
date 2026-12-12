---
description: Continue the OMS order-state verification work in the verification kit. Reads the kit's STATUS.md and carries out the next phase (or the phase number given), then stops for review.
---

# Continue the OMS verification work

1. Find the kit root: the nearest directory above this skill that contains
   `STATUS.md` and `CLAUDE.md` (normally `verification/` in the OMS repository).
2. Read the kit's `CLAUDE.md`, `STATUS.md` and `docs/01-plan.md`. Follow the
   ground rules in `CLAUDE.md`, in particular: everything in the model comes
   from this codebase, `example/` is invented, and the hot path is not touched
   without approval.
3. Phase to work on: $ARGUMENTS. If that is empty, take the first phase in
   `STATUS.md` that is not done. If the previous phase is waiting for review,
   ask the engineer whether it was approved before starting the next one.
4. Do that phase as described in `docs/01-plan.md`, writing outputs where the
   plan says.
5. Before stopping: update `STATUS.md` (phase state, open findings, one line in
   the session log), add new questions to `docs/08-open-questions.md`, and give
   the engineer a short summary: what was done, what was found, what needs
   their decision.
