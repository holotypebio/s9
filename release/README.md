# release: the published final trees, from the 2026-09-09 full trees

The five full PF00380.20 trees were built on 2026-09-09 by an earlier, staged run of the method in
[`../phylogenetic/`](../phylogenetic/README.md), and their intermediates were not kept. Downstream
analyses were built on these exact trees: their topology, node names, mutations and root sequences.
So they are not rebuilt.
- **Re-dressed:** each full tree gets new metadata and nothing else.
- **Pruned and rerooted:** the result then goes through the same final-tree steps as
  `../phylogenetic/` (`../phylogenetic/rules/final_tree.smk`, with its `prune:`, `reroot:` and
  `gtdb:` settings).

## What changes, and what is checked

`scripts/redress_auspice.py` makes two changes to each archived full tree:
- **New `meta`:** title, `updated`, maintainers, build URL, data provenance, colorings, filters,
  display defaults and description all come from the phylogenetic workflow's own
  `defaults/auspice_config.json` and `defaults/description.md`, so a fresh build and the release
  look the same. `genome_annotations` is kept.
- **Dropped node attributes:** the per-tip `mlm_*` flags are removed. They marked an unrelated
  training-set selection, and nothing downstream reads them.

Everything else is written back unchanged, in the same compact JSON, to
`results/{key}/auspice_full.json`. Then:

| rule | what it does or checks |
|---|---|
| `verify_archive` | each archived tree matches `archive.tsv` (sha256 and size) |
| `check` | after dropping `mlm_*`, the full tree (every name, `div`, mutation and node attribute), the root sequences and the genome annotations are identical to the archive (`results/{key}/redress_check.json`) |
| `check_aa` | the archived amino-acid mutations and CDS root sequence re-derive exactly from the nucleotide mutations, with `../phylogenetic/scripts/derive_aa_mutations.py` (`results/{key}/aa_derivation.json`) |
| `prune`, `gtdb`, `reroot` | prune, then reroot where GTDB r226 roots the phylum. The reroot checks that every remaining node keeps its reconstructed sequence, and records the root edge in `results/{key}/reroot.json` |
| `validate` | `augur validate export-v2` on the full and the final tree |
| `outputs` | writes `outputs.tsv`: sha256, size and tip count of each final dataset and each full tree (committed) |

## The trees

The final trees, which are published:

| key | phylum | tips | internal nodes | codon alignment (nt) | nt mutations | aa mutations |
|---|---|---:|---:|---:|---:|---:|
| actino | Actinomycetota | 13,206 | 9,703 | 615 | 275,351 | 83,262 |
| bacillota | Bacillota | 10,829 | 7,853 | 396 | 175,509 | 35,121 |
| bacter | Bacteroidota | 6,629 | 5,182 | 387 | 115,792 | 23,036 |
| cyano | Cyanobacteriota | 1,112 | 841 | 417 | 26,657 | 3,902 |
| pseudo | Pseudomonadota | 21,818 | 16,703 | 489 | 442,799 | 98,150 |

The full trees they come from:

| key | phylum | tips | internal nodes | codon alignment (nt) | nt mutations | aa mutations |
|---|---|---:|---:|---:|---:|---:|
| actino | Actinomycetota | 53,232 | 9,730 | 615 | 525,802 | 130,208 |
| bacillota | Bacillota | 122,009 | 7,894 | 396 | 382,254 | 39,564 |
| bacter | Bacteroidota | 22,574 | 5,203 | 387 | 145,100 | 24,259 |
| cyano | Cyanobacteriota | 2,475 | 852 | 417 | 35,888 | 4,503 |
| pseudo | Pseudomonadota | 248,781 | 16,748 | 489 | 1,014,441 | 108,088 |

The full trees are heavily multifurcating. VeryFastTree, like FastTree, hangs tips with identical
aligned protein domains at zero length from one node, and the conserved S9 domain has many of them.
Pruning removes 395,477 of the 449,071 tips, almost all of them from these polytomies:
- **395,076 by the cap:** each node keeps at most four leaf children;
- **386 by the substitution-fraction cut;**
- **15 by the divergence cut.**

Per tree, the counts are in `logs/{key}/prune.txt`.

## Running

The archived trees are not distributed. The published datasets are on Nextstrain, and
`outputs.tsv` holds their checksums. With the archive in place:

```bash
conda activate s9
mkdir -p archive   # copy the five bac120-nt-full-{key}-PF00380.20.json files here
snakemake --cores 5
```

## Publishing

Publishing needs editor access to the holotypebio Nextstrain group:

```bash
nextstrain remote upload nextstrain.org/groups/holotypebio/ auspice/*.json
```

Underscores in a file name become path separators:
`bac120-nt-full_cyano_PF00380.20.json` is `nextstrain.org/groups/holotypebio/bac120-nt-full/cyano/PF00380.20`.
To check a published copy, download it and compare its sha256 with `outputs.tsv`:

```bash
nextstrain remote download nextstrain.org/groups/holotypebio/bac120-nt-full/cyano/PF00380.20 check.json
```

The full trees (`results/{key}/auspice_full.json`) are not published.
