#!/usr/bin/env python3
"""Add a CDS's amino-acid mutations to an Auspice v2 JSON, derived from its nucleotide mutations.

The CDS spans the whole nucleotide alignment (start 1, end L, + strand). Every node's nucleotide
sequence is rebuilt as root sequence + the mutations on the path to it and translated codon by codon
with the standard code:
- a codon that is all gap (`---`) is a gap (`-`);
- any other codon that is not three A/C/G/T bases (a partial gap) is `X`;
- stops are `*`.

The branch's amino-acid mutations are the positions where the node's translation differs from its
parent's, in position order, written as branch_attrs.mutations[CDS] after `nuc`. Branches without
an amino-acid change get no CDS key. The root's translation becomes root_sequence[CDS], and the
CDS is added to meta.genome_annotations after `nuc`.

These are exactly the rules the 2026-09-09 trees were annotated with: re-deriving all five from
their own nucleotide mutations reproduces their amino-acid mutations and root sequences exactly
(tests/test_derive_aa_mutations.py checks the rules; the release check covers the trees).
"""

import argparse
import json
import re

BASES = "TCAG"
AAS = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODE = {a + b + c: AAS[16 * i + 4 * j + k]
        for i, a in enumerate(BASES) for j, b in enumerate(BASES) for k, c in enumerate(BASES)}
MUT = re.compile(r"^(.)(\d+)(.)$")


def translate(seq):
    """Translate a gapped coding sequence codon by codon (see the module docstring)."""
    out = []
    for i in range(0, len(seq) - len(seq) % 3, 3):
        codon = seq[i:i + 3]
        out.append("-" if codon == "---" else CODE.get(codon, "X"))
    return "".join(out)


def apply_mutations(seq, mutations, node_name=""):
    s = list(seq)
    for m in mutations:
        a, pos, b = MUT.match(m).groups()
        if s[int(pos) - 1] != a:
            raise ValueError(f"{node_name}: mutation {m} does not match the parent's base {s[int(pos) - 1]!r}")
        s[int(pos) - 1] = b
    return "".join(s)


def derive(d, cds):
    """Add amino-acid mutations, root sequence and annotation for `cds` to Auspice JSON `d` in place."""
    root_nt = d["root_sequence"]["nuc"]
    if len(root_nt) % 3:
        raise ValueError(f"nucleotide alignment length {len(root_nt)} is not a multiple of 3")
    root_aa = translate(root_nt)
    d["root_sequence"][cds] = root_aa
    ann = d["meta"].setdefault("genome_annotations", {})
    ann[cds] = {"start": 1, "end": len(root_nt), "strand": "+", "type": "CDS"}

    stack = [(d["tree"], root_nt, root_aa)]
    while stack:
        node, parent_nt, parent_aa = stack.pop()
        muts = node.get("branch_attrs", {}).get("mutations", {})
        nt, aa = parent_nt, parent_aa
        if muts.get("nuc"):
            nt = apply_mutations(parent_nt, muts["nuc"], node.get("name", ""))
            aa = translate(nt)
            changes = [f"{x}{i + 1}{y}" for i, (x, y) in enumerate(zip(parent_aa, aa)) if x != y]
            if changes:
                muts[cds] = changes
        for child in node.get("children", []):
            stack.append((child, nt, aa))
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True, help="Auspice v2 JSON with nucleotide mutations")
    p.add_argument("--cds", required=True, help="CDS name, e.g. PF00380.20")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    with open(a.input) as fh:
        d = json.load(fh)
    derive(d, a.cds)
    with open(a.output, "w") as fh:
        json.dump(d, fh, separators=(",", ":"))


if __name__ == "__main__":
    main()
