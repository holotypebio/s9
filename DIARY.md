# s9 diary

Newest first. Episodic history: what was done, measured and decided. Invariants belong in CLAUDE.md.

## 2026-11-22: the final trees move here

**Why.**
- The pinion manuscript's Methods end `## Ribosomal protein S9 phylogenies` with pruning, the cap of 4 leaf
  children and GTDB rooting ("the final S9 trees contain 53,594 tips"), before `## Substitutions`. Those steps
  ran in the data-prep for pinion's corpora.
- They now run here, and pinion's substitutions stage starts from the final trees.
- Decided with the user: the Nextstrain datasets become the final trees, at the same paths. The full trees are
  build intermediates.

**What changed.**
- `phylogenetic/rules/final_tree.smk`, included by both `phylogenetic/` and `release/`, runs:
  1. `gtdb`: GTDB r226 `bac120_r226.tree` + `bac120_taxonomy_r226.tsv.gz`, sha256-checked. GTDB still serves
     exactly the bytes the corpora were built with.
  2. `prune` (1.0 / 0.2 / 20 / 4);
  3. `reroot` (`--method gtdb`, `p__{Phylum}` from `phyla.yaml`, min basal 10).
- The settings live in `phylogenetic/defaults/config.yaml`.
- `prune_tree.py` and `reroot_tree.py` (+ tests) were copied from pinion, which no longer keeps them. Only
  comments and a log string changed.
- The full trees moved to `results/{key}/auspice_full.json`.
- `outputs.tsv` now lists the final and the full trees, with tip counts.
- The description now covers pruning and rooting. `updated` was bumped to 2026-11-22.

**Measured.**
- **Final trees:** 13,206 / 10,829 / 6,629 / 1,112 / 21,818 tips = 53,594, exactly the manuscript.
  - Removed: 395,477 tips. 395,076 went to the cap, 386 to the substitution-fraction cut and 15 to the
    divergence cut.
  - Every root is a bifurcating `NODE_ROOT`. Its crown-side branch is the only zero-length internal branch.
  - Every polytomy is all zero-length leaves.
  - Misplaced tips at the root: actino 1, bacillota 5, pseudo 5.
- **Against the 2026-11-21 corpus-invariance experiment:** each final tree equals that experiment's
  `auspice_raw.json` except in `meta`, and each `reroot.json` is identical.
- **In pinion:** the stage, now without pruning, rebuilt all five corpora byte-identical to their pins.
  - The labeled trees differ from the old pins only in `meta` and `mlm_*`.
  - The narrow MLM corpus (pinned), actino's uncapped scoring corpus and the fitness annotation are unchanged.
- **Cyano replay, final tree** (`phylogenetic/replay/cyano/summary_final.json`):
  - pruning keeps exactly the published 1,112 tips. The withdrawn genome is one the cap drops anyway;
  - the reroot picks the same edge (above `NODE_0000579`, 14 basal / 932 crown) and flips 260 vs 261 mutations;
  - alignment rows and root sequence are identical;
  - 828 of 835 clades are shared: the same 7 near-ties.

**Next.** The user uploads the five final trees to Nextstrain, replacing the full trees.

## 2026-11-21: carve-out, release and cyano replay

**Starting point.**
- **Where the trees came from.** The five S9 trees downstream analyses were built on are the
  2026-09-09 PF00380.20 nt-full exports, archived byte for byte (sha256 in `release/archive.tsv`).
  They came from a staged build:
  1. genomes by NCBI phylum, then GTDB-Tk identify, then collection;
  2. an aa-core protein tree (hmmalign --trim, VeryFastTree LG on one thread, augur refine,
     augur traits);
  3. a separate nt-full pass (FAMSA, back-translation, floor max(15, 2%), TreeTime
     `--keep-overhangs` on the copied aa-core tree, export);
  4. patches after export: supports joined back, the genome_id coloring, amino-acid mutations
     and per-tip training flags added, title set.
- **What was lost.** The intermediates are gone, and the download lists were never recorded.

**Decisions** (with the user):
- the archived trees stay canonical and are re-dressed, not rebuilt;
- the method is consolidated into `ingest/` + `phylogenetic/`;
- it is validated by replaying cyano from public data;
- Nextstrain paths mirror the analysis keys (`bac120-nt-full/{key}/PF00380.20`);
- rooting stays downstream, in pinion's prep.

