This dataset is a codon-level phylogeny of **ribosomal protein S9** (GTDB bac120 marker PF00380.20)
across the RefSeq genomes of one bacterial phylum. It is one of five, one per phylum: Actinomycetota,
Bacillota, Bacteroidota, Cyanobacteriota and Pseudomonadota.

**Data.**
- **Genomes:** every NCBI RefSeq assembly of the phylum (all assembly levels), downloaded by NCBI
  Taxonomy phylum in the first half of 2026.
- **Gene calls:** GTDB-Tk `identify` calls genes with Prodigal and assigns each to its top-hit
  bac120 marker, using the GTDB release 226 marker set (Pfam 33.1 and TIGRFAMs 15.0).
- **One sequence per genome:** each genome contributes one PF00380.20 coding sequence. Where it has
  several, the copy closest to the marker's median length is kept.
- **Tip names:** `{phylum}_{RefSeq assembly accession.version}`.

**Methods.**
1. **Tree:** inferred from proteins. Coding sequences are translated (table 11) and aligned to the
   Pfam PF00380.20 profile with `hmmalign --trim`, keeping match columns only. The tree is built
   with VeryFastTree (LG, one thread).
2. **Divergence and support:** branch lengths (`div`) are in amino-acid substitutions per site.
   Branch support is VeryFastTree's SH-like local support.
3. **Codon alignment:** full-length coding sequences are translated, aligned as proteins with FAMSA
   and back-translated to a codon alignment. Columns occupied by fewer than max(15, 2% of
   sequences) sequences are dropped.
4. **Ancestral sequences:** reconstructed by TreeTime on the protein tree, keeping terminal gaps as
   gaps.
5. **Amino-acid mutations:** derived from the nucleotide reconstruction.
6. **Phylum:** reconstructed with `augur traits`.
7. **Pruning:** small subtrees (at most 20 tips) on stem branches longer than 1.0 amino-acid
   substitutions per site, or carrying point substitutions at more than 20% of gene positions, are
   removed, and each node keeps at most four leaf children.
8. **Rooting:** the tree is rooted on the edge that best separates the phylum's basal lineages from
   its crown in the GTDB release 226 species tree, with tips mapped to GTDB species representatives
   by accession. The new root is `NODE_ROOT`.

**Coordinates.** Positions are columns of the codon alignment (`nuc`). The PF00380.20 CDS spans
the whole alignment, so amino-acid positions are codon columns, not residue numbers in any
reference protein.

**Build.** The full trees, every genome on VeryFastTree's arbitrary root, were built on 2026-09-09.
This tree is the full tree pruned and rerooted as above: every remaining node keeps its name and
reconstructed sequence. Code: [github.com/holotypebio/s9](https://github.com/holotypebio/s9).
