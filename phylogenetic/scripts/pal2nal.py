#!/usr/bin/env python3
"""Back-translate a protein alignment to a codon alignment (pal2nal-style).

Each aligned residue -> its 3 nt from the original CDS; each gap -> '---'.
The protein must be a faithful translation of the CDS (same order of residues),
so X / * residues consume a codon just like any other. Sequences present in the
protein alignment but absent from the CDS are skipped.
"""

import argparse
import sys


def parse_fasta(h):
    name, chunks = None, []
    for line in h:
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
    p.add_argument("--prot-aln", required=True)
    p.add_argument("--nt-cds", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()

    cds = dict(parse_fasta(open(a.nt_cds)))
    n_out = 0
    with open(a.output, "w") as out:
        for name, paln in parse_fasta(open(a.prot_aln)):
            nt = cds.get(name)
            if nt is None:
                continue
            codons = []
            ptr = 0
            for c in paln:
                if c == "-" or c == ".":
                    codons.append("---")
                else:
                    cod = nt[ptr:ptr + 3]
                    if len(cod) < 3:
                        cod = (cod + "NNN")[:3]
                    codons.append(cod)
                    ptr += 3
            out.write(f">{name}\n{''.join(codons)}\n")
            n_out += 1
    print(f"back-translated {n_out} sequences", file=sys.stderr)


if __name__ == "__main__":
    main()