**Measured before any repo work:**
- **Amino-acid mutations.** Re-deriving them from the nucleotide mutations (`---` → `-`, any
  other non-ACGT codon → `X`, standard code) reproduces all five trees' amino-acid mutations,
  their order and the CDS root sequences exactly. `release/` now checks this (`check_aa`).
- **Corpora.** The substitutions prep chain (prune 1.0/0.2/20/4, GTDB r226 reroot, branches,
  split 0.1/5/0.01/42, label, build max_subs 10, zstd 10) produces byte-identical corpora from
  archived and re-dressed trees, for all five.
  - The archived control reproduced pinion's pinned corpus and labeled-tree shas exactly.
  - So the reroot script as later committed matches the uncommitted one the corpora were built
    with.

**Release.**
- `mlm_*` attributes dropped: actino 159,687, bacillota 366,027, bacter 67,722, cyano 7,425,
  pseudo 746,307.
- All `check`, `check_aa` and `augur validate` pass. Checksums are in `release/outputs.tsv`.

**GTDB-Tk without the 141 GB package.**
- `identify` needs only the reference's `markers/`. GTDB's r226 mockup (27 MB) has it: 16 Pfam
  and 152 TIGRFAM HMMs, `VERSION_DATA=r226`.
- GTDB-Tk 2.6.1 (the current release when cyano was ingested, February 2026) runs in its amd64
  container under emulation: Prodigal 2.6.3, HMMER 3.3.2. The pilot suggested about 2 s per
  genome on 10 cores; the full cyano run took 3.5 s.
- **Pilot, 11 cyano genomes:**
  - every accession.version is still current;
  - each genome has exactly one PF00380.20 call;
  - each published tip's alignment row is an in-order codon subsequence of its CDS (the CDS has
    one more codon, the stop).

**Cyano replay.**
- **Ingest** (2 h 26 min):
  - download 2 min, 2,474 of 2,475; `GCF_054690775.1` is suppressed and no longer served;
  - identify 2 h 23 min;
  - collect 1 min. 10 genomes had several calls and were resolved by length.
- **Inputs exact.** Each published row is the replayed CDS without its stop codon: whole for 2,447
  genomes, and minus floor-dropped codons for 27. None differs.
- **Phylogenetic** (14 s). `compare_trees.py` → `phylogenetic/replay/cyano/summary.json`:
  - alignment rows and root sequence identical;
  - 845 of 852 clades shared (RF 14), 838 of 845 names the same;
  - nt mutations identical on 3,242 of 3,312 matched nodes, aa mutations on 3,304.
- **Diagnostics, run in scratch and not kept:**
  1. **Add-back.** The missing genome's sequence was rebuilt from the 36 tips with an identical
     row, whose full CDS are all the same, and added to the input. Same 14 clades. Not the cause.
  2. **Near-ties.** All 14 differing clades sit on 0.00053–0.00055 branches (VeryFastTree's
     minimum); 12 have SH 0.
  3. **Build.** bioconda linux-64 VeryFastTree 4.0.5 (`AVX2 with SSE3`, under Rosetta), run on
     the replay's `aligned.fasta`, gives RF 18 against both the published tree and the arm64 build
     (`OpenMP` only). Again only minimum-length branches. The near-tie resolution depends on the
     build/CPU path, and the original's was not recorded.
  4. **TreeTime alone.** `treetime ancestral --keep-overhangs` on the published topology (newick
     rebuilt from `div`) and the add-back floored alignment reproduces the root sequence and 3,309
     of 3,327 branches' nt mutations. The other 18 are alternative states at sites 108, 153, 171,
     285 and 327.
  5. **On the replay tree,** 57 of the 70 nt-mutation differences are away from any rearrangement,
     at 14 sites (189 ×15, 114 ×10, …): the same change placed one branch up or down.
- **README claims checked:**
  - **Node names:** preorder confirmed in TreeTime 0.12.1 (`get_nonterminals(order='preorder')`).
  - **Polytomies:** in all five trees, every polytomy below the root is all zero-length tips, and
    no internal branch has zero length. In cyano, those tips share an identical aligned domain
    (588 distinct domains across 2,474 tips).
- **Runtime.** The full identify run measured 3.5 s per genome, not the pilot's 2 s. Docs updated.
