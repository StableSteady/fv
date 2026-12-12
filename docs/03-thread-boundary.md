# Thread boundary: facts, not decisions

## Principle

The RX thread produces facts; the main thread makes decisions. As long as that
holds, the RX thread plus the queue behave like a longer wire between the
exchange and step(). The model already lets the wire delay any message by any
amount, so the order model needs no thread of its own for RX.

This is also roughly where offloading stops paying off. Once main receives a
fully digested record that fits in one cache line, its cost per fact is mostly
pulling that line from the RX core, plus the order-slot line. Moving more work
to RX can't remove that.

## What may run on the RX thread

Anything computed from the bytes it received plus state that only RX writes:
- TCP receive, reassembly, ACK and retransmit bookkeeping (fed by main's TX
  records)
- decryption (NSE has the member keep separate IV copies for each direction,
  so RX's crypto state is its own)
- framing, message type to enum, endianness and price conversion, range checks
- session-level gap and duplicate handling based on the inbound stream
- finding the order slot: slot and generation decoded from a client tag the
  exchange echoes back; or, when a message only carries the exchange order
  number, a map from exchange ID to (slot, generation) that RX builds only from
  inbound confirmations, sized for a full day and never evicted, so RX never
  needs to know when an order is finished
- fields derived from reference data that is fixed for the session
  (instrument index, lot multiplier, notional)

## What must stay on main

Every read or write of order, risk and position state, and every decision that
needs it: is this fill for a live order, does this reject undo anything, has
this request timed out, is this a duplicate relative to order state.

## Rules that keep the queue equivalent to a wire

1. **One queue for everything order-related, session events included**
   (disconnect, reconnect, logon state). A separate flag or a second queue can
   show main "disconnected" before a fill that arrived ahead of it. A fast
   "session up" flag for the hot path is fine as a hint, as long as the
   transition the order model sees comes through the queue.
2. **One fact per exchange message, and nothing dropped silently.** Don't
   coalesce fills. If NSE's immediate acknowledgement is used, it is its own
   fact; don't fold it into the later confirmation. Malformed or unresolvable
   messages become explicit facts. When the queue is full, RX waits rather
   than drops.
3. **RX never reads main-owned state.** Hints are fine if main validates them;
   a generation check catches a reused slot.
4. **RX uses TX records only for TCP and session bookkeeping and for rebuilding
   bytes to retransmit.** A record can carry order fields, but RX only passes
   them to the encryption function and never interprets them.

## Audit

List every variable written by one thread and read by the other, apart from
the queues. Each must be TCP or session level, have a single writer, only move
in one direction (monotonic), and be used by main only as a hint. Anything else
moves into the queue or gets modelled.

## Example fact record (illustrative, not a requirement)

```cpp
struct alignas(64) Fact {          // written once by RX, read once by main
    uint64_t stream_seq;           // RX's running count of facts forwarded
    uint64_t exch_order_id;
    uint64_t trade_id;             // fills only
    int64_t  price;                // already in internal ticks
    uint32_t slot, gen;            // from the echoed client tag; main checks gen
    int32_t  qty;
    int32_t  exch_cum_qty;         // if the exchange reports it: a free cross-check
    uint16_t kind;                 // Ack, ImmAck, Reject, ..., Fill, Unsolicited,
                                   // Malformed, Unresolved, SessionDown, SessionUp
    uint16_t reason;
    uint32_t pad;
    uint64_t rx_tsc;
};
static_assert(sizeof(Fact) == 64);
```

## Interleaving stamp (needed for trace checking)

Stamp every main-to-RX record with the `stream_seq` of the last fact main
applied, and emit a record for every step on main that changes state,
including local ones such as timeouts. The journal then shows exactly how main
interleaved its sends with the facts it applied, and step() can be replayed
offline bit for bit. The cost is one store into a cache line main is already
writing.

## Concurrency that remains, outside the order model

- **The queues.** Everything above assumes they are correct FIFOs. Check the
  ring once, on its own, under the C++ memory model rather than just x86
  ordering, because the compiler can reorder relaxed operations even when the
  CPU won't. GenMC handles C/C++ under RC11. A ring of capacity 2 with three
  items pushed through exercises both wrap-around and the full case.
- **The TCP and crypto split.** Main owns the TX sequence space and the TX IV.
  Anything sent encrypted must come from main (heartbeats too, if they are
  encrypted), because the exchange advances its IV once per message in stream
  order. Retransmissions resend bit-identical bytes. If RX sends pure ACKs,
  their sequence field can lag bytes main has already sent; the acceptability
  check for zero-length segments in RFC 9293 can make the peer drop them, and
  TCP stacks differ in how strictly they apply it. A small two-thread TCP model
  covers this, and it never needs order state.
