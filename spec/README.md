# spec/

The real model of this OMS goes here (Phase 2), built from the code map and the
assumption inventory, not from `example/`.

Expected contents once Phase 3 is done:
- `<Name>.tla`, a base `<Name>.cfg`
- `matrix.json`: one environment per realistic set of environment assumptions,
  a `correct` variant (the real handlers) and `Bug*` variants, with expected
  outcomes
- `verify.env`: settings for `tools/ci_verify.sh` (copy `example/verify.env`)
- `step_cases.json`: the generated, committed step() case table

Every transition in the spec cites `path:line` in a comment, or an assumption
ID from `work/assumptions.md`.
