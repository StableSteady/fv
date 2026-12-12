# Plan

Every phase ends with a stop for the engineer's review. Update `STATUS.md`
before stopping. Outputs go in `work/` unless noted.

## Phase 0: map the code (read only)

Find and record, with `path:line` for every claim:
- The order-state representation: types, where instances live, lifetime, how
  slots or IDs are reused (generation counters?).
- Every place that writes order state. Is there one apply function, or are
  writes scattered?
- Inbound: every exchange message type handled; where the RX thread parses
  it; the record passed to main; the queue; main's handler for each type. Which
  session or stream each message type arrives on.
- Outbound: every send path (new, modify, cancel, heartbeat, logon, ...),
  its preconditions, the state it sets, what goes into the TX record, and where
  the record is forwarded.
- RX thread: TCP state, decryption, the retransmit/re-encryption path, and
  anything the RX thread transmits itself.
- Cross-thread shared state: every variable written by one thread and read by
  the other, other than the queues.
- Timers and timeouts; disconnect, reconnect and recovery; risk and exposure
  calculations that read order state; journaling.
- Build, test and CI setup; compiler and version.

Output: `work/00-code-map.md`. Done when the engineer can follow every claim to
the code and every unknown is a question in `docs/08-open-questions.md`.

## Phase 1: assumption inventory

- Create `work/assumptions.md` from `docs/02-assumption-inventory.md`.
- For each handler and send path, list what it relies on: state invariants,
  caller preconditions, exchange and environment behaviour, cross-thread
  contracts, liveness.
- Go through `docs/09-hazard-checklist.md` item by item and record how this
  code behaves for each.
- Give each assumption a status: enforced (where), relied on but unenforced,
  environment (needs a source or the engineer), or unknown.

Output: `work/assumptions.md`, updated questions. Done when every entry has an
ID, category, statement, the places that rely on it and its enforcement
status, and the engineer has reviewed the environment assumptions.

## Phase 2: the model

- Write the spec in `spec/` from the code map (structure in
  `docs/05-model-and-conformance.md`):
  - main's view: only the fields that decisions depend on
  - the exchange's actual state
  - one channel per real ordered stream
  - exchange actions allowed by the confirmed environment assumptions
  - send actions with their real preconditions
  - Handle(fact) mirroring each real handler, citing `path:line` in comments
- One constant per environment assumption; one config per realistic environment.
- Properties: adapt the catalogue in `docs/05-model-and-conformance.md`, and
  add one for every state invariant in the inventory.
- Prove the properties bite: add `Bug*` variants for the hazards relevant to
  this code, list them in `spec/matrix.json` with expected outcomes, and run
  `tools/run_matrix.py`.
- Run it. Classify every violation (code bug, spec error, wrong assumption,
  artefact of the bounds) in `work/findings.md`, with the trace.

Output: `spec/*.tla`, `spec/*.cfg`, `spec/matrix.json`, `work/model-notes.md`
(bounds and why they suffice, mapping to code, results), `work/findings.md`.
Done when the configs with the real handlers pass (or every failure is a
reported finding), every `Bug*` variant fails as expected, every modelled
transition cites code, and the run fits in CI.

## Phase 3: conformance test and CI

- Determine whether one deterministic function applies facts to order state.
  If not, propose the smallest refactor that makes one, without changing
  behaviour. Show that hot-path codegen or latency is unchanged, and get
  approval before touching hot-path code.
- Write `spec/verify.env` and generate `spec/step_cases.json`
  (`tools/extract_step_cases.py`, or `tools/ci_verify.sh` and copy the output).
- Implement the C++ test from `harness/`: concretize, to_fact, abstract;
  replay every case; test the fail-safe path for impossible facts.
- Wire `tools/ci_verify.sh` into CI.

Done when the test passes on the current code (or failures are reported as
findings), and a deliberately broken handler makes CI fail. Demonstrate that on
a scratch branch; don't commit it.

## Phase 4: guards in the code

- Contracts tagged with assumption IDs: C++26 contracts if the toolchain has
  them (GCC 16.1+), otherwise a macro of the same shape. Ignored in production
  builds, enforced in test builds. Show production codegen is unchanged.
- Exhaustive `switch` over state x fact, no `default`, with
  `-Werror=switch-enum` (or the team's equivalent) on those files.
- Single writers: order state only through step(); the TX buffer only through
  one send function that always forwards the record. Propose; get approval for
  hot-path changes.
- Propose CODEOWNERS (or equivalent) for the spec, step() and the send function.

## Phase 5: thread boundary and TX retransmission

- Audit the code against `docs/03-thread-boundary.md`; list violations.
- RX contract tests: bytes to facts (differential or fuzz tests of the decoder),
  one fact per message, explicit facts for malformed or unresolved messages,
  session events in the same queue as data.
- TX checks from `docs/04-tx-retransmit.md`: seal() equivalence test, record
  completeness, the tag or CRC comparison on the RX thread, contiguity asserts,
  and a loss-injection test plan.

## Phase 6: journals and runtime

- Propose the interleaving stamp (`docs/03-thread-boundary.md`).
- Offline checker: replay journals through the spec or the step() table, and
  check the environment assumptions against what the exchange actually sent.
- Design a monitor that runs on another core (`docs/06-code-guards-and-runtime.md`).
  Whether a violation alerts or trips the kill switch is the engineer's call.

## Phase 7 (optional)

- Check the SPSC queue once, on its own, under the C++ memory model (GenMC).
- A small model of the two-thread TCP split: sequence, ack and window fields
  shared across threads, pure ACKs from the RX thread, retransmission.
