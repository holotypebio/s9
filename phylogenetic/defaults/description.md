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
2. **Rooting:** none. The root is VeryFastTree's arbitrary one, so branches between it and the true
   root carry their substitutions in the wrong direction.
3. **Divergence and support:** branch lengths (`div`) are in amino-acid substitutions per site.
   Branch support is VeryFastTree's SH-like local support.
4. **Codon alignment:** full-length coding sequences are translated, aligned as proteins with FAMSA
   and back-translated to a codon alignment. Columns occupied by fewer than max(15, 2% of
   sequences) sequences are dropped.
5. **Ancestral sequences:** reconstructed by TreeTime on the protein tree, keeping terminal gaps as
   gaps.
6. **Amino-acid mutations:** derived from the nucleotide reconstruction.
7. **Phylum:** reconstructed with `augur traits`.

**Coordinates.** Positions are columns of the codon alignment (`nuc`). The PF00380.20 CDS spans
the whole alignment, so amino-acid positions are codon columns, not residue numbers in any
reference protein.

**Build.** The trees were built on 2026-09-09. This copy has the same tree, node names, mutations
and root sequence, with updated metadata. Code: [github.com/holotypebio/s9](https://github.com/holotypebio/s9).
