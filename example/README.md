# Example (invented)

**This model is not derived from any real code.** It is a generic order
lifecycle (new order, ack or reject, partial fills, modify, cancel, the
exchange cancelling on its own) written to show the method end to end. Its
states, messages and handler rules are made up. Nothing here is a fact about
the real OMS.

What it demonstrates:
- The RX thread and its queue folded into the exchange-to-main channel.
- Environment assumptions as constants (`TradesOnSeparateStream`,
  `AllowUnsolicitedCancel`).
- Deliberately broken handler variants (`Bug*`) that prove the properties
  catch real mistakes.
- A property catalogue: no phantom fills, terminal is true and final,
  cumulative quantity never decreases, exposure never understated, agreement
  once all messages are delivered, every request resolves.
- Generating the step() case table from TLC's state graph.

Files:
- `OmsOrder.tla`, `OmsOrder.cfg`: the model and its base config.
- `matrix.json`: environments x variants, with expected outcomes.
- `results/`: counterexample for every failing combination.
- `step_cases.json`: 150 (state, fact) -> state cases; 55 of them reachable
  only when trades can arrive on a separate stream.
- `verify.env`: settings to run `tools/ci_verify.sh example/verify.env`.

Results (TLC build dated 2026-12-11, about 1 second per run):

| variant | one stream | trades on separate stream |
|---|---|---|
| correct | pass (890 states) | pass (1,057 states) |
| BugCancelRejectSetsLive | FAILS AgreeWhenQuiet (8 steps) | FAILS AgreeWhenQuiet (8 steps) |
| BugModRejectRestoresCum | FAILS AgreeWhenQuiet (8 steps) | FAILS AgreeWhenQuiet (8 steps) |
| BugIgnoreFillsWhenTerminal | pass | FAILS AgreeWhenQuiet (7 steps) |
| BugFilledFromOwnQty | pass | FAILS TerminalIsTrue (7 steps) |
| BugRiskIgnoresPendingModify | FAILS ExposureNeverUnderstated (5 steps) | FAILS ExposureNeverUnderstated (5 steps) |
| assert CumWithinQty | pass | FAILS CumWithinQty (7 steps) |
