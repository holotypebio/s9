#!/usr/bin/env python3
"""Check that a re-dressed Auspice JSON differs from its archived source only where intended.

Passes when, after dropping the --drop-node-attr-prefix node attributes from the archived tree:
- `version`, `tree` and `root_sequence` are equal (parsed, so key order and number formatting are
  checked too, by comparing the compact serialization of each);
- `meta.genome_annotations` is equal;
- the re-dressed tree has no node attribute with a dropped prefix;
- the output has no top-level key the archive lacks.

Writes a JSON report (node, tip and mutation counts) and exits nonzero on any difference.
"""

import argparse
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from redress_auspice import strip_node_attrs  # noqa: E402


def counts(tree):
    nodes = tips = nuc = aa = 0
    stack = [tree]
    while stack:
        nd = stack.pop()
        nodes += 1
        kids = nd.get("children", [])
        tips += not kids
        muts = nd.get("branch_attrs", {}).get("mutations", {})
        for gene, ms in muts.items():
            if gene == "nuc":
                nuc += len(ms)
            else:
                aa += len(ms)
        stack.extend(kids)
    return {"nodes": nodes, "tips": tips, "nuc_mutations": nuc, "aa_mutations": aa}


def compact(x):
    return json.dumps(x, separators=(",", ":"))


def check(archived, redressed, prefixes):
    """Return (problems, report)."""
    problems = []
    dropped = strip_node_attrs(archived["tree"], prefixes) if prefixes else 0
    for key in ("version", "tree", "root_sequence"):
        if compact(archived.get(key)) != compact(redressed.get(key)):
            problems.append(f"{key} differs")
    if compact(archived["meta"]["genome_annotations"]) != compact(redressed["meta"]["genome_annotations"]):
        problems.append("meta.genome_annotations differs")
    if prefixes and strip_node_attrs(redressed["tree"], prefixes):
        problems.append("re-dressed tree still has dropped node attributes")
    extra = set(redressed) - set(archived)
    if extra:
        problems.append(f"unexpected top-level keys: {sorted(extra)}")
    report = {"dropped_node_attrs": dropped, **counts(redressed["tree"])}
    return problems, report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--archived", required=True)
    p.add_argument("--redressed", required=True)
    p.add_argument("--drop-node-attr-prefix", action="append", default=[])
    p.add_argument("--report", required=True)
    a = p.parse_args()

    archived = json.load(open(a.archived))
    redressed = json.load(open(a.redressed))
    problems, report = check(archived, redressed, a.drop_node_attr_prefix)
    report["ok"] = not problems
    report["problems"] = problems
    with open(a.report, "w") as fh:
        json.dump(report, fh, indent=1)
        fh.write("\n")
    if problems:
        sys.exit(f"{a.redressed}: " + "; ".join(problems))
    print(f"{a.redressed}: tree, root sequence and annotations unchanged ({report})", file=sys.stderr)


if __name__ == "__main__":
    main()
