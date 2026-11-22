# phylogenetic: PF00380.20 coding sequences to Auspice trees

Builds one codon-level phylogeny of PF00380.20 (ribosomal protein S9) per phylum from ingest's
coding sequences. This is the method behind the 2026-09-09 trees, consolidated into one workflow.
[`../release/`](../release/README.md) publishes those trees themselves.

## Method

The tree comes from the conserved protein domain; the mutations come from the full-length codon
alignment reconstructed on that tree.

**Protein tree** (`results/{key}/tree/`)
1. **translate, filter:** the coding sequences are translated with table 11. `augur filter`, with
   no length filter and no subsampling, passes every sequence through in input order (sorted
   genome id).
2. **align_tree, trim_tree:** `hmmalign --trim` aligns them to the Pfam 33.1 PF00380.20 profile
   (`defaults/PF00380.20.hmm`). Insert-state columns are discarded and columns with no residue are
   dropped.
3. **tree:** VeryFastTree, LG model, one thread.
   - VeryFastTree is nondeterministic with more threads.
   - Past `vft_timeout` (30 min), a RAxML-NG `--search1` LG+G rescue with `--seed 42` builds the
     tree instead.
   - The tree is unrooted. Its root is VeryFastTree's arbitrary trifurcation, and nothing here
     moves it.
4. **trim_for_refine, refine:**
   - `augur refine --branch-length-inference input` names the internal nodes `NODE_0000000…` in
     preorder.
   - It keeps the branch lengths and VeryFastTree's SH-like supports (`confidence`), and keeps the
     root.
   - It reads the alignment restricted to columns at least 0.1% occupied.
5. **traits:** `augur traits` reconstructs `phylum`. Each tree has one phylum, so this is constant.

**Codons on that tree** (`results/{key}/codons/`)
1. **proteins, align_codons, backtranslate:** the full-length coding sequences are translated again
   (table 1; Biopython translates tables 1 and 11 identically), with internal stops written as `X`.
   They are aligned with FAMSA and back-translated to codons, so every gap is a whole codon.
2. **floor:** columns with fewer than max(15, ⌈2% × sequences⌉) residues are dropped (2 below 30
   sequences).
3. **ancestral, node_data:** TreeTime reconstructs ancestral sequences on the protein tree, with
   `--keep-overhangs` so terminal gaps stay gaps. If TreeTime fails, it retries once with the floor
   at 250.

**Export**
1. **export:** `augur export v2` with `defaults/auspice_config.json` and `defaults/description.md`,
   root sequence inline.
2. **derive_aa:** `scripts/derive_aa_mutations.py` adds the PF00380.20 CDS (the whole alignment),
   its root sequence and per-branch amino-acid mutations. They are derived from the nucleotide
   reconstruction: `---` is a gap, any other incomplete codon is `X`. This is the full tree,
   `results/{key}/auspice_full.json`.

**Final tree** (`rules/final_tree.smk`, which `../release/` also uses)
1. **prune:** `scripts/prune_tree.py` with the `prune:` settings. It cuts subtrees of at most 20 tips
   whose stem branch is longer than 1.0 amino-acid substitutions per site, or carries point
   substitutions at more than 20% of gene positions. Each node then keeps at most 4 leaf children,
   chosen by name; internal children are always kept.
2. **gtdb, reroot:** `scripts/reroot_tree.py --method gtdb` roots the tree where the GTDB r226
   species tree roots the phylum (`gtdb` in `../phyla.yaml`).
   - Tips are mapped to GTDB species representatives by accession.
   - Walking down from the phylum's GTDB node, sibling lineages of the crown join the basal set
     until it holds at least 10 tips.
   - The root goes on the edge that best separates basal from crown tips, as a new node
     `NODE_ROOT`.
   - Mutations on the edges between the old and new root are reversed. The script checks that
     every node keeps its reconstructed sequence.
   - `results/{key}/reroot.json` records the root edge and the votes.
   - The GTDB tree and taxonomy are downloaded and checked against the sha256s in the `gtdb:`
     config.
3. **validate:** `augur validate export-v2` on the full and the final tree.

**The order is load-bearing: prune, then reroot.** The reroot counts the tips that survive
pruning, and pruning's size guard depends on which way each branch points. These settings and
this order produced the trees every downstream analysis was built on.

`div` is the protein tree's branch length, in amino-acid substitutions per site, from the root.

## Running

```bash
conda activate s9

# The cyano tree from the replayed ingest (../ingest/replay-cyano), in its own working directory
snakemake --cores 10 --directory replay-cyano --configfile defaults/replay-cyano.yaml

# All five phyla from ../ingest/results (pseudo, ~249,000 tips, needs a large-memory host)
snakemake --cores 16
```

## Outputs

| path | contents |
|---|---|
| `results/{key}/tree/aligned.fasta` | hmmalign protein alignment |
| `results/{key}/tree/tree_raw.nwk`, `tree.nwk` | VeryFastTree tree; refined, with node names |
| `results/{key}/tree/branch_lengths.json`, `traits.json` | augur node data |
| `results/{key}/codons/floored.fasta` | the codon alignment TreeTime reconstructs on |
| `results/{key}/muts.json` | nucleotide mutations and root sequence (augur node data) |
| `results/{key}/auspice_full.json` | the full tree: every genome, VeryFastTree's arbitrary root |
| `results/{key}/pruned.json`, `reroot.json` | the pruned tree; the reroot's record |
| `auspice/bac120-nt-full_{key}_PF00380.20.json` | the final tree: the Auspice dataset |
| `data/gtdb/r226/` | GTDB's bac120 species tree and taxonomy |
| `logs/{key}/tree.txt` | records which builder made the tree (`builder: VeryFastTree` or `RAxML-NG`) |

