# Open questions

Questions for the engineer that the code alone may not answer. Claude Code adds
to this list, asks, and records answers here and in `work/assumptions.md`.

| # | Question | Why it matters | Answer |
|---|---|---|---|
| 1 | Can an order have more than one request in flight (for example a cancel while a modify is pending)? | Changes the model's shape; most of the hard cases live here. | |
| 2 | Do trades reach main only through the same ordered stream as confirmations, or also from a drop copy or another session? | Several handler behaviours are correct only with one ordered stream. | |
| 3 | Which NSE encryption mechanism is in use, and does the TX pipeline compute the GCM tag? Is it available to put in the TX record? | Decides the per-message retransmit check (tag compare or CRC32C). | |
| 4 | Is NSE's immediate acknowledgement for order messages enabled? | Adds a fact type and new orderings to the model. | |
| 5 | Which fields does main fill at send time (timestamps, sequence numbers, IV index)? Are they all in the TX record? | The record must be the complete input to re-encryption. | |
| 6 | Does main read anything the RX thread writes, other than the queue (flags, TCP fields)? | Every such variable is shared state the model must treat as a hint, or move into the queue. | |
| 7 | Does the RX thread ever transmit (pure ACKs, retransmissions, heartbeats)? Are heartbeats encrypted? | Encrypted sends must come from the thread that owns the TX IV. | |
| 8 | Is there a packet capture or tap on the TX link? | Enables a nightly end-to-end check of retransmitted bytes. | |
| 9 | Which compiler and version build the OMS? | Whether C++26 contracts (GCC 16.1+) are available. | |
| 10 | How are order slots or IDs reused? Is there a generation counter? | Late facts for a reused slot must be detected. | |
| 11 | What happens on disconnect and reconnect: replay, order status download, reconciliation? | Duplicate and missing facts; needs idempotent fill handling. | |
| 12 | Are there timeouts on pending requests, and what happens when a response arrives after one? | Late acknowledgements after a timeout are a classic race. | |
| 13 | What does pre-trade risk reserve while a modify is in flight? | The example showed it must cover the larger of old and new quantity. | |
| 14 | Which code is on the latency-critical path: only order sends, or also applying exchange responses? | Decides where guards and refactors are allowed. | |
