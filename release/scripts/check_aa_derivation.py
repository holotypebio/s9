#!/usr/bin/env python3
"""Check that an Auspice tree's amino-acid mutations follow from its nucleotide mutations.

Removes the CDS's amino-acid mutations and root sequence, re-derives them with the phylogenetic
workflow's derive_aa_mutations.py, and requires the tree and root sequences to come back
identical. For the 2026-09-09 trees, this shows the amino-acid annotation is reproducible from the
nucleotide reconstruction by the rules in that script. Exits nonzero on any difference.
"""

import argparse
import copy
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "phylogenetic", "scripts"))
from derive_aa_mutations import derive  # noqa: E402


def strip_cds(d, cds):
    d = copy.deepcopy(d)
    d["root_sequence"].pop(cds, None)
    stack = [d["tree"]]
    while stack:
        node = stack.pop()
        node.get("branch_attrs", {}).get("mutations", {}).pop(cds, None)
        stack.extend(node.get("children", []))
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True)
    p.add_argument("--cds", required=True)
    p.add_argument("--report", required=True)
    a = p.parse_args()

    d = json.load(open(a.input))
    rederived = derive(strip_cds(d, a.cds), a.cds)
    compact = lambda x: json.dumps(x, separators=(",", ":"))  # noqa: E731
    ok = {"tree": compact(rederived["tree"]) == compact(d["tree"]),
          "root_sequence": compact(rederived["root_sequence"]) == compact(d["root_sequence"]),
          "annotation": rederived["meta"]["genome_annotations"][a.cds] == d["meta"]["genome_annotations"][a.cds]}
    with open(a.report, "w") as fh:
        json.dump({"identical": ok, "ok": all(ok.values())}, fh, indent=1)
        fh.write("\n")
    if not all(ok.values()):
        sys.exit(f"{a.input}: re-derived amino-acid annotation differs: {ok}")
    print(f"{a.input}: amino-acid mutations re-derived exactly", file=sys.stderr)


if __name__ == "__main__":
    main()
