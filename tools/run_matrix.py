#!/usr/bin/env python3
"""Run TLC over a matrix of environments x variants and summarise the results.

  python3 tools/run_matrix.py --jar tools/vendor/tla2tools.jar \
      --spec spec/Spec.tla --cfg spec/Spec.cfg --matrix spec/matrix.json \
      [--out spec/results]

matrix.json:
  {
    "envs":     {"one stream":  {"set": {"TradesOnSeparateStream": "FALSE"}},
                 "two streams": {"set": {"TradesOnSeparateStream": "TRUE"}}},
    "variants": {"correct":    {},
                 "BugX":       {"set": {"BugX": "TRUE"}},
                 "assert Inv": {"invariants": ["Inv"]}}
  }

"set" overrides constant assignments that already exist in the base cfg (the
script refuses to add new ones, so typos fail loudly). "invariants" adds
invariants to the cfg. Each failing run writes its counterexample, showing the
variables that changed at each step, to the output directory.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tlcvalue import parse_trace  # noqa: E402


def make_cfg(base_text, sets, invariants):
    text = base_text
    for name, value in sets.items():
        text, n = re.subn(rf"(^\s*{re.escape(name)}\s*=\s*)\S+", rf"\g<1>{value}",
                          text, flags=re.M)
        if n != 1:
            raise SystemExit(f"constant {name} must appear exactly once in the base cfg")
    if invariants:
        extra = "".join(f"    {inv}\n" for inv in invariants)
        if re.search(r"^INVARIANTS?\s*$", text, flags=re.M):
            text = re.sub(r"^(INVARIANTS?\s*\n)", rf"\g<1>{extra}", text, count=1, flags=re.M)
        else:
            text += "\nINVARIANTS\n" + extra
    return text


def short(v, limit=120):
    s = json.dumps(v, sort_keys=True, separators=(",", ":"))
    return s if len(s) <= limit else s[: limit - 3] + "..."


def readable(trace):
    lines = []
    prev = None
    for i, (label, state) in enumerate(trace, start=1):
        if not state:
            lines.append(f"{i:3d}. {label}")
            continue
        if prev is None:
            lines.append(f"{i:3d}. {label}")
            for k in sorted(state):
                lines.append(f"       {k} = {short(state[k])}")
        else:
            lines.append(f"{i:3d}. {label}")
            for k in sorted(state):
                if state[k] != prev.get(k):
                    lines.append(f"       {k}: {short(prev.get(k))} -> {short(state[k])}")
        prev = state
    return lines


def slug(text):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text)


def run_one(jar, spec, cfg_text, workers, extra=()):
    with tempfile.TemporaryDirectory() as tmp:
        cfg = os.path.join(tmp, "run.cfg")
        with open(cfg, "w") as fh:
            fh.write(cfg_text)
        t0 = time.time()
        proc = subprocess.run(
            ["java", "-XX:+UseParallelGC", "-cp", jar, "tlc2.TLC",
             "-workers", str(workers), "-noGenerateSpecTE",
             "-metadir", os.path.join(tmp, "states"), "-config", cfg, *extra, spec],
            capture_output=True, text=True, cwd=os.path.dirname(spec))
        return proc.stdout + proc.stderr, time.time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jar", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--cfg", required=True)
    ap.add_argument("--matrix", required=True)
    ap.add_argument("--out", default=None, help="default: results/ next to the spec")
    ap.add_argument("--workers", type=int, default=1,
                    help="1 gives deterministic, shortest counterexamples")
    ap.add_argument("--dump-variant", default=None,
                    help="also dump the state graph of this variant, once per env")
    ap.add_argument("--dump-dir", default=None,
                    help="where to write <env>.dot for --dump-variant")
    args = ap.parse_args()

    spec = os.path.abspath(args.spec)
    jar = os.path.abspath(args.jar)
    base = open(args.cfg).read()
    matrix = json.load(open(args.matrix))
    out = args.out or os.path.join(os.path.dirname(spec), "results")
    os.makedirs(out, exist_ok=True)

    envs = matrix.get("envs") or {"default": {}}
    rows = []
    any_unexpected = False
    for vname, variant in matrix["variants"].items():
        row = [vname]
        for ename, env in envs.items():
            sets = dict(env.get("set", {}))
            sets.update(variant.get("set", {}))
            invs = list(env.get("invariants", [])) + list(variant.get("invariants", []))
            extra = ()
            if args.dump_variant == vname:
                os.makedirs(args.dump_dir, exist_ok=True)
                extra = ("-dump", "dot,actionlabels",
                         os.path.join(os.path.abspath(args.dump_dir), slug(ename) + ".dot"))
            output, secs = run_one(jar, spec, make_cfg(base, sets, invs), args.workers, extra)
            m = re.search(r"([\d,]+) distinct states found", output)
            states = m.group(1) if m else "?"
            if "No error has been found" in output:
                cell = f"pass ({states} states)"
            else:
                err = re.search(r"Error: (.*)", output)
                msg = err.group(1).strip() if err else "TLC did not finish; see log"
                prop = re.search(r"(?:Invariant|Action property) (\w+)", msg)
                what = prop.group(1) if prop else ("liveness" if "Temporal" in msg else msg)
                trace = parse_trace(output) if err else []
                with open(os.path.join(out, slug(f"{ename}__{vname}") + ".txt"), "w") as fh:
                    fh.write(f"{vname} / {ename}: {msg}\n\n")
                    fh.write("\n".join(readable(trace)) + "\n")
                    if not err:
                        fh.write("\n--- TLC output ---\n" + output[-5000:])
                cell = f"FAILS {what} ({max(len(trace) - 1, 0)} steps)"
            expected = variant.get("expect", {}).get(ename)
            if expected is not None and not cell.startswith(expected):
                any_unexpected = True
                cell += f"  [expected {expected}]"
            row.append(cell)
            print(f"{vname:<34} {ename:<22} {cell}  [{secs:.1f}s]", flush=True)
        rows.append(row)

    print()
    print("| variant | " + " | ".join(envs) + " |")
    print("|---|" + "---|" * len(envs))
    for r in rows:
        print("| " + " | ".join(r) + " |")
    sys.exit(1 if any_unexpected else 0)


if __name__ == "__main__":
    main()
