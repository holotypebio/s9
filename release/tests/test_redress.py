import copy
import json

from check_redress import check
from redress_auspice import META_ORDER, redress

CONFIG = {
    "maintainers": [{"name": "M"}],
    "build_url": "https://example.org/s9",
    "data_provenance": [{"name": "NCBI RefSeq"}],
    "colorings": [{"key": "phylum", "title": "Phylum", "type": "categorical",
                   "scale": [["Bacillota", "#111111"], ["Cyanobacteriota", "#222222"]]},
                  {"key": "genome_id", "title": "Genome", "type": "categorical"}],
    "display_defaults": {"color_by": "phylum"},
    "metadata_columns": ["genome_id"],
    "filters": ["phylum"],
    "panels": ["tree", "entropy"],
}


def archived():
    return {
        "version": "v2",
        "meta": {"title": "old", "maintainers": [{"name": "old"}], "build_url": "https://old",
                 "genome_annotations": {"nuc": {"start": 1, "end": 3, "strand": "+", "type": "source"}},
                 "colorings": [{"key": "mlm_x", "type": "boolean"}]},
        "tree": {"name": "NODE_0000000", "node_attrs": {"div": 0, "phylum": {"value": "Cyanobacteriota"}},
                 "children": [
                     {"name": "cyanobacteriota_GCF_1.1", "node_attrs": {"div": 0.1, "mlm_x": {"value": True},
                                                                        "phylum": {"value": "Cyanobacteriota"}},
                      "branch_attrs": {"mutations": {"nuc": ["A1G"]}}},
                     {"name": "cyanobacteriota_GCF_2.1", "node_attrs": {"div": 0.2,
                                                                        "phylum": {"value": "Cyanobacteriota"}},
                      "branch_attrs": {}}]},
        "root_sequence": {"nuc": "AAA"},
    }


def test_redress_replaces_meta_and_drops_prefixed_attrs():
    d, dropped = redress(archived(), CONFIG, "New title", "2026-11-21", "Text.", ["mlm_"])
    assert dropped == 1
    assert list(d["meta"]) == [k for k in META_ORDER if k in d["meta"]]
    assert d["meta"]["title"] == "New title" and d["meta"]["updated"] == "2026-11-21"
    assert d["meta"]["description"] == "Text."
    assert d["meta"]["genome_annotations"] == archived()["meta"]["genome_annotations"]
    assert "metadata_columns" not in d["meta"]
    phylum = next(c for c in d["meta"]["colorings"] if c["key"] == "phylum")
    assert phylum["scale"] == [["Cyanobacteriota", "#222222"]]     # only values present in the tree
    problems, report = check(archived(), d, ["mlm_"])
    assert problems == [] and report["tips"] == 2 and report["nuc_mutations"] == 1


def test_check_catches_tree_changes():
    d, _ = redress(archived(), CONFIG, "t", "2026-11-21", None, ["mlm_"])
    changed = copy.deepcopy(d)
    changed["tree"]["children"][1]["node_attrs"]["div"] = 0.25
    problems, _ = check(archived(), changed, ["mlm_"])
    assert problems == ["tree differs"]


def test_check_catches_undropped_attrs():
    d, _ = redress(archived(), CONFIG, "t", "2026-11-21", None, [])
    problems, _ = check(archived(), d, ["mlm_"])
    assert "tree differs" in problems


def test_output_is_compact(tmp_path):
    import subprocess, sys, os
    src = tmp_path / "in.json"
    src.write_text(json.dumps(archived()))
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps(CONFIG))
    out = tmp_path / "out.json"
    script = os.path.join(os.path.dirname(__file__), "..", "scripts", "redress_auspice.py")
    subprocess.run([sys.executable, script, "--input", src, "--auspice-config", cfg, "--title", "t",
                    "--updated", "2026-11-21", "--drop-node-attr-prefix", "mlm_", "--output", out], check=True)
    text = out.read_text()
    assert ": " not in text and ", " not in text
