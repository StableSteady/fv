# OMS order-state verification kit

You are helping formally verify the order-state handling of this team's
low-latency C++ order management system (OMS) for NSE. This kit came out of a
design discussion with the engineer who owns that work. It holds the plan, the
reasoning behind it, tools, and an invented example. Paths below are relative
to this kit's root (the directory containing this file; normally
`verification/` inside the OMS repository).

## Goal

The OMS relies on assumptions about order state that are not written in the
code, and they get broken when someone changes the code without knowing them.
Make those assumptions explicit and machine-checked:

1. Inventory every assumption the order-state code relies on.
2. Model the order lifecycle in TLA+, with the exchange as an adversarial
   environment that may do anything the documented assumptions allow, and
   check it exhaustively at small bounds with TLC.
3. Bind the real code to the model: CI replays every (state, fact) case the
   model produces through the real step() function.
4. Add cheap guards in code (contracts, exhaustive switches, single writers)
   and runtime checks that stay off the hot path.

## Ground rules

- **Derive everything from this codebase.** Every state, message, transition
  and guard in the model must cite the code (`path:line`) or be an assumption
  in `work/assumptions.md` with an ID (A1, A2, ...) and a status. An assumption
  you can't confirm from the code stays `unconfirmed` until the engineer
  confirms it. Never fill a gap with general exchange knowledge, or with the
  example, without marking it as an assumption.
- **`example/` is invented.** It is a generic order lifecycle written to show
  the method. It is not derived from this or any other codebase. Reuse its
  structure, tooling and style of properties. Never treat its states,
  messages, handler rules or results as facts about this system.
- **Leave the hot path alone.** The critical path is sub-100 ns and fires at
  random 10-1000 times a second. In production builds, add no checks, logging,
  stores or branches to anything between the trigger and the TX doorbell, or to
  order-state updates on that path. Verification code runs in tests, CI,
  contract-enabled builds, or on another core. Any refactor of hot-path code
  (for example, isolating step()) must not change behaviour or codegen: show
  before/after disassembly of the affected functions, or the team's latency
  benchmark under the real firing pattern, and get approval first.
- **Back performance claims with evidence from this workload**: disassembly,
  uop/port reasoning, or measurements under the real firing pattern. Don't
  substitute generic advice; ask for numbers you don't have.
- **Stop at the end of every phase** for review: update `STATUS.md`, summarise
  findings and questions, and wait for the engineer.
- **Ask instead of guessing.** Open questions are in
  `docs/08-open-questions.md`. Ask the engineer; record answers there and in
  the assumption inventory.
- **When TLC reports a violation, classify it** (code bug, spec error, wrong
  assumption, or artefact of the bounds) and keep the trace. Never weaken the
  spec to make a real code bug go away. Report code bugs in `work/findings.md`;
  don't change production code to fix them without approval.
- **Keep models small and fast.** Each config should finish in seconds, a few
  minutes at most, so it can run in CI. Write down the bounds and why they are
  enough.
- Work on a branch. Don't push. Don't commit state dumps, `.dot` files or the
  TLC jar.

## Phases

Detail and acceptance criteria: `docs/01-plan.md`. Progress: `STATUS.md`.

0. Map the code without changing it: order state, every writer of it, inbound
   message handling, send paths, the RX thread, queues, TX record,
   retransmission, journaling, timers, recovery.
1. Assumption inventory, using `docs/02-assumption-inventory.md` and the
   hazard checklist in `docs/09-hazard-checklist.md`.
2. The real TLA+ model in `spec/`: one switch per environment assumption, and
   deliberately broken handler variants to prove the properties catch bugs.
3. Conformance: step() as a testable function, generated case table, C++
   replay test, CI.
4. Code guards: contracts tagged with assumption IDs, exhaustive switches,
   single-writer structure.
5. Thread boundary and TX retransmission checks.
6. Journals and runtime: interleaving stamps, trace checking, monitor on
   another core.
7. Optional: the SPSC queue under the C++ memory model; a model of the
   two-thread TCP split.

## What the engineer described (confirm against the code)

Detail and reasoning: `docs/00-context.md`, `docs/03-thread-boundary.md`,
`docs/04-tx-retransmit.md`.

- The main thread owns order state and runs the hot path. It encrypts and
  writes messages directly into a write-only TX buffer, rings the doorbell, and
  afterwards forwards a record to the other thread. Stores after the doorbell
  are expensive.
- The other thread ("RX thread" in these docs) does TCP receive, TCP state,
  decryption and field extraction, and passes parsed messages to main through
  a queue. It re-encrypts sent messages from main's records for
  retransmission, because the TX buffer can't be read back.
- NSE interactive messages are encrypted with AES-256-GCM and a per-message IV.

## Tools

- `tools/get_tla_tools.sh`: fetch `tla2tools.jar` (TLC); needs Java 11+.
- `tools/tlc.sh SPEC CFG [args]`: run TLC without leaving files next to the spec.
- `tools/run_matrix.py`: environments x variants with expected outcomes;
  writes readable counterexamples.
- `tools/extract_step_cases.py`: TLC state graph -> step() case table.
- `tools/ci_verify.sh`: CI entry point, configured by `spec/verify.env`.
- `harness/`: C++ replay test template.
- Worked example: `tools/ci_verify.sh example/verify.env` runs the whole
  pipeline on the invented model in about 15 seconds.
