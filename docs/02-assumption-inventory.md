# Assumption inventory (template)

Copy this file to `work/assumptions.md` and fill it in from the code.

## Categories

| Code | Category | Example | Typical enforcement |
|---|---|---|---|
| I | State invariant or step property | cum never decreases; a finished order never becomes live again | spec invariant, `check_invariants()`, `contract_assert` |
| P | Caller precondition | at most one request in flight per order | contract on the handler or send path; guard on the spec action |
| E | Environment assumption | trades and confirmations arrive on one ordered stream | environment switch in the spec; journal check |
| X | Cross-thread or TX contract | the RX thread never reads main-owned state; the TX record is the complete input to encryption | code structure; RX-side checks; tests |
| L | Liveness | every request is answered or times out | temporal property in the spec; runtime timeout monitor |

## Table

| ID | Cat | Statement | Relied on at | Enforced at | Planned enforcement | Status | Source / notes |
|---|---|---|---|---|---|---|---|
| A1 | | | `path:line`, ... | `path:line` or none | spec / contract / test / monitor / journal | enforced / unenforced / environment / unknown / false | |

- **enforced**: the code checks or guarantees it (cite where).
- **unenforced**: the code relies on it but nothing checks it.
- **environment**: about the exchange, network or gateway; needs an exchange
  document, journal evidence or the engineer's confirmation.
- **unknown**: can't be determined yet; there is a matching open question.
- **false**: shown not to hold. This is a finding; record it in `work/findings.md`.

## Rules

- One statement per row, precise enough to write as a TLA+ formula or a C++
  assert.
- Cite every place that relies on the assumption, not just one.
- Environment assumptions need a source.
- Use the same ID in the spec (comment), the contracts and the tests, so a
  grep finds every place it matters.
