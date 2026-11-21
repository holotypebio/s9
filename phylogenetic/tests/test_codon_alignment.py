"""pal2nal.py, trim_floor.py, translate_markers.py and hmm_align_postprocess.py, run as scripts."""

import os
import subprocess
import sys

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "scripts")


def run(script, *args, stdin=None):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *map(str, args)],
                          input=stdin, capture_output=True, text=True, check=True)


def fasta(path):
    out, name = {}, None
    for line in open(path):
        line = line.strip()
        if line.startswith(">"):
            name = line[1:].split()[0]
            out[name] = ""
        else:
            out[name] += line
    return out


def write(path, records):
    with open(path, "w") as fh:
        for k, v in records.items():
            fh.write(f">{k}\n{v}\n")


def test_translate_strips_one_trailing_stop_and_pads(tmp_path):
    write(tmp_path / "cds.fasta", {"a": "ATGAAATAA", "b": "ATGTGAAA"})
    run("translate_markers.py", "--input", tmp_path / "cds.fasta", "--output", tmp_path / "p.faa", "--table", 11)
    assert fasta(tmp_path / "p.faa") == {"a": "MK", "b": "M*X"}


def test_pal2nal_gaps_are_whole_codons_and_x_consumes_a_codon(tmp_path):
    write(tmp_path / "cds.fasta", {"a": "ATGAAATTT", "b": "ATGTAGTTT"})
    write(tmp_path / "aln.fasta", {"a": "MK-F", "b": "M-XF"})
    run("pal2nal.py", "--prot-aln", tmp_path / "aln.fasta", "--nt-cds", tmp_path / "cds.fasta",
        "--output", tmp_path / "codon.fasta")
    assert fasta(tmp_path / "codon.fasta") == {"a": "ATGAAA---TTT", "b": "ATG---TAGTTT"}


def test_trim_floor_keeps_columns_with_enough_residues(tmp_path):
    write(tmp_path / "in.fasta", {"a": "AC-G", "b": "A--G", "c": "AT-T"})
    run("trim_floor.py", tmp_path / "in.fasta", tmp_path / "out.fasta", 2)
    assert fasta(tmp_path / "out.fasta") == {"a": "ACG", "b": "A-G", "c": "ATT"}


def test_hmm_postprocess_keeps_match_columns(tmp_path):
    r = run("hmm_align_postprocess.py", "--output", tmp_path / "out.fasta",
            stdin=">a\nMKa.F\n>b\nM-kqF\n")
    assert fasta(tmp_path / "out.fasta") == {"a": "MKF", "b": "M-F"}
