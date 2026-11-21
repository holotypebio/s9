"""collect_markers.py on a synthetic GTDB-Tk identify output."""

import os

from collect_markers import collect_markers_nucleotide


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


def genome(root, gid, genes, pfam="", tigrfam=""):
    d = os.path.join(root, "identify", "intermediate_results", "marker_genes", gid)
    write(os.path.join(d, f"{gid}_protein.fna"), "".join(f">{g} # x\n{s}\n" for g, s in genes.items()))
    write(os.path.join(d, f"{gid}_pfam_tophit.tsv"), "Gene Id\tTop hits (Family id,e-value,bitscore)\n" + pfam)
    write(os.path.join(d, f"{gid}_tigrfam_tophit.tsv"), "Gene Id\tTop hits (Family id,e-value,bitscore)\n" + tigrfam)


def fasta(path):
    out, name = [], None
    for line in open(path):
        if line.startswith(">"):
            out.append([line[1:].split()[0], ""])
        else:
            out[-1][1] += line.strip()
    return out


def test_collect(tmp_path):
    root = str(tmp_path / "gtdbtk")
    # reference length: median single-copy protein length 3 -> 9 nt
    write(os.path.join(root, "identify", "intermediate_results", "single_copy_fasta", "bac120",
                       "PF00380.20.fa"), ">x\nMKF\n>y\nMKFG\n>z\nMK\n")
    genome(root, "cyanobacteriota_GCF_2.1",
           {"g1": "ATGAAATTTGGG", "g2": "ATGAAATTT", "g3": "ATGCCC"},
           pfam="g1\tPF00380.20,1e-50,100\ng2\tPF00380.20,1e-40,90\ng3\tPF00380.20,1e-9,20\n")
    genome(root, "cyanobacteriota_GCF_1.1", {"h1": "ATGTTTAAA", "h2": "ATGGGG"},
           pfam="h1\tPF00380.20,1e-50,100\nh2\tPF00410.20,1e-50,100\n",
           tigrfam="h2\tTIGR00001,1e-60,120\n")
    out = str(tmp_path / "markers")
    collect_markers_nucleotide(root, out, ["cyanobacteriota"], str(tmp_path / "stats.txt"), ["PF00380.20"])

    assert sorted(os.listdir(out)) == ["PF00380.20"]                  # --marker restricts the output
    recs = fasta(os.path.join(out, "PF00380.20", "sequences.fasta"))
    assert [r[0] for r in recs] == ["cyanobacteriota_GCF_1.1", "cyanobacteriota_GCF_2.1"]   # sorted
    assert dict(recs)["cyanobacteriota_GCF_2.1"] == "ATGAAATTT"       # copy closest to 9 nt
    meta = open(os.path.join(out, "PF00380.20", "metadata.tsv")).read().splitlines()
    assert meta[0] == "genome_id\tmarker_id\tphylum\tlength"
    assert meta[1] == "cyanobacteriota_GCF_1.1\tPF00380.20\tCyanobacteriota\t9"
