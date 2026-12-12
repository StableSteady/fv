// TEMPLATE. Replays every (before, fact) -> after case generated from the TLA+
// model through the real step() function. It does not compile until the TODOs
// are filled in for this codebase.
//
// Cases come from tools/extract_step_cases.py (JSON). This template reads them
// with nlohmann/json; use whatever JSON reader the codebase already has, or
// have the extractor emit a .inc file instead.
//
// Build this as a test binary only. Nothing here belongs in production code.

#include <cstdio>
#include <fstream>
#include <set>
#include <string>
#include <vector>

#include <nlohmann/json.hpp>

// TODO: the OMS headers for the order state, the fact record main pops from
// the RX queue, and the function main uses to apply a fact to order state.
// #include "..."

using json = nlohmann::json;

// TODO: build a concrete order state from the model's abstract view. Set every
// field the view names; give every other field the value a freshly created
// order has, so results can't depend on leftovers.
static OrderState concretize(const json& view);

// TODO: build the concrete fact from the model's fact record.
static Fact to_fact(const json& fact);

// TODO: the abstraction function. Return exactly the keys the model's view
// has, applying the same rules as the extractor's --only-if / --flatten
// options, so the comparison is exact.
static json abstract(const OrderState& s);

// TODO: the fail-safe contract for facts the model says cannot arrive in a
// state. For example: state unchanged and an anomaly reported. Return true if
// the code honoured it.
static bool took_fail_safe_path(const json& before, const OrderState& after,
                                const StepResult& result);

int main(int argc, char** argv) {
    const char* path = argc > 1 ? argv[1] : "spec/step_cases.json";
    std::ifstream in(path);
    if (!in) {
        std::fprintf(stderr, "cannot open %s\n", path);
        return 2;
    }
    const json cases = json::parse(in);

    int failures = 0;
    std::set<std::string> known;   // (before, fact) pairs the model allows
    std::vector<json> befores, facts;
    std::set<std::string> seen_before, seen_fact;

    // 1. Every case the model generates must come out exactly as the model says.
    for (const auto& c : cases) {
        OrderState s = concretize(c["before"]);
        step(s, to_fact(c["fact"]));                 // TODO: real entry point
        const json got = abstract(s);
        if (got != c["after"]) {
            ++failures;
            std::fprintf(stderr,
                         "MISMATCH\n  before: %s\n  fact:   %s\n  want:   %s\n  got:    %s\n",
                         c["before"].dump().c_str(), c["fact"].dump().c_str(),
                         c["after"].dump().c_str(), got.dump().c_str());
        }
        known.insert(c["before"].dump() + "|" + c["fact"].dump());
        if (seen_before.insert(c["before"].dump()).second) befores.push_back(c["before"]);
        if (seen_fact.insert(c["fact"].dump()).second) facts.push_back(c["fact"]);
    }

    // 2. Facts the model says cannot arrive in a given state. The environment
    //    assumptions can be wrong, so the code must fail safe, not corrupt state.
    //    Some combinations may be meaningless (e.g. a fill larger than the
    //    order); filter those here with a comment saying why.
    int impossible = 0;
    for (const auto& b : befores) {
        for (const auto& f : facts) {
            if (known.count(b.dump() + "|" + f.dump())) continue;
            ++impossible;
            OrderState s = concretize(b);
            const StepResult r = step(s, to_fact(f));  // TODO: real entry point
            if (!took_fail_safe_path(b, s, r)) {
                ++failures;
                std::fprintf(stderr, "UNSAFE on impossible fact\n  before: %s\n  fact:   %s\n",
                             b.dump().c_str(), f.dump().c_str());
            }
        }
    }

    std::printf("%zu model cases, %d impossible combinations, %d failures\n",
                cases.size(), impossible, failures);
    return failures == 0 ? 0 : 1;
}
