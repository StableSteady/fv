# Guards in the code and runtime checks

## Hot-path constraints (as described; confirm the current numbers)

- The critical path is sub-100 ns and fires at random 10-1000 times a second,
  with bursts. The thread busy-polls and does some idle work between firings.
- No checks in the production hot path, `[[unlikely]]` or not. The path's cache
  lines can be evicted between firings, and one extra cold line costs tens of
  nanoseconds from L3 or about 100 ns from DRAM: the whole budget.
- Anything main must publish goes after the doorbell. x86 makes stores visible
  in program order, so a store that misses in cache ahead of the doorbell can
  delay it.

## Contracts

- C++26 contracts are available in GCC 16.1 and later (support is marked
  experimental). Enable them with `-fcontracts`; build production with
  `-fcontract-evaluation-semantic=ignored`; test builds use the default
  enforcing semantic. Check the exact flag spelling against the team's
  compiler. On older toolchains, use a macro with the same shape.
- `pre(...)` on handlers for caller preconditions; `contract_assert(...)` for
  invariants. Tag each with its assumption ID.
- Show that production codegen is unchanged for every function touched.

## Exhaustive handling

- A `switch` over state x fact with no `default`, compiled with
  `-Werror=switch-enum` (or the team's equivalent) for those files. Adding a
  state or a fact type then breaks the build everywhere it isn't handled.

## Single writers and ownership

- Order state can be written only through step().
- The TX buffer can be written only through one send function, which always
  forwards the record.
- Use the same assumption IDs in the spec, the contracts and the tests, so a
  grep shows every place an assumption is relied on.
- CODEOWNERS (or equivalent) on the spec, step() and the send function, so
  changes to them get reviewed by someone who knows the assumptions.

## Runtime monitor, on another core

- It reads the journal ring, checks every transition against the model (or the
  step() table) and the invariants, and flags facts the environment model says
  can't happen.
- At 1,000 events a second, bursts included, a dedicated core can afford a full
  check of every event.
- It detects problems; it doesn't prevent them, because it runs microseconds
  after the fact. Whether a violation raises an alert or trips the kill switch
  is the engineer's decision.
- If the journal ring already exists, the hot path does no extra work.
