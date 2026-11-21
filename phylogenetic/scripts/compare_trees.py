#!/usr/bin/env python3
"""Compare a rebuilt Auspice tree with a reference one (e.g. a replay with the published tree).

Both trees are compared as built (rooted where the tree builder left the root). Reported:
- tips: shared, only in reference, only in rebuilt;
- alignment: length, and per shared tip whether the sequence rebuilt from root + mutations is
  identical (nucleotide; and the derived CDS);
- clades: every internal node's set of descendant tips (on the shared tips); clades in both, only in
  one, and the Robinson-Foulds distance (clades in exactly one);
- names: for clades in both, whether the internal node carries the same name;
- per matched node (same name and clade): identical nucleotide and amino-acid mutation lists,
  identical phylum, largest |div| and |confidence| difference.

Writes a JSON summary. The exit status is 0 whatever the differences: this measures, it does not gate.
"""

import argparse
import json
import re

MUT = re.compile(r"^(.)(\d+)(.)$")


def walk(tree):
    """Yield (node, parent) in preorder."""
    stack = [(tree, None)]
    while stack:
        node, parent = stack.pop()
        yield node, parent
        for c in reversed(node.get("children", [])):
            stack.append((c, node))


def sequences(d, gene):
    """{tip name: sequence} rebuilt from root_sequence[gene] + branch mutations."""
    root = d["root_sequence"].get(gene)
    if root is None:
        return {}
    out = {}
    stack = [(d["tree"], root)]
    while stack:
        node, seq = stack.pop()
        muts = node.get("branch_attrs", {}).get("mutations", {}).get(gene, [])
        if muts:
            s = list(seq)
            for m in muts:
                a, pos, b = MUT.match(m).groups()
                s[int(pos) - 1] = b
            seq = "".join(s)
        kids = node.get("children", [])
        if not kids:
            out[node["name"]] = seq
        for c in kids:
            stack.append((c, seq))
    return out


def clades(d, keep):
    """{frozenset(descendant tips in keep): node} for internal nodes with >= 2 kept tips below."""
    below = {}
    nodes = [n for n, _ in walk(d["tree"])]
    for n in reversed(nodes):
        kids = n.get("children", [])
        if not kids:
            below[id(n)] = frozenset([n["name"]]) & keep
        else:
            below[id(n)] = frozenset().union(*(below[id(c)] for c in kids))
    out = {}
    for n in nodes:
        if n.get("children") and len(below[id(n)]) >= 2:
            out.setdefault(below[id(n)], n)   # a clade repeated through unary chains keeps the upper node
    return out


def value(node, key):
    v = node.get("node_attrs", {}).get(key)
    return v.get("value") if isinstance(v, dict) else v


def compare(ref, new, cds):
    out = {}
    ref_tips = {n["name"] for n, _ in walk(ref["tree"]) if not n.get("children")}
    new_tips = {n["name"] for n, _ in walk(new["tree"]) if not n.get("children")}
    shared = ref_tips & new_tips
    out["tips"] = {"reference": len(ref_tips), "rebuilt": len(new_tips), "shared": len(shared),
                   "only_reference": sorted(ref_tips - new_tips)[:50], "n_only_reference": len(ref_tips - new_tips),
                   "only_rebuilt": sorted(new_tips - ref_tips)[:50], "n_only_rebuilt": len(new_tips - ref_tips)}

    aln = {"nuc_length": {"reference": len(ref["root_sequence"]["nuc"]), "rebuilt": len(new["root_sequence"]["nuc"])}}
    for gene in ("nuc", cds):
        rs, ns = sequences(ref, gene), sequences(new, gene)
        same = sum(1 for t in shared if t in rs and t in ns and rs[t] == ns[t])
        aln[gene] = {"tips_identical": same, "tips_compared": len(shared)}
    aln["root_sequence_identical"] = ref["root_sequence"] == new["root_sequence"]
    out["alignment"] = aln

    rc, nc = clades(ref, shared), clades(new, shared)
    both = rc.keys() & nc.keys()
    out["clades"] = {"reference": len(rc), "rebuilt": len(nc), "shared": len(both),
                     "only_reference": len(rc.keys() - nc.keys()), "only_rebuilt": len(nc.keys() - rc.keys()),
                     "robinson_foulds": len(rc.keys() ^ nc.keys())}

    same_name = [c for c in both if rc[c]["name"] == nc[c]["name"]]
    out["names"] = {"shared_clades_same_name": len(same_name), "shared_clades": len(both)}

    ref_nodes = {n["name"]: n for n, _ in walk(ref["tree"])}
    new_nodes = {n["name"]: n for n, _ in walk(new["tree"])}
    matched = [rc[c]["name"] for c in same_name] + sorted(shared)
    stats = {"matched_nodes": len(matched), "nuc_mutations_identical": 0, "aa_mutations_identical": 0,
             "phylum_identical": 0, "max_abs_div_diff": 0.0, "max_abs_confidence_diff": 0.0,
             "confidence_compared": 0}
    for name in matched:
        r, n = ref_nodes[name], new_nodes[name]
        rm = r.get("branch_attrs", {}).get("mutations", {})
        nm = n.get("branch_attrs", {}).get("mutations", {})
        stats["nuc_mutations_identical"] += rm.get("nuc", []) == nm.get("nuc", [])
        stats["aa_mutations_identical"] += rm.get(cds, []) == nm.get(cds, [])
        stats["phylum_identical"] += value(r, "phylum") == value(n, "phylum")
        rd, nd = r.get("node_attrs", {}).get("div"), n.get("node_attrs", {}).get("div")
        if rd is not None and nd is not None:
            stats["max_abs_div_diff"] = max(stats["max_abs_div_diff"], abs(rd - nd))
        rcf, ncf = value(r, "confidence"), value(n, "confidence")
        if rcf is not None and ncf is not None:
            stats["confidence_compared"] += 1
            stats["max_abs_confidence_diff"] = max(stats["max_abs_confidence_diff"], abs(rcf - ncf))
    out["matched_nodes"] = stats
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", required=True)
    p.add_argument("--rebuilt", required=True)
    p.add_argument("--cds", default="PF00380.20")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    summary = compare(json.load(open(a.reference)), json.load(open(a.rebuilt)), a.cds)
    summary["reference"] = a.reference.rsplit("/", 1)[-1]
    summary["rebuilt"] = a.rebuilt.rsplit("/", 1)[-1]
    with open(a.output, "w") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    print(json.dumps({k: v for k, v in summary.items() if k in ("alignment", "clades", "names", "matched_nodes")},
                     indent=1))


if __name__ == "__main__":
    main()
