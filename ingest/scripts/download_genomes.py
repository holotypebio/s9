#!/usr/bin/env python3
"""Download RefSeq genome assemblies with the NCBI Datasets CLI, as zstd-compressed FASTA.

Two ways to choose genomes:
- --accessions FILE: exact assembly accession.versions, one per line (a committed snapshot list);
- --taxon NAME: every RefSeq assembly under an NCBI Taxonomy name, at all assembly levels. This is
  how the 2026 genome sets were first chosen; it returns whatever RefSeq holds today.

Each genome is written as {output_dir}/{accession}.fna.zst (zstd level 3). Downloads go through
`datasets download --dehydrated` + `datasets rehydrate`, in chunks, and resume: an accession whose
.fna.zst already exists is skipped. The report lists every requested accession with its status
(downloaded, present, or missing when NCBI no longer serves that version) and NCBI's assembly
status and level.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import zstandard as zstd


def run(cmd):
    print("+ " + " ".join(cmd), file=sys.stderr)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{cmd[0]} failed ({r.returncode}):\n{r.stderr}")
    return r


def compress(src, dst, level=3):
    tmp = dst + ".tmp"
    with open(src, "rb") as fin, open(tmp, "wb") as fout:
        zstd.ZstdCompressor(level=level).copy_stream(fin, fout)
    os.replace(tmp, dst)


def fetch(selector, outdir, workdir, max_workers):
    """Download one dehydrated package for `selector` (datasets args), rehydrate it and compress
    every genome into outdir. Returns {accession: report row} from assembly_data_report.jsonl."""
    pkg = os.path.join(workdir, "pkg.zip")
    run(["datasets", "download", "genome", *selector, "--assembly-source", "RefSeq",
         "--include", "genome", "--dehydrated", "--no-progressbar", "--filename", pkg])
    root = os.path.join(workdir, "pkg")
    run(["unzip", "-q", "-o", pkg, "-d", root])
    run(["datasets", "rehydrate", "--directory", root, "--max-workers", str(max_workers), "--no-progressbar"])
    data = os.path.join(root, "ncbi_dataset", "data")
    info = {}
    report = os.path.join(data, "assembly_data_report.jsonl")
    if os.path.exists(report):
        for line in open(report):
            r = json.loads(line)
            a = r.get("assemblyInfo", {})
            info[r["accession"]] = {"assembly_status": a.get("assemblyStatus", ""),
                                    "assembly_level": a.get("assemblyLevel", "")}
    for acc in sorted(os.listdir(data)):
        d = os.path.join(data, acc)
        if not os.path.isdir(d):
            continue
        fna = [f for f in os.listdir(d) if f.endswith(".fna")]
        if len(fna) != 1:
            print(f"warning: {acc}: {len(fna)} .fna files", file=sys.stderr)
            continue
        compress(os.path.join(d, fna[0]), os.path.join(outdir, f"{acc}.fna.zst"))
        info.setdefault(acc, {"assembly_status": "", "assembly_level": ""})["fetched"] = True
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--accessions", help="file of assembly accession.versions, one per line")
    src.add_argument("--taxon", help="NCBI Taxonomy name, e.g. Cyanobacteriota")
    p.add_argument("--output-dir", required=True)
    p.add_argument("--report", required=True, help="TSV: accession, status, assembly_status, assembly_level")
    p.add_argument("--chunk-size", type=int, default=5000, help="accessions per dehydrated package")
    p.add_argument("--max-workers", type=int, default=10, help="parallel rehydration workers (1-30)")
    p.add_argument("--tmpdir", default=None, help="scratch space for packages (default: system temp)")
    a = p.parse_args()

    Path(a.output_dir).mkdir(parents=True, exist_ok=True)
    present = {f[:-len(".fna.zst")] for f in os.listdir(a.output_dir) if f.endswith(".fna.zst")}
    info = {}

    if a.taxon:
        work = tempfile.mkdtemp(dir=a.tmpdir)
        try:
            info.update(fetch(["taxon", a.taxon], a.output_dir, work, a.max_workers))
        finally:
            shutil.rmtree(work, ignore_errors=True)
        requested = sorted(info)
    else:
        requested = [l.strip() for l in open(a.accessions) if l.strip()]
        todo = [acc for acc in requested if acc not in present]
        print(f"{len(requested)} requested, {len(requested) - len(todo)} already present, "
              f"{len(todo)} to fetch", file=sys.stderr)
        for i in range(0, len(todo), a.chunk_size):
            chunk = todo[i:i + a.chunk_size]
            work = tempfile.mkdtemp(dir=a.tmpdir)
            try:
                listfile = os.path.join(work, "accessions.txt")
                with open(listfile, "w") as fh:
                    fh.write("\n".join(chunk) + "\n")
                info.update(fetch(["accession", "--inputfile", listfile], a.output_dir, work, a.max_workers))
            finally:
                shutil.rmtree(work, ignore_errors=True)
            print(f"  fetched chunk {i // a.chunk_size + 1}: {min(i + a.chunk_size, len(todo))}/{len(todo)}",
                  file=sys.stderr)

    n = {"downloaded": 0, "present": 0, "missing": 0}
    with open(a.report, "w") as out:
        out.write("accession\tstatus\tassembly_status\tassembly_level\n")
        for acc in requested:
            r = info.get(acc, {})
            status = "downloaded" if r.get("fetched") else ("present" if acc in present else "missing")
            n[status] += 1
            out.write(f"{acc}\t{status}\t{r.get('assembly_status', '')}\t{r.get('assembly_level', '')}\n")
    print(f"{len(requested)} genomes: {n['downloaded']} downloaded, {n['present']} already present, "
          f"{n['missing']} missing", file=sys.stderr)


if __name__ == "__main__":
    main()
