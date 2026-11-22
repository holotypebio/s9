# s9 development notes

Internal notes for Claude Code sessions. The user docs are `README.md`, `ingest/README.md`,
`phylogenetic/README.md` and `release/README.md`. Episodic history goes in `DIARY.md`, newest
first. Keep this file under ~150 lines: invariants, traps and measured constants only.

## START HERE

| layer | state (2026-11-22) |
|---|---|
| published trees | the final trees (53,594 tips): the five 2026-09-09 full trees re-dressed, then pruned and rerooted, by `release/`. `release/auspice/*.json`, with checksums and tip counts in `release/outputs.tsv`. Every check passes (`results/{key}/redress_check.json`, `aa_derivation.json`, validate) |
| archive | `release/archive/` (gitignored, read-only): the five trees as built, sha256 in `release/archive.tsv`. Never edit it, and never publish it: its meta and `mlm_*` flags are internal |
| snapshot | `ingest/snapshots/2026-09-09/{key}.txt`: one RefSeq accession.version per tip (449,071 total). The original download lists were never recorded |
| replay | cyano: `ingest/replay-cyano/`, `phylogenetic/replay-cyano/` (gitignored). Summaries committed at `phylogenetic/replay/cyano/summary.json` (full) and `summary_final.json` (final). See DIARY |
| environment | conda env `s9` (`environment.yml`). GTDB-Tk runs in the `ecogenomic/gtdbtk:2.6.1` container (pinned by digest) |
| remote | `origin` = github.com/holotypebio/s9 (private; linked from the pinion manuscript). Never push without asking |
| published | `nextstrain.org/groups/holotypebio/bac120-nt-full/{key}/PF00380.20` (the user uploads). The full trees went up on 2026-11-21; the final trees replace them at the same paths |
| downstream | pinion's substitutions stage starts from these final trees (`tree_{src}` pins at `s3://holotypebio-pinion/s9/prep/{src}/tree.json`) |

## Running

- `conda activate s9`, or prefix `PATH=/opt/homebrew/Caskroom/miniconda/base/envs/s9/bin:$PATH`.
  Launch as `env -u BASH_ENV snakemake …`: sessions export `BASH_ENV=~/.bashrc`, which puts
  Homebrew's Python and augur first in rule shells.
- Each workflow runs from its own directory: `cd release && snakemake --cores 5`.
- Replays and pilots run in their own working directory:
  `snakemake --cores 10 --directory replay-cyano --configfile defaults/replay-cyano.yaml`.
  ⚠ `--configfile` takes several values, so put any explicit target before it.
- Tests: `pytest` from the repo root. The snapshot-vs-archive tests skip without `release/archive/`.
- Docker must be running for ingest's `identify`. The image is amd64: about 3.5 s per genome on
  10 cores under emulation (cyano: 2 h 23 min for 2,474 genomes).
- No GNU `timeout` on macOS. The Snakefiles use `perl -e 'alarm shift; exec @ARGV' N cmd`.

## Invariants

- **The published trees are the 2026-09-09 trees, pruned and rerooted.**
  - On the full tree, `release/` may change `meta` and drop `mlm_*` node attributes. Nothing else:
    no node, name, `div`, mutation or root-sequence change, ever. The `check` rule enforces this.
  - The final tree is that full tree through `phylogenetic/rules/final_tree.smk`, the same rules
    and settings `phylogenetic/` uses.
  - Display changes go in `phylogenetic/defaults/auspice_config.json` or `description.md`, then
    `cd release && snakemake`, then commit the new `outputs.tsv`.
  - `meta.updated` is fixed in `release/defaults/config.yaml`, so outputs are reproducible.
    Bump it when republishing.
- **Names are load-bearing.**
  - A dataset is `bac120-nt-full_{key}_PF00380.20` and its analysis key is
    `bac120-nt-full-{key}-PF00380.20`.
  - Downstream (pinion), node ids are `sha256("{analysis}|{name}")[:20]` and corpora are
    byte-pinned. A renamed key or node invalidates them.
  - The keys are actino, bacillota, bacter, cyano and pseudo (`phyla.yaml`).
