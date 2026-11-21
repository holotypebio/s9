# ingest: RefSeq genomes to PF00380.20 coding sequences

For each phylum, this workflow downloads RefSeq genome assemblies and runs GTDB-Tk `identify`
(Prodigal gene calls plus the bac120/ar53 marker HMMs). It then collects one PF00380.20
(ribosomal protein S9) coding sequence per genome, which is the input to
[`../phylogenetic/`](../phylogenetic/README.md).

```
snapshots/2026-09-09/{key}.txt   (or every RefSeq assembly under the phylum's NCBI Taxonomy name)
    ↓  download     NCBI Datasets CLI, dehydrated + rehydrated → data/{key}/genomes/{accession}.fna.zst
    ↓  identify     GTDB-Tk identify in batches; genome ids {prefix}_{accession}
    ↓  collect      one PF00380.20 CDS per genome, sorted by genome id
results/{key}/markers/PF00380.20/{sequences.fasta, metadata.tsv}
```

## Choosing genomes

**The original 2026 genome sets.** Each phylum's set was every RefSeq assembly under its NCBI
Taxonomy name, at all assembly levels, downloaded with the NCBI Datasets CLI in the first half of
2026 (cyano in February). That list was never recorded. Today the same query returns a different
set, which `genomes: taxon` reproduces.

**The committed snapshot.** `snapshots/2026-09-09/{key}.txt` lists the genomes that are tips of
the 2026-09-09 trees, one RefSeq assembly accession.version per tip (tip names are
`{prefix}_{accession}`).

| key | phylum | genomes |
|---|---|---:|
| actino | Actinomycetota | 53,232 |
| bacillota | Bacillota | 122,009 |
| bacter | Bacteroidota | 22,574 |
| cyano | Cyanobacteriota | 2,475 |
| pseudo | Pseudomonadota | 248,781 |

These are the genomes that yielded a PF00380.20 call. The few downloaded genomes without one are
not recoverable. `genomes: snapshot` (the default) downloads exactly these versions. NCBI still
serves superseded versions, and usually suppressed ones; `results/{key}/download_report.tsv`
records each accession's status.

## GTDB-Tk

- **Reference data.** `identify` reads only the reference package's `markers/` directory: the
  bac120 and ar53 marker HMMs (Pfam 33.1, TIGRFAMs 15.0).
  - GTDB's r226 mockup package (27 MB, published for testing GTDB-Tk) ships that directory, so
    the workflow downloads it (sha256-checked) instead of the 141 GB full package.
  - Set `gtdbtk.data_path` to use a full r226 package instead.
- **Software.** GTDB-Tk has no osx-arm64 build. The default `gtdbtk.cmd` runs the official
  container, `ecogenomic/gtdbtk:2.6.1`, pinned by digest (Prodigal 2.6.3, HMMER 3.3.2). It runs
  under emulation on Apple silicon at about 3.5 s per genome on 10 cores. On a Linux host with
  GTDB-Tk installed, use `env GTDBTK_DATA_PATH={data} gtdbtk`.
- **Batching.** `identify_batched.py` decompresses and identifies `batch_size` genomes at a time,
  so disk holds one batch of uncompressed genomes.
- **Choosing among copies.** `collect_markers.py` chooses among multiple copies of a marker by the
  median length in `single_copy_fasta/`. The batched run keeps only the first batch's copy of that
  directory, as the original runs did. That affects only genomes with several PF00380.20 calls.

## Running

```bash
conda activate s9          # and start Docker for the default GTDB-Tk command

# Replay the 2,475 cyano genomes in their own working directory (3.9 GB, ~2.5 h on 10 cores)
snakemake --cores 10 --directory replay-cyano --configfile defaults/replay-cyano.yaml

# All five phyla: ~449,000 genomes, roughly 600 GB compressed. This is a server job.
snakemake --cores 64
```

`--configfile` takes several values, so put any explicit target before it.

## Outputs

| path | contents |
|---|---|
| `results/{key}/download_report.tsv` | every requested accession: `downloaded`, `present` or `missing`, with NCBI's assembly status and level |
| `results/{key}/markers/PF00380.20/sequences.fasta` | one nucleotide CDS per genome (Prodigal's call, stop codon included), sorted by genome id |
| `results/{key}/markers/PF00380.20/metadata.tsv` | `genome_id`, `marker_id`, `phylum`, `length` (nt) |
| `results/{key}/markers/collection_stats.txt` | counts over all markers GTDB-Tk found |
| `data/{key}/genomes/`, `data/{key}/identify/` | genomes and GTDB-Tk output (large; regenerable) |

## Replay of cyano (2026-11-21)

`defaults/replay-cyano.yaml` on the 2,475 snapshot genomes, on a 10-core Apple-silicon Mac:

| step | result | time |
|---|---|---|
| download | 2,474 downloaded (3.9 GB): 2,448 current, 4 superseded versions, 22 suppressed but still served. `GCF_054690775.1` is suppressed and no longer served | 2 min |
| identify | GTDB-Tk 2.6.1 on all 2,474 | 2 h 23 min |
| collect | 2,474 PF00380.20 CDS. 10 genomes had several calls and were resolved by length | 1 min |

Against the published cyano tree, every replayed CDS matches its tip. Each published alignment row
is the CDS without its stop codon: whole for 2,447 genomes, and for the other 27, minus the codons
in columns the floor removed. The phylogenetic side of the replay is in
[`../phylogenetic/README.md`](../phylogenetic/README.md#replay-of-cyano-2026-11-21).
