# Context

## Why this exists

The OMS is written in C++, built for very low latency, and trades on NSE.
Order-state handling depends on many assumptions that are hard to express in
the code itself. They get violated when someone changes the code without
knowing about them. The aim is to make those assumptions explicit and check
them automatically, so a change that breaks one fails CI instead of failing in
production.

## The system as the engineer described it

Confirm each point against the code in Phase 0; record differences as findings.

**Threads**
- The main thread owns all order state and runs the latency-critical path:
  sub-100 ns, firing at random 10-1000 times a second, with bursts. The thread
  busy-polls and does some idle work between firings.
- The other thread (the "RX thread" in these docs) does TCP receive and keeps
  TCP state, decrypts messages, and extracts fields from them to reduce main's
  work. It hands the parsed messages to main through a queue.

**TX path**
- Main encrypts each message and writes it directly into a write-only TX
  buffer, then rings the doorbell.
- After the doorbell, main forwards a record to the RX thread, which uses it to
  update TCP state.
- Stores after the doorbell are expensive, so main does not write the
  ciphertext anywhere readable. For retransmission, the RX thread re-encrypts
  the message from main's record.
- The encryption pipeline is already optimised; it is out of scope.

**Exchange**, from NSE's published documents (see References)
- Interactive messages are encrypted with AES-256 in GCM mode.
- The member keeps separate IV copies for encryption and decryption. The IV
  has a static part and a dynamic part; the dynamic part changes with every
  message (incremented when encrypting, decremented when decrypting).
- NSE has introduced a newer encryption mechanism "with additional
  authentication", together with an immediate acknowledgement for
  order-related messages, and a mechanism that removes the MD5 checksum.
  Which mechanism and options this OMS uses is an open question.
- The team's copy of the NNF protocol document for each traded segment is the
  authority on message types, fields and sequencing.

## Decisions from the design discussion

- **D1. Verify in layers.** A TLA+ model of the order lifecycle against the
  exchange; a conformance test that binds the real step() to the model; guards
  in the code; runtime checks off the hot path. A model alone does not catch
  someone changing the C++. The conformance link is what addresses the
  original problem.
- **D2. TLA+ and TLC.** The per-order state space is small enough to check
  exhaustively. P (with PObserve for logs) and Quint are reasonable
  alternatives; see `docs/07-tooling.md`.
- **D3. "The RX thread produces facts, main makes decisions."** Under this rule
  the RX thread plus the queue behave like a longer wire, and the order model
  needs no extra concurrency. Rules: `docs/03-thread-boundary.md`.
- **D4. Single writer.** Order state changes only through a deterministic
  step(state, fact): no I/O, no clock reads (time arrives as an event), no
  globals.
- **D5. Retransmitted bytes must be bit-identical to the originals.**
  Re-encryption on the RX thread is fine if the rebuild is exact; that is
  enforced with cheap checks, see `docs/04-tx-retransmit.md`.
- **D6. Nothing added to the hot path in production.** Contracts compile to
  nothing in production builds; runtime checking happens on another core,
  from the journal.
- **D7. Environment assumptions are switches in the model,** so TLC shows which
  handlers depend on which assumption.

## What the example showed (illustration only)

`example/` is an invented model. These results are facts about that example,
not about this OMS. They show the kind of output to expect:

- Common handler mistakes were each caught within 5-8 steps: a cancel-reject
  putting an order back to live, a modify-reject restoring a stale snapshot,
  and risk ignoring a modify in flight.
- Some handlers and asserts were correct only if trades and confirmations
  arrive on one ordered stream: ignoring fills for finished orders, deciding
  "filled" from main's own quantity, and `assert(cum <= qty)`.
- Of the 150 step() cases in the example, 55 were reachable only when trades
  could arrive on a separate stream. Those are the cases where code could
  silently depend on the one-stream assumption.

## References

- NSE FAQ on encrypted data flow (AES-256 GCM):
  https://nsearchives.nseindia.com/web/sites/default/files/inline-files/FAQs_related_to_Encrypted_Data_Flow_2.pdf
- NSE FAQ on the new encryption mechanism (IV structure and handling), April 2026:
  https://nsearchives.nseindia.com//web/mediaattachment/2026-04/FAQs_New_Encryption_of_Interactive_Messages_Apr2026_20260402174548.pdf
- NSE circular: new encryption with additional authentication, immediate acknowledgement:
  https://nsearchives.nseindia.com/content/circulars/CMTR72769.pdf
- NSE circular: new encryption mechanism with MD5 checksum removal:
  https://nsearchives.nseindia.com/content/circulars/COM71599.pdf
- Trimmed NNF protocol, F&O, version 9.51 (encryption chapter):
  https://nsearchives.nseindia.com//web/mediaattachment/2026-11/TP_FO_Trimmed_NNF_PROTOCOL_9.51_20261104171914.pdf
