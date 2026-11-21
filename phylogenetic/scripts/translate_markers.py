#!/usr/bin/env python3
"""Translate coding sequences to proteins with an NCBI genetic code table (Biopython).

A length that is not a multiple of 3 is padded with N; one trailing stop (*) is removed. The tree
build translates with table 11 and the codon pass with table 1; Biopython translates both identically
(they differ only in alternative start codons, which a plain translation does not treat as Met).
"""
import argparse
from pathlib import Path
from Bio.Seq import Seq


def translate(nt, table):
    n = len(nt)
    if n % 3:
        nt = nt + "N" * (3 - n % 3)
    aa = str(Seq(nt).translate(table=table))
    return aa[:-1] if aa.endswith("*") else aa


def parse_fasta(handle):
    name, chunks = None, []
    for line in handle:
        line = line.rstrip("\n")
        if line.startswith(">"):
            if name is not None:
                yield name, "".join(chunks)
            name = line[1:].split()[0]
            chunks = []
        else:
            chunks.append(line)
    if name is not None:
        yield name, "".join(chunks)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--table", type=int, default=11)
    args = p.parse_args()
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.input) as fin, open(args.output, "w") as fout:
        for name, nt in parse_fasta(fin):
            fout.write(f">{name}\n{translate(nt, args.table)}\n")


if __name__ == "__main__":
    main()
