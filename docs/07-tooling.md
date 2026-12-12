# Tooling

## TLA+ and TLC

- `tools/get_tla_tools.sh` downloads `tla2tools.jar` into `tools/vendor/`
  (Java 11+). The GitHub v1.8.0 release appears to be rebuilt regularly; keep
  the exact jar you validated and point `TLA_TOOLS_URL` (or `TLA_TOOLS_JAR`) at
  it, so CI and every developer run the same TLC. The example results were
  produced with a build dated 2026-12-11
  (sha256 `f2f243b0a8207e164e7291ef14d0c1fae7be9c7ff00f3b613a72fc407ac4e22a`).
- `tools/tlc.sh SPEC CFG [args]` runs TLC with `-noGenerateSpecTE` (otherwise
  TLC writes `*_TTrace_*` files next to the spec for every violation) and a
  temporary state directory.
- Useful TLC options: `-workers 1` gives deterministic, shortest
  counterexamples; `-dump dot,actionlabels FILE` writes the state graph with
  action names on edges (needed by the case extractor). Configs used in CI
  should set `CHECK_DEADLOCK FALSE` when the model legitimately stops.
- `tools/run_matrix.py`: runs each environment x variant from a `matrix.json`,
  compares with `expect`, writes counterexamples showing the variables that
  changed at each step. Exits non-zero on an unexpected result.
- `tools/extract_step_cases.py`: turns state graphs into the step() case table.
  Exits non-zero if a (state, fact) pair has more than one outcome, which means
  the view is missing a variable or the spec is non-deterministic.
- `tools/ci_verify.sh [verify.env]`: the whole pipeline. See
  `example/verify.env` for the settings.

## Alternatives considered

- **P** (https://github.com/p-org/P): reads like a programming language with
  event handlers per state, which may be easier for the team to maintain. Its
  checker explores message and failure interleavings systematically. PObserve
  checks service logs against P specifications.
- **Quint** (https://github.com/informalsystems/quint): a friendlier syntax over
  TLA+ semantics. `quint run --mbt` emits traces annotated with the action
  taken and the nondeterministic choices, convenient for model-based testing,
  but `quint run` samples randomly rather than checking every state.
- **Proving the C++ itself correct** (deductive verification): not worth it for
  template- and intrinsic-heavy low-latency code. The model plus the
  conformance test gives most of the value.

## Memory-model checking for the queues

- GenMC (https://plv.mpi-sws.org/genmc/) model-checks concurrent C/C++ under
  RC11 and related memory models. Write a bounded client: a capacity-2 ring,
  one producer pushing three items, one consumer popping them.

## References

- Validating traces of distributed programs against TLA+ specifications
  (Cirstea, Kuppe, Loillier, Merz): https://arxiv.org/abs/2404.16075
- eXtreme Modelling in Practice, MongoDB (TLA+ with C++; test-case generation
  from the model worked, trace checking against a very abstract spec did not):
  https://arxiv.org/abs/2006.00915
- Smart casual verification of CCF (TLA+ trace validation on a C++ system):
  https://arxiv.org/abs/2406.17455
- TLC state graph dumps: https://docs.tlapl.us/using:generating_state_graphs
