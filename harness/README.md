# C++ conformance test

`step_conformance_test.template.cpp` replays the step() case table generated
from the model (`tools/extract_step_cases.py`) through the real code:

1. For every (before, fact) the model can produce: build the concrete order
   state, apply the fact with the real function, read the state back through
   the abstraction function, and compare with the model's "after".
2. For every (state, fact) pair the model says can't happen: the code must take
   its defined fail-safe path instead of corrupting state.

Filling it in needs three small functions that only this codebase can define:
`concretize` (model view -> order state), `to_fact` (model fact -> the fact
record main applies) and `abstract` (order state -> model view). Keep them in
the test, next to the spec, and review them as carefully as the spec: they
define what "the code matches the model" means.

The test is fast (milliseconds for hundreds of cases), so it can run on every
commit. `tools/ci_verify.sh` runs it via `CPP_TEST_CMD`.
