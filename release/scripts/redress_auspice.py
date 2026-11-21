#!/usr/bin/env python3
"""Re-dress an archived Auspice v2 JSON for publication: new `meta`, same tree.

Replaces `meta` with one built from an augur auspice config (the same file the phylogenetic workflow
exports with), keeps `meta.genome_annotations` from the input, and drops node attributes whose names
start with any --drop-node-attr-prefix. Everything else (`version`, the tree with its names, `div`,
mutations and remaining node attributes, `root_sequence`) is written back unchanged, in the input's
compact serialization. check_redress.py verifies that.

Meta keys follow augur export v2's order. A categorical coloring's scale keeps only the values that
occur in the tree, as augur export does.
"""

import argparse
import json
import sys

META_ORDER = ["title", "updated", "build_url", "data_provenance", "maintainers", "display_defaults",
              "genome_annotations", "description", "colorings", "filters", "panels"]


def strip_node_attrs(node, prefixes):
    """Drop node_attrs keys starting with any of `prefixes`, recursively. Returns the count dropped."""
    n = 0
    stack = [node]
    while stack:
        nd = stack.pop()
        attrs = nd.get("node_attrs", {})
        for k in [k for k in attrs if k.startswith(tuple(prefixes))]:
            del attrs[k]
            n += 1
        stack.extend(nd.get("children", []))
    return n


def attr_values(node, key):
    """The set of values of node_attrs[key] across the tree."""
    values = set()
    stack = [node]
    while stack:
        nd = stack.pop()
        v = nd.get("node_attrs", {}).get(key)
        if isinstance(v, dict) and "value" in v:
            values.add(v["value"])
        stack.extend(nd.get("children", []))
    return values


def build_meta(old_meta, tree, config, title, updated, description):
    colorings = []
    for c in config["colorings"]:
        c = dict(c)
        if "scale" in c:
            present = attr_values(tree, c["key"])
            c["scale"] = [s for s in c["scale"] if s[0] in present]
        colorings.append(c)
    meta = {
        "title": title,
        "updated": updated,
        "build_url": config["build_url"],
        "data_provenance": config["data_provenance"],
        "maintainers": config["maintainers"],
        "display_defaults": config["display_defaults"],
        "genome_annotations": old_meta["genome_annotations"],
        "colorings": colorings,
        "filters": config["filters"],
        "panels": config["panels"],
    }
    if description is not None:
        meta["description"] = description
    return {k: meta[k] for k in META_ORDER if k in meta}


def redress(d, config, title, updated, description=None, drop_prefixes=()):
    """Return (re-dressed JSON, number of node attributes dropped). Mutates and returns `d`."""
    dropped = strip_node_attrs(d["tree"], drop_prefixes) if drop_prefixes else 0
    d["meta"] = build_meta(d["meta"], d["tree"], config, title, updated, description)
    return d, dropped


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True, help="archived Auspice v2 JSON")
    p.add_argument("--auspice-config", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--updated", required=True, help="meta.updated (YYYY-MM-DD); fixed so outputs are reproducible")
    p.add_argument("--description", help="Markdown file for meta.description")
    p.add_argument("--drop-node-attr-prefix", action="append", default=[], help="repeatable")
    p.add_argument("--output", required=True)
    a = p.parse_args()

    with open(a.input) as fh:
        d = json.load(fh)
    with open(a.auspice_config) as fh:
        config = json.load(fh)
    description = open(a.description).read() if a.description else None
    d, dropped = redress(d, config, a.title, a.updated, description, a.drop_node_attr_prefix)
    with open(a.output, "w") as fh:
        json.dump(d, fh, separators=(",", ":"))
    print(f"{a.output}: dropped {dropped} node attributes "
          f"(prefixes {', '.join(a.drop_node_attr_prefix) or 'none'})", file=sys.stderr)


if __name__ == "__main__":
    main()
