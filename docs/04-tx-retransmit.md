# TX record and retransmission

## Design, as described

Main encrypts each message and writes it straight into a write-only TX buffer,
rings the doorbell, then forwards a record to the RX thread. Stores after the
doorbell are expensive, so main doesn't write the ciphertext anywhere readable.
The RX thread re-encrypts from the record so it has bytes to retransmit.

## The invariant

Retransmitted bytes must be bit-identical to the originals. Re-encrypting with
the same key, the same IV and the same plaintext gives exactly that. If the
rebuild differs, two different plaintexts have gone out under one IV:

- **The exchange can act on a message main never sent.** If the original
  segment didn't arrive, the exchange decrypts and acts on RX's version, while
  main's state says something else.
- **The encryption is weakened.** Reusing the keystream leaks the XOR of the two
  plaintexts, and if GCM tags are in use that is enough to recover the GHASH
  key and forge messages.

Only a retransmission exercises this, so a broken rebuild can go unnoticed for
months. The typical way to break it: someone adds a field that main fills at
send time (a timestamp, a sequence field, a template change), and RX's rebuild
doesn't know about it.

## Checks (none of them add stores on main)

1. **The record is the complete input, by construction.** The hot path encodes
   the message from the record itself (kept in registers or a private hot
   line), so anything on the wire must be in the record. Values main fills at
   send time, the IV index included, go in explicitly; RX never recomputes them.
2. **One function, called from both threads:** `seal(template, record) -> bytes`.
   If the hot path uses a fused or specialised version, CI compares the two on
   random records and IV indices.
3. **Compare every message at runtime, on the RX thread.**
   - If the pipeline computes the GCM tag, copy it (or its first 8 bytes) into
     the record line main already writes. RX compares it with the tag from its
     own rebuild; matching tags under the same key and IV mean matching bytes.
   - Without a tag, a CRC32C over the ciphertext does the same job, if main
     still has it in registers after the doorbell (a few dozen cycles and a
     4-byte store).
   - On a mismatch, mark that byte range as never to be retransmitted and raise
     an alert. If it ever needs retransmitting, drop the session rather than
     send different bytes under a reused IV.
4. **Check for gaps.** Put the IV index and the TCP sequence number in every
   record, so RX can assert `iv == last_iv + 1` and `seq == last_end`. That
   catches any path that writes the TX buffer without forwarding a record,
   whose bytes RX could then never retransmit. Structural guard: one function is
   the only writer of the TX buffer, and it always forwards the record.
5. **Exercise retransmission on purpose.** Drop a small fraction of TX segments
   in test sessions so the retransmit path runs every day. If there is a tap on
   the TX link, compare captured payloads against RX's rebuild nightly; that
   checks the whole chain at no cost to main.

Notes
- The rebuild doesn't have to be immediate. Retransmit timers run in
  milliseconds, so RX can rebuild after draining inbound messages and keep
  re-encryption off inbound latency.
- Main also gets an order-level backstop, off the hot path: confirmations carry
  the order's price and quantity back, so checking that they match what main
  sent catches a divergent retransmission even if everything above missed it.
- None of this is in the order model. It is two single-threaded functions plus
  a property of the channel between them.