- **Prune, then reroot. Never the other way round, and never change the settings.**
  - The reroot counts the tips that survive pruning, and pruning's size guard depends on which way
    each branch points.
  - These settings and this order (the `prune:`, `reroot:` and `gtdb:` blocks of
    `phylogenetic/defaults/config.yaml`) produced the trees pinion's corpora were built from.
  - The GTDB files are checked by sha256.
  - `prune_tree.py` and `reroot_tree.py` came from pinion's substitutions stage. Only comments and
    log text were changed (2026-11-22).
- **Corpus invariance was measured (2026-11-21).** The archived and re-dressed trees give
  byte-identical substitution corpora through the full prep chain (prune, gtdb reroot, branches,
  split, label, build), for all five trees.
  - The archived control also reproduced pinion's pinned corpus and labeled-tree shas exactly.
  - The labeled trees from the re-dressed input differ only by meta and `mlm_*`.
- **Genome ids** are `{prefix}_{accession.version}`, where the prefix is the lowercase NCBI phylum
  (`phyla.yaml`). `identify_batched.py` sets it at decompression. Tips equal genome ids.
- **Sequence order is sorted genome id.** `collect_markers.py` visits genomes in sorted order and
  `augur filter` keeps it. The order reaches VeryFastTree, so don't reorder inputs.

## Measured constants

- **Final trees** (`release/outputs.tsv`): 13,206 / 10,829 / 6,629 / 1,112 / 21,818 tips, 53,594
  in total, as the manuscript reports.
  - Of the 395,477 tips pruned, 395,076 go to the 4-leaf cap, 386 to the substitution-fraction cut
    and 15 to the divergence cut.
  - Each root is a new, bifurcating `NODE_ROOT`. Its crown-side branch is the only zero-length
    internal branch.

- **Archived trees** (tips / internal nodes / alignment nt):

  | key | tips | internal nodes | alignment nt |
  |---|---:|---:|---:|
  | actino | 53,232 | 9,730 | 615 |
  | bacillota | 122,009 | 7,894 | 396 |
  | bacter | 22,574 | 5,203 | 387 |
  | cyano | 2,475 | 852 | 417 |
  | pseudo | 248,781 | 16,748 | 489 |

  The root has 3 children in all five.
- **Missing `mlm_*` flags:** 3 actino tips and 12 pseudo tips have no `mlm_*` (dropped anyway).
- **Supports:** 585 of 852 cyano internal nodes carry `confidence`.
- **Amino-acid rules:** `---` is a gap, any other non-ACGT codon is `X`, stop is `*`. Table 1 =
  table 11 for plain translation.
- **Cyano snapshot at NCBI (2026-11-21):** 2,448 current, 4 previous (superseded versions,
  served), 23 suppressed. 22 suppressed ones were still served; `GCF_054690775.1` was not.
- **Rebuilds are not exact (cyano replay).**
  - Inputs, alignment and root sequence are identical. The tree differs at 7 near-tie splits:
    minimum-length (≈0.00055) branches, mostly SH 0.
  - Different VeryFastTree 4.0.5 builds (arm64 vs linux-64 AVX2) resolve those splits differently.
  - Never "fix" a published tree by rebuilding it. Compare with `compare_trees.py`.
- **GTDB-Tk reference:** `identify` reads only `markers/`. GTDB's r226 mockup package (27 MB)
  carries it: 16 Pfam + 152 TIGRFAM HMMs.
  - Its `PF00380.20.hmm` (sha256 `11dbcfe9…`) is the committed profile.

## Public-repo hygiene

- This repo will be public. Never name any of these in a committed file, a commit message or a
  published JSON:
  - private organisations, buckets, Nextstrain groups or repositories, including the ones the
    method was carved out of;
  - people other than the maintainer;
  - other markers or datasets;
  - server paths.
- The README states the history without names. Ask the user for the scan list; it is kept
  outside this repo on purpose.
- `release/archive/` must stay gitignored and unpublished.
