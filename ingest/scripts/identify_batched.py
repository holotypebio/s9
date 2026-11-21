#!/usr/bin/env python3
"""Run GTDB-Tk `identify` over a directory of .fna.zst genomes, in batches.

For each batch of --batch-size genomes (in sorted file order):
1. decompress them into {work_dir}/merged/{prefix}_{accession}.fna, so every genome id, and so every
   tip name downstream, is {prefix}_{accession};
2. run `{gtdbtk_cmd} identify --genome_dir ... --extension fna --write_single_copy_genes --cpus N`;
3. move its per-genome marker_genes/ into {work_dir}/gtdbtk/identify/intermediate_results/marker_genes/;
4. keep the FIRST batch's single_copy_fasta/ (collect_markers.py reads its median marker lengths to
   choose among multiple copies), then delete the batch's genomes and output.

Batches already finished ({work_dir}/batch_N.done) are skipped, so an interrupted run resumes.

--gtdbtk-cmd is the command that runs GTDB-Tk, split with shlex. It is `gtdbtk` for a native
install, or a container invocation that mounts {work_dir} at the same absolute path, for example
  docker run --rm --platform linux/amd64 -v /abs/work:/abs/work -v /abs/refdata:/refdata:ro
      -e GTDBTK_DATA_PATH=/refdata --entrypoint gtdbtk ecogenomic/gtdbtk:2.6.1
For a native install, set GTDBTK_DATA_PATH in the environment.
"""

import argparse
import os
import shlex
import shutil
import subprocess
import sys

import zstandard as zstd


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--genome-dir", required=True, help="directory of {accession}.fna.zst")
    p.add_argument("--prefix", required=True, help="genome id prefix, e.g. cyanobacteriota")
    p.add_argument("--work-dir", required=True)
    p.add_argument("--batch-size", type=int, default=20000)
    p.add_argument("--cpus", type=int, default=8)
    p.add_argument("--gtdbtk-cmd", default="gtdbtk")
    a = p.parse_args()

    work = os.path.abspath(a.work_dir)
    merged = os.path.join(work, "merged")
    cumulative = os.path.join(work, "gtdbtk", "identify", "intermediate_results")
    marker_genes = os.path.join(cumulative, "marker_genes")
    os.makedirs(marker_genes, exist_ok=True)

    genomes = sorted(f for f in os.listdir(a.genome_dir) if f.endswith(".fna.zst"))
    batches = [genomes[i:i + a.batch_size] for i in range(0, len(genomes), a.batch_size)]
    print(f"{len(genomes)} genomes in {len(batches)} batch(es) of up to {a.batch_size}", file=sys.stderr)

    for n, batch in enumerate(batches, 1):
        done = os.path.join(work, f"batch_{n}.done")
        if os.path.exists(done):
            print(f"batch {n}: already done", file=sys.stderr)
            continue
        shutil.rmtree(merged, ignore_errors=True)
        os.makedirs(merged)
        for f in batch:
            acc = f[:-len(".fna.zst")]
            with open(os.path.join(a.genome_dir, f), "rb") as fin, \
                    open(os.path.join(merged, f"{a.prefix}_{acc}.fna"), "wb") as fout:
                zstd.ZstdDecompressor().copy_stream(fin, fout)
        out = os.path.join(work, f"gtdbtk_batch_{n}")
        shutil.rmtree(out, ignore_errors=True)
        cmd = shlex.split(a.gtdbtk_cmd) + ["identify", "--genome_dir", merged, "--out_dir", out,
                                          "--extension", "fna", "--write_single_copy_genes",
                                          "--cpus", str(a.cpus)]
        print(f"batch {n}: {len(batch)} genomes\n+ {shlex.join(cmd)}", file=sys.stderr)
        subprocess.run(cmd, check=True)
        batch_root = os.path.join(out, "identify", "intermediate_results")
        for g in os.listdir(os.path.join(batch_root, "marker_genes")):
            dst = os.path.join(marker_genes, g)
            shutil.rmtree(dst, ignore_errors=True)
            shutil.move(os.path.join(batch_root, "marker_genes", g), dst)
        single = os.path.join(cumulative, "single_copy_fasta")
        if not os.path.exists(single):
            shutil.copytree(os.path.join(batch_root, "single_copy_fasta"), single)
        shutil.rmtree(out)
        shutil.rmtree(merged)
        open(done, "w").close()
    print(f"marker genes for {len(os.listdir(marker_genes))} genomes in {marker_genes}", file=sys.stderr)


if __name__ == "__main__":
    main()
