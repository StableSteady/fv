# OMS order-state verification kit

A starting point for having Claude Code formally verify the order-state
handling of a low-latency C++ OMS for NSE, in the real codebase. It captures
a design discussion: the plan, the reasoning, the architecture constraints the
engineer described, tools, and a small invented example that shows the method
end to end.

Nothing here is derived from the real OMS code. The example model in
`example/` is generic and invented, and is labelled as such everywhere.

## Layout

| Path | What it is |
|---|---|
| `CLAUDE.md` | Instructions for Claude Code: goal, ground rules, phases |
| `KICKOFF.md` | The prompt to start the first session |
| `STATUS.md` | Phase checklist that Claude Code keeps up to date |
| `docs/` | Plan, context, design rules, templates, open questions, hazard checklist |
| `example/` | Invented order model, its results and step() case table |
| `tools/` | TLC wrapper, matrix runner, case extractor, CI script |
| `harness/` | C++ replay test template |
| `spec/` | Where the real model goes |
| `work/` | Where Claude Code writes the code map, inventory and findings |
| `.claude/skills/oms-verify/` | `/oms-verify` skill to continue the next phase |

## How to use it

1. Copy this directory into the OMS repository as `verification/`, on a new
   branch. (The spec, tests and CI job should end up living next to the code.)
2. Get the tools: `verification/tools/get_tla_tools.sh` (needs Java 11+ and
   Python 3.9+). If GitHub downloads are blocked at work, put the jar in
   `verification/tools/vendor/` by hand or set `TLA_TOOLS_URL`.
3. Optional: copy `verification/.claude/skills/oms-verify` into the repository's
   own `.claude/skills/` so `/oms-verify` is available as soon as a session starts.
   Otherwise it becomes available once Claude Code has read a file in
   `verification/`.
4. Start Claude Code at the repository root and paste the prompt from
   `KICKOFF.md`.
5. Each phase ends with a stop for your review. To continue, say
   "continue with the next phase" or run `/oms-verify`.

To keep the kit as a separate repository instead, start Claude Code in the OMS
repository with `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1 claude --add-dir
/path/to/kit`, so the kit's `CLAUDE.md` is loaded, and adjust the paths in
`KICKOFF.md`.

## Check the tools work

    tools/get_tla_tools.sh
    tools/ci_verify.sh example/verify.env

This runs the invented model through every environment and variant, compares
the results with the expected ones, regenerates the step() case table and
checks it against the committed one. It takes about 15 seconds.
