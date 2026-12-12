# Hazard checklist

Classic order-state races to look for in the real code during Phase 1. For
each item, record in `work/assumptions.md` what the code does, which assumption
makes it safe (if any), and which property should catch it in the model. Items
marked (example) were demonstrated in the invented model in `example/`; see
`example/results/` for the traces.

| # | Hazard | What to look for in the code | Property that catches it |
|---|---|---|---|
| 1 | Cancel-reject puts the order back to live (example) | The cancel-reject handler sets a live/active state. In the example, the first trace found was an unsolicited exchange cancel crossing main's own cancel. | Terminal is final; agreement when quiet |
| 2 | Modify-reject restores a stale snapshot (example) | "Restore previous order" logic on modify reject that overwrites fills received after the modify was sent. | Cumulative never decreases; agreement when quiet |
| 3 | Fills for finished orders are ignored (example) | Early return for terminal orders in the fill handler. Safe only if every fill precedes the terminal event on one ordered stream. | Agreement when quiet (position) |
| 4 | "Filled" inferred from main's own quantity (example) | Comparing cumulative quantity with main's quantity instead of using the exchange's remaining quantity or status. Wrong if a fill can overtake a modify acknowledgement. | Terminal is true; exposure never understated |
| 5 | Asserting `cum <= qty` (example) | Asserts or checks of that shape. In the example they held only with one ordered stream. | Run the assert as an invariant in every environment |
| 6 | Risk during an in-flight modify (example) | What risk reserves between sending a modify and its acknowledgement. Must cover the larger of the old and new quantity. | Exposure never understated |
| 7 | A cancel-reject is assumed to mean "already terminal" | Asserts or state changes in the cancel-reject handler. With separate streams, the reject can arrive before the fills that caused it. | Agreement when quiet; terminal is true |
| 8 | Fill before the order acknowledgement | "Unknown order" handling for fills; is the fill dropped? | Agreement when quiet |
| 9 | Duplicate fills after reconnect or replay | Idempotency by trade ID (or equivalent). | No phantom fills |
| 10 | A response after a timeout | Timeout marks the request failed; the late ack or fill arrives. | Agreement when quiet; requests resolve |
| 11 | Pending flags never cleared | Late modify/cancel responses on finished orders dropped without clearing the pending request. | Agreement when quiet (nothing pending) |
| 12 | Slot reuse | A late fact applied to a slot reused by a new order. | Generation check; model with two orders |
| 13 | Session events reordered with data | A disconnect flag read separately from the fact queue. | Model session events as facts in the same channel |
| 14 | Retransmitted bytes differ from the originals | Fields filled at send time missing from the TX record. | `docs/04-tx-retransmit.md` checks |
| 15 | Exposure or position double counted | Risk updated in two places (send path and handler). | Exposure never understated; agreement when quiet |