## Comparing with the published tree

`scripts/compare_trees.py` compares a rebuilt dataset with a reference, measuring and not gating:
- tip sets;
- per-tip sequences rebuilt from root + mutations;
- clades (with the Robinson–Foulds distance) and their node names;
- for matched nodes: mutations, `div` and supports.

The committed comparisons were made against `../release/`'s trees, which need the archive:

```bash
# Full trees
python scripts/compare_trees.py \
    --reference ../release/results/cyano/auspice_full.json \
    --rebuilt replay-cyano/results/cyano/auspice_full.json \
    --output replay/cyano/summary.json

# Final trees. Without the archive, download the published dataset from Nextstrain as the reference.
python scripts/compare_trees.py \
    --reference ../release/auspice/bac120-nt-full_cyano_PF00380.20.json \
    --rebuilt replay-cyano/auspice/bac120-nt-full_cyano_PF00380.20.json \
    --output replay/cyano/summary_final.json
```

## Replay of cyano (2026-11-21)

This workflow ran on the replayed ingest of the 2,474 cyano genomes NCBI still serves (see
[`../ingest/README.md`](../ingest/README.md#replay-of-cyano-2026-11-21)), on an Apple-silicon Mac,
in 14 seconds. `replay/cyano/summary.json` is the `compare_trees.py` output against the published
full tree:

| measured | published | replay | same |
|---|---:|---:|---:|
| tips | 2,475 | 2,474 | 2,474 |
| codon alignment length (nt) | 417 | 417 | ✓ |
| alignment rows, nt and PF00380.20 CDS (shared tips) | | | 2,474 of 2,474 |
| root sequence, nt and CDS | | | ✓ |
| clades (on shared tips) | 852 | 852 | 845 (Robinson–Foulds 14) |
| node names of shared clades | | | 838 of 845 |
| matched nodes (same clade and name, and tips): nt mutations | | | 3,242 of 3,312 |
| matched nodes: amino-acid mutations | | | 3,304 of 3,312 |
| amino-acid mutations in total | 4,503 | 4,503 | |
| internal nodes with `confidence` | 585 | 585 | largest difference 0.69 |
| largest `div` difference | | | 0.0021 |

The metadata, the node attributes and the genome annotations are the same as the published
tree's. So the one-pass workflow produces everything the staged build did.

**The protein tree differs only at unsupported, minimum-length splits.**
- The 7 clades in each tree but not the other all sit on branches of 0.00053–0.00055 amino-acid
  substitutions per site, VeryFastTree's minimum. The median internal branch is 0.0089.
- 12 of those 14 branches have SH-like support 0.
- **Not the missing genome.** `GCF_054690775.1`'s sequence is identical to 36 other tips'.
  Rebuilding with it added back gives the same 14 clades.
- **The build decides.** The bioconda linux-64 build of VeryFastTree 4.0.5 (AVX2, run under
  emulation) resolves these splits a third way on the same alignment:
  - Robinson–Foulds distance 18 against both the published tree and the arm64 replay;
  - again only on minimum-length branches.

  The CPU and build behind the published trees were not recorded, so these splits cannot be rebuilt
  exactly. That is why `release/` republishes the 2026-09-09 trees instead of rebuilding them.

**Node names** shift only inside the rearranged subtrees (`NODE_0000011`–`12` and
`NODE_0000099`–`109`): preorder numbering resynchronises after each one.

**Mutations differ only where an ancestral state is ambiguous.**
- Of the 70 matched nodes with different nucleotide mutations, 13 are next to a rearranged split.
- The other 57 fall at 14 alignment sites, mostly 189 and 114: the same change placed one branch
  higher or lower.
- **Isolating TreeTime.** On the published topology itself, the replay's codon alignment and
  TreeTime 0.12.1 reproduce the root sequence and the nucleotide mutations of 3,309 of 3,327
  branches. The other 18 are alternative ancestral states at five sites (108, 153, 171, 285, 327).
  The TreeTime version of the original run was not recorded.

**The final tree** (`replay/cyano/summary_final.json`, after the final-tree steps were added on
2026-11-22):
- **Tips:** pruning keeps exactly the published tree's 1,112 tips. The genome NCBI no longer serves
  is one of those the per-node cap drops.
- **Root:** the reroot picks the same edge (above `NODE_0000579`) from the same lineages: 14 basal
  and 932 crown tips, none misplaced. It reverses mutations on the same 20 edges, 260 against the
  published 261.
- **Alignment rows and root sequence:** identical for all 1,112 tips.
- **Clades:** 828 of 835 shared (Robinson–Foulds 14), 821 with the same name. These are the same 7
  near-tie splits as in the full tree.
- **Matched nodes:** nucleotide mutations identical on 1,863 of 1,933, amino-acid mutations on
  1,925.
