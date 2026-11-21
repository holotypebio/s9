# s9: ribosomal protein S9 phylogenies across five bacterial phyla

Builds codon-level phylogenies of **ribosomal protein S9**, one per bacterial phylum, from every
RefSeq genome of five phyla. S9 is the GTDB bac120 marker PF00380.20.
- **Tree:** inferred from the conserved protein domain.
- **Mutations:** ancestral nucleotide sequences are reconstructed on the tree from the full-length
  codon alignment, so every branch carries in-frame substitutions, for empirical models of protein
  evolution.

The trees are on Nextstrain:

| phylum | tips | dataset |
|---|---:|---|
| Actinomycetota | 53,232 | [nextstrain.org/groups/holotypebio/bac120-nt-full/actino/PF00380.20](https://nextstrain.org/groups/holotypebio/bac120-nt-full/actino/PF00380.20) |
| Bacillota | 122,009 | [nextstrain.org/groups/holotypebio/bac120-nt-full/bacillota/PF00380.20](https://nextstrain.org/groups/holotypebio/bac120-nt-full/bacillota/PF00380.20) |
| Bacteroidota | 22,574 | [nextstrain.org/groups/holotypebio/bac120-nt-full/bacter/PF00380.20](https://nextstrain.org/groups/holotypebio/bac120-nt-full/bacter/PF00380.20) |
| Cyanobacteriota | 2,475 | [nextstrain.org/groups/holotypebio/bac120-nt-full/cyano/PF00380.20](https://nextstrain.org/groups/holotypebio/bac120-nt-full/cyano/PF00380.20) |
| Pseudomonadota | 248,781 | [nextstrain.org/groups/holotypebio/bac120-nt-full/pseudo/PF00380.20](https://nextstrain.org/groups/holotypebio/bac120-nt-full/pseudo/PF00380.20) |

## Data flow

```
NCBI RefSeq genome assemblies, per NCBI Taxonomy phylum
    ↓  ingest/        download (by committed accession.version list) → GTDB-Tk identify (Prodigal +
    ↓                 bac120 marker HMMs) → one PF00380.20 coding sequence per genome
ingest/results/{key}/markers/PF00380.20/{sequences.fasta, metadata.tsv}
    ↓  phylogenetic/  protein tree: hmmalign to the Pfam profile → VeryFastTree LG → augur refine
    ↓                 codons: FAMSA → back-translation → column floor → TreeTime on that tree
    ↓                 → augur export → amino-acid mutations derived from the nucleotide ones
phylogenetic/auspice/bac120-nt-full_{key}_PF00380.20.json
```

```
the five trees built 2026-09-09 (archived, not distributed)
    ↓  release/       new metadata, same tree, names, mutations and root sequence (checked)
release/auspice/bac120-nt-full_{key}_PF00380.20.json  →  nextstrain remote upload
```

Each workflow has its own README:
[`ingest/`](ingest/README.md), [`phylogenetic/`](phylogenetic/README.md) and
[`release/`](release/README.md).

## What is published, and how it was checked

The published trees are the ones every downstream analysis was built on. They were built on
2026-09-09 by an earlier run of this method, done in stages, whose intermediates were not kept:
- the protein trees were built separately from the codon reconstruction;
- branch supports and amino-acid mutations were added after export.

This repository does three things with them:
1. **Consolidates the method** into the `ingest/` and `phylogenetic/` workflows. They produce
   everything the published trees carry in one pass, supports and amino-acid mutations included.
2. **Republishes the 2026-09-09 trees** (`release/`) with corrected metadata and without per-tip
   flags from an unrelated training-set selection. The workflow checks:
   - **Unchanged content:** every node name, branch length, mutation and root sequence, against
     the archived files (sha256 in `release/archive.tsv`).
   - **Amino-acid mutations:** they re-derive exactly from the nucleotide mutations with the
     phylogenetic workflow's rules.
3. **Replays the smallest tree from public data.** All 2,475 cyano genomes are downloaded again by
   exact accession.version and run through both workflows, and the result is compared with the
   published cyano tree:
   - **Inputs: exact.** 2,474 genomes are still served; NCBI has withdrawn one suppressed
     assembly. For all 2,474, the replayed alignment row (nucleotide and protein) is identical to
     the published tip's, and so is the root sequence.
   - **Tree: identical except for near-ties.**
     - 845 of 852 clades are shared (Robinson–Foulds distance 14), and 838 keep their node name.
     - The 7 differing splits on each side all sit on minimum-length branches. 12 of the 14 have
       SH support 0.
     - Different builds of VeryFastTree 4.0.5 resolve them differently, so they cannot be rebuilt
       exactly. That is why the published trees are republished rather than rebuilt.
   - **Mutations: identical except at ambiguous sites.** 3,242 of 3,312 matched branches carry
     identical nucleotide mutations and 3,304 identical amino-acid mutations. The rest place a
     change one branch higher or lower at a few ambiguous sites.

   Details are in [`phylogenetic/README.md`](phylogenetic/README.md#replay-of-cyano-2026-11-21).
   The comparison is `phylogenetic/replay/cyano/summary.json`.

The other four trees are not rebuilt here. Together they cover about 446,000 genomes (roughly
600 GB compressed), a server-scale job.

## Quick start

```bash
conda env create -f environment.yml
conda activate s9

# 1. Download genomes and collect PF00380.20 (Docker running for GTDB-Tk). The cyano replay:
cd ingest
snakemake --cores 10 --directory replay-cyano --configfile defaults/replay-cyano.yaml

# 2. Build the tree from it, and compare with the published one
cd ../phylogenetic
snakemake --cores 10 --directory replay-cyano --configfile defaults/replay-cyano.yaml
python scripts/compare_trees.py \
    --reference ../release/auspice/bac120-nt-full_cyano_PF00380.20.json \
    --rebuilt replay-cyano/auspice/bac120-nt-full_cyano_PF00380.20.json \
    --output replay-cyano/compare.json

# Tests for all three workflows, from the repo root
cd .. && pytest
```

The reference tree in step 2 is the published one: download it from Nextstrain, or build it with
`release/` if you have the archive.

## Repository layout

```
phyla.yaml        the five phyla: keys, NCBI names, genome-id prefixes, dataset title
ingest/           genome download, GTDB-Tk identify, PF00380.20 collection; snapshots/ holds the
                  accession lists behind the 2026-09-09 trees
phylogenetic/     protein tree, codon reconstruction, export; the Pfam profile; tree comparison
release/          re-dressing and checking the 2026-09-09 trees for publication
environment.yml   the s9 conda environment (GTDB-Tk runs in its container)
pytest.ini        runs all three test suites
```

## Using the output

- **Names.** The datasets are `bac120-nt-full_{key}_PF00380.20.json`. Underscores become path
  separators on Nextstrain (`bac120-nt-full/{key}/PF00380.20`).
  - Downstream analyses namespace node ids with the analysis key `bac120-nt-full-{key}-PF00380.20`
    (all hyphens) as `sha256("{analysis}|{node name}")[:20]`.
  - Never rename a key, and never rename a node.
- **Tips** are `{phylum}_{RefSeq assembly accession.version}`, for example
  `cyanobacteriota_GCF_000007925.1`. Each tip carries `genome_id`, `phylum` and `length` (the CDS
  length in nucleotides, stop codon included).
- **Coordinates.** Positions are columns of each tree's codon alignment (`nuc`):

  | tree | alignment length (nt) |
  |---|---:|
  | actino | 615 |
  | bacillota | 396 |
  | bacter | 387 |
  | cyano | 417 |
  | pseudo | 489 |

  The PF00380.20 CDS spans the whole alignment, so its amino-acid positions are codon columns.
  They are not residue numbers in any reference protein, and they differ between trees.
- **Divergence units.** `div` is the protein tree's branch length, in **amino-acid** substitutions
  per site.
- **Rooting.** The trees are unrooted. The root is VeryFastTree's arbitrary trifurcation, so
  branches between it and the true root carry their substitutions in the wrong direction. Root the
  tree before using mutation direction there.
- **Supports.** `confidence` on internal nodes is VeryFastTree's SH-like local support. It is
  absent where VeryFastTree reported none.
- **Polytomies.** Tips whose aligned PF00380.20 domains are identical hang at zero length from one
  node, as a polytomy when there are more than two. This is VeryFastTree's handling of duplicate
  sequences. The domain is conserved, so polytomies are common: cyano's 2,475 tips carry only 588
  distinct aligned domains.
  - Otherwise the trees are binary, apart from the root's trifurcation.
  - No internal branch has zero length.

## Data sources and citation

Every external dataset the build uses is listed here; cite the sources behind the outputs you use.
The DOIs were checked against Crossref on 2026-11-21.

| source | what the build uses | version | cite |
|---|---|---|---|
| NCBI RefSeq | genome assemblies of the five phyla, all assembly levels | downloaded in the first half of 2026; accession.versions in `ingest/snapshots/2026-09-09/` | O'Leary NA et al. (2016) Reference sequence (RefSeq) database at NCBI: current status, taxonomic expansion, and functional annotation. *Nucleic Acids Res* 44:D733–D745. [doi:10.1093/nar/gkv1189](https://doi.org/10.1093/nar/gkv1189) |
| NCBI Datasets | genome download | CLI 18.41.1 (replay) | O'Leary NA et al. (2024) Exploring and retrieving sequence and metadata for species across the tree of life with NCBI Datasets. *Sci Data* 11:732. [doi:10.1038/s41597-024-03571-y](https://doi.org/10.1038/s41597-024-03571-y) |
| GTDB | the bac120 marker set and the GTDB-Tk r226 marker HMMs | release 226 | Parks DH et al. (2022) GTDB: an ongoing census of bacterial and archaeal diversity through a phylogenetically consistent, rank normalized and complete genome-based taxonomy. *Nucleic Acids Res* 50:D785–D794. [doi:10.1093/nar/gkab776](https://doi.org/10.1093/nar/gkab776) |
| Pfam | PF00380.20 (Ribosomal_S9) profile HMM (`phylogenetic/defaults/PF00380.20.hmm`, the GTDB-Tk r226 copy: identical to `hmmfetch` from Pfam 33.1's `Pfam-A.hmm` apart from the HMMER version in its first line) | 33.1 | Mistry J et al. (2021) Pfam: the protein families database in 2021. *Nucleic Acids Res* 49:D412–D419. [doi:10.1093/nar/gkaa913](https://doi.org/10.1093/nar/gkaa913) |
| TIGRFAMs | marker HMMs that compete for each gene's top hit in GTDB-Tk | 15.0 | Haft DH et al. (2013) TIGRFAMs and Genome Properties in 2013. *Nucleic Acids Res* 41:D387–D395. [doi:10.1093/nar/gks1234](https://doi.org/10.1093/nar/gks1234) |

### Software

Versions are pinned in `environment.yml` (and the GTDB-Tk container digest in
`ingest/defaults/config.yaml`). They are the versions of the replay. The 2026-09-09 build used
VeryFastTree 4.0.5; its other tool versions were not recorded.

| tool (version) | citation |
|---|---|
| GTDB-Tk (2.6.1) | Chaumeil PA, Mussig AJ, Hugenholtz P, Parks DH (2022) *Bioinformatics* 38:5315–5316, [doi:10.1093/bioinformatics/btac672](https://doi.org/10.1093/bioinformatics/btac672) |
| Prodigal (2.6.3, in GTDB-Tk) | Hyatt D et al. (2010) *BMC Bioinformatics* 11:119, [doi:10.1186/1471-2105-11-119](https://doi.org/10.1186/1471-2105-11-119) |
| HMMER (3.4; 3.3.2 in GTDB-Tk) | Eddy SR (2011) *PLoS Comput Biol* 7:e1002195, [doi:10.1371/journal.pcbi.1002195](https://doi.org/10.1371/journal.pcbi.1002195) |
| VeryFastTree (4.0.5) | Piñeiro C, Abuín JM, Pichel JC (2020) *Bioinformatics* 36:4658–4659, [doi:10.1093/bioinformatics/btaa582](https://doi.org/10.1093/bioinformatics/btaa582); FastTree 2: Price MN, Dehal PS, Arkin AP (2010) *PLoS ONE* 5:e9490, [doi:10.1371/journal.pone.0009490](https://doi.org/10.1371/journal.pone.0009490) |
| RAxML-NG (2.0.3; rescue only) | Kozlov AM et al. (2019) *Bioinformatics* 35:4453–4455, [doi:10.1093/bioinformatics/btz305](https://doi.org/10.1093/bioinformatics/btz305) |
| FAMSA (2.4.1) | Deorowicz S, Debudaj-Grabysz A, Gudyś A (2016) *Sci Rep* 6:33964, [doi:10.1038/srep33964](https://doi.org/10.1038/srep33964) |
| TreeTime (0.12.1) | Sagulenko P, Puller V, Neher RA (2018) *Virus Evol* 4:vex042, [doi:10.1093/ve/vex042](https://doi.org/10.1093/ve/vex042) |
| augur (34.1.4) | Huddleston J et al. (2021) *J Open Source Softw* 6:2906, [doi:10.21105/joss.02906](https://doi.org/10.21105/joss.02906) |
| Nextstrain / Auspice | Hadfield J et al. (2018) *Bioinformatics* 34:4121–4123, [doi:10.1093/bioinformatics/bty407](https://doi.org/10.1093/bioinformatics/bty407) |
| Snakemake (9.27.0) | Mölder F et al. (2021) *F1000Research* 10:33, [doi:10.12688/f1000research.29032.2](https://doi.org/10.12688/f1000research.29032.2) |
