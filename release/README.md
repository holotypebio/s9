# release: the published 2026-09-09 trees

The five PF00380.20 trees were built on 2026-09-09 by an earlier, staged run of the method in
[`../phylogenetic/`](../phylogenetic/README.md), and their intermediates were not kept. Downstream
analyses were built on these exact trees: their topology, node names, mutations and root sequences.
So they are published as they are, with new metadata.

## What changes, and what is checked

`scripts/redress_auspice.py` makes two changes:
- **New `meta`:** title, `updated`, maintainers, build URL, data provenance, colorings, filters,
  display defaults and description all come from the phylogenetic workflow's own
  `defaults/auspice_config.json` and `defaults/description.md`, so a fresh build and the release
  look the same. `genome_annotations` is kept.
- **Dropped node attributes:** the per-tip `mlm_*` flags are removed. They marked an unrelated
  training-set selection, and nothing downstream reads them.

Everything else is written back unchanged, in the same compact JSON, and the workflow checks it:

| rule | check |
|---|---|
| `verify_archive` | each archived tree matches `archive.tsv` (sha256 and size) |
| `check` | after dropping `mlm_*`, the tree (every name, `div`, mutation and node attribute), the root sequences and the genome annotations are identical to the archive (`results/{key}/redress_check.json`) |
| `check_aa` | the archived amino-acid mutations and CDS root sequence re-derive exactly from the nucleotide mutations, with `../phylogenetic/scripts/derive_aa_mutations.py` (`results/{key}/aa_derivation.json`) |
| `validate` | `augur validate export-v2` |
| `outputs` | writes `outputs.tsv`, the sha256 and size of each published file (committed) |

## The trees

| key | phylum | tips | internal nodes | codon alignment (nt) | nt mutations | aa mutations |
|---|---|---:|---:|---:|---:|---:|
| actino | Actinomycetota | 53,232 | 9,730 | 615 | 525,802 | 130,208 |
| bacillota | Bacillota | 122,009 | 7,894 | 396 | 382,254 | 39,564 |
| bacter | Bacteroidota | 22,574 | 5,203 | 387 | 145,100 | 24,259 |
| cyano | Cyanobacteriota | 2,475 | 852 | 417 | 35,888 | 4,503 |
| pseudo | Pseudomonadota | 248,781 | 16,748 | 489 | 1,014,441 | 108,088 |

The trees are heavily multifurcating. VeryFastTree, like FastTree, hangs tips with identical aligned
protein domains at zero length from one node, and the conserved S9 domain has many of them.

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
