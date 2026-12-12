# Building the model and binding the code to it

`example/OmsOrder.tla` is a worked example of this structure. It is invented;
use it for the shape, not the content.

## Model structure

- **Main's view**: only the order-state fields that decisions depend on (state,
  quantities, pending requests, anything risk reads). These are the variables
  the C++ abstraction function must produce.
- **Exchange truth**: what the exchange actually holds for each order.
- **Channels**: one sequence per real ordered stream found in the code map.
  Exchange to main through TCP, the RX thread and the queue is one channel; a
  second session or a drop copy is another. Main to exchange likewise.
- **Exchange actions**: everything the confirmed environment assumptions allow:
  accept, reject, partial and full fills, late modify and cancel rejects,
  unsolicited cancels, immediate acknowledgements if used, disconnect, replay.
  Put each optional behaviour behind a constant so TLC shows what depends on it.
- **Main actions**: the send paths with their real preconditions (these are
  caller preconditions and become contracts), and `Handle(fact)` for each fact
  type, mirroring the real handler, with `path:line` in a comment.
- **Time**: timeouts are explicit events.

## Property catalogue (adapt to the real fields)

- No phantom fills: main's cumulative quantity never exceeds the exchange's.
- Terminal is true: if main says filled, cancelled or rejected, the exchange
  agrees.
- Terminal is final (step property): a finished order never changes state.
- Cumulative quantity never decreases (step property).
- Exposure never understated: main's estimate of what can still fill covers
  what can still fill at the exchange, counting the larger of the old and new
  quantity while a modify is in flight.
- Agreement when quiet: once every channel is empty, main and the exchange
  agree on state, quantities and cumulative quantity, and nothing is pending.
- Requests resolve (liveness): every pending request is eventually answered or
  times out.
- Every state invariant in the assumption inventory.

Watch for invariants that hold only in some environments. In the example,
`cum <= qty` held only when trades and confirmations shared one ordered stream.
Record which environments each property holds in.

## Bounds

One or two orders (two whenever anything is shared: exposure, ID maps, slots),
quantities up to 3, one or two modifies, one disconnect. Most interleaving bugs
need very few events. Bound with state constraints rather than caps buried in
actions, and write down the bounds and why they suffice.

## Proving the properties bite

Add `Bug*` constants that switch handlers to known-bad variants (start from
`docs/09-hazard-checklist.md`). List them in `matrix.json` with expected
outcomes per environment and run `tools/run_matrix.py`. A property that no
variant violates is either redundant or wrong.

## Conformance test

1. **Single writer**: order state changes only through a deterministic
   step(state, fact), or an equivalent function, with time passed in as an
   event.
2. **Dump each environment's state graph**:
   `tools/tlc.sh spec/X.tla env.cfg -dump dot,actionlabels env.dot`
   (`tools/ci_verify.sh` does this for every environment in `matrix.json`).
3. **Extract the cases**: `tools/extract_step_cases.py --view ... --apply ...`.
   The fact applied on each edge is the head of its channel in the source state,
   so the spec needs no "last event" variable.
4. **Replay in C++** (`harness/`): concretize the before-state, apply the fact
   with the real function, abstract the result, compare with the model.
   `abstract()` must produce exactly the model's view.
5. **Impossible facts**: for (state, fact) pairs that aren't in the table, the
   code must take its fail-safe path (reject, alert, keep state consistent),
   because environment assumptions can be wrong.
6. **CI regenerates the table** and fails if it differs from the committed one,
   so every spec change shows up as a reviewable diff.

## Checking journals against the model

With the interleaving stamp (`docs/03-thread-boundary.md`), the journal shows
main's exact sequence of sends and applied facts. Replay journals from CI, UAT
and production through the spec or the step() table, offline. The main payoff
is checking the environment assumptions against what NSE actually did. TLA+
trace validation with TLC is one way to do it: https://arxiv.org/abs/2404.16075
