#!/usr/bin/env python3
"""Convert `treetime ancestral` nucleotide output to an augur node-data JSON.

Reads from --treetime-dir:
  annotated_tree.nexus       newick with [&mutations="A12G,..."] comments
  ancestral_sequences.fasta  the reconstructed sequence of every node

Writes what `augur export v2 --node-data` expects for nucleotide mutations:
  {"nodes": {name: {"muts": [...]}}, "reference": {"nuc": root sequence},
   "annotations": {"nuc": {"start": 1, "end": L, "strand": "+", "type": "source"}}}
augur export puts the mutations under branch_attrs.mutations.nuc and, with
--include-root-sequence-inline, the root sequence under root_sequence.nuc.
"""

import argparse
import json
import os
import re

NODE_RE = re.compile(r'([A-Za-z0-9_.]+)\s*:\s*[0-9.eE+\-]+\s*\[&mutations="([^"]*)"\]')
ROOT_RE = re.compile(r'\)([A-Za-z0-9_.]+)?\[&mutations="([^"]*)"\]\s*;')


def parse_muts(nexus_path):
    with open(nexus_path) as f:
        text = f.read()
    muts = {}
    for m in NODE_RE.finditer(text):
        muts[m.group(1)] = m.group(2).split(",") if m.group(2) else []
    root_m = ROOT_RE.search(text)
    root_name = root_m.group(1) if root_m else None
    if root_m and root_name:
        muts[root_name] = root_m.group(2).split(",") if root_m.group(2) else []
    return muts, root_name


def read_fasta(path):
    seqs, name, chunks = {}, None, []
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith(">"):
                if name is not None:
                    seqs[name] = "".join(chunks)
                name = line[1:].split()[0]
                chunks = []
            else:
                chunks.append(line)
    if name is not None:
        seqs[name] = "".join(chunks)
    return seqs


def node_data(muts, seqs, root_name):
    if root_name is None or root_name not in seqs:
        root_name = "NODE_0000000"
    root_seq = seqs[root_name]
    return {
        "annotations": {"nuc": {"start": 1, "end": len(root_seq), "strand": "+", "type": "source"}},
        "nodes": {n: {"muts": m} for n, m in muts.items()},
        "reference": {"nuc": root_seq},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--treetime-dir", required=True)
    p.add_argument("--output", required=True)
    args = p.parse_args()

    muts, root_name = parse_muts(os.path.join(args.treetime_dir, "annotated_tree.nexus"))
    seqs = read_fasta(os.path.join(args.treetime_dir, "ancestral_sequences.fasta"))
    with open(args.output, "w") as f:
        json.dump(node_data(muts, seqs, root_name), f)


if __name__ == "__main__":
    main()
