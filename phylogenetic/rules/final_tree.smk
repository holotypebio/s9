"""
The final tree, shared by phylogenetic/ and release/: the full tree, pruned, then rerooted.

1. prune: cut small subtrees on over-long or over-mutated stem branches, and keep at most
   `max_per_parent` leaf children per node (scripts/prune_tree.py)
2. reroot: move the root to the edge that best separates the phylum's basal lineages from its crown
   in the GTDB r226 species tree, with tips mapped to GTDB species representatives by accession
   (scripts/reroot_tree.py). The new root is `NODE_ROOT`; every other node keeps its name and its
   reconstructed sequence (the script checks this).

The order is load-bearing: the reroot counts the tips that survive pruning, and pruning's size guard
depends on which way each branch points.

The including Snakefile defines PHYLA (../phyla.yaml), FULL_TREE and FINAL_TREE (paths with {key}),
and puts the `prune`, `reroot` and `gtdb` blocks of phylogenetic/defaults/config.yaml in `config`.
"""

import os.path

FINAL_SCRIPTS = os.path.join(os.path.dirname(workflow.current_basedir), "scripts")
_PRUNE_FLAGS = {
    "max_branch_divergence": "--max-branch-divergence",
    "max_branch_substitution_fraction": "--max-branch-substitution-fraction",
    "max_subtree_tips": "--max-subtree-tips",
    "max_per_parent": "--max-per-parent",
}


def prune_flags():
    return " ".join(f"{flag} {config['prune'][key]}" for key, flag in _PRUNE_FLAGS.items()
                    if config["prune"].get(key) is not None)


rule gtdb:
    """GTDB r226's bac120 species tree and taxonomy (the reroot's reference), checked by sha256."""
    output:
        tree = "data/gtdb/r226/bac120_r226.tree",
        taxonomy = "data/gtdb/r226/bac120_taxonomy_r226.tsv.gz"
    params:
        tree_url = config["gtdb"]["tree"]["url"],
        tree_sha = config["gtdb"]["tree"]["sha256"],
        taxonomy_url = config["gtdb"]["taxonomy"]["url"],
        taxonomy_sha = config["gtdb"]["taxonomy"]["sha256"]
    shell:
        r"""
        fetch() {{
            curl -fsSL --retry 3 -o "$3.tmp" "$1"
            python3 -c "import hashlib,sys; h=hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest(); sys.exit(0 if h==sys.argv[2] else f'{{sys.argv[1]}}: sha256 {{h}} != {{sys.argv[2]}}')" "$3.tmp" "$2"
            mv "$3.tmp" "$3"
        }}
        fetch {params.tree_url:q} {params.tree_sha} {output.tree:q}
        fetch {params.taxonomy_url:q} {params.taxonomy_sha} {output.taxonomy:q}
        """


rule prune:
    """Outlier cuts and the per-parent tip cap, before the reroot."""
    input:
        json = FULL_TREE
    output:
        json = "results/{key}/pruned.json"
    params:
        flags = prune_flags()
    log:
        "logs/{key}/prune.txt"
    shell:
        r"""
        python3 {FINAL_SCRIPTS}/prune_tree.py --input {input.json:q} --output {output.json:q} \
            {params.flags} 2>&1 | tee {log:q}
        """


rule reroot:
    """Root where GTDB r226 roots the phylum; records the root edge and tip votes in reroot.json."""
    input:
        json = "results/{key}/pruned.json",
        tree = "data/gtdb/r226/bac120_r226.tree",
        taxonomy = "data/gtdb/r226/bac120_taxonomy_r226.tsv.gz"
    output:
        json = FINAL_TREE,
        stats = "results/{key}/reroot.json"
    params:
        taxon = lambda wc: PHYLA["phyla"][wc.key]["gtdb"],
        release = config["reroot"]["gtdb_release"],
        min_basal = config["reroot"]["min_basal_tips"]
    log:
        "logs/{key}/reroot.txt"
    shell:
        r"""
        python3 {FINAL_SCRIPTS}/reroot_tree.py --input {input.json:q} --output {output.json:q} \
            --stats {output.stats:q} --method gtdb --gtdb-tree {input.tree:q} \
            --gtdb-taxonomy {input.taxonomy:q} --gtdb-release {params.release} \
            --taxon {params.taxon} --min-basal-tips {params.min_basal} 2>&1 | tee {log:q}
        """
