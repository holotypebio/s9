"""The committed snapshot lists: one RefSeq assembly accession.version per tip of each 2026-09-09 tree."""

import json
import os
import re

import pytest
import yaml

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
SNAPSHOT = os.path.join(ROOT, "ingest", "snapshots", "2026-09-09")
PHYLA = yaml.safe_load(open(os.path.join(ROOT, "phyla.yaml")))
TIPS = {"actino": 53232, "bacillota": 122009, "bacter": 22574, "cyano": 2475, "pseudo": 248781}
ACCESSION = re.compile(r"^GCF_\d{9}\.\d+$")


@pytest.mark.parametrize("key", list(PHYLA["phyla"]))
def test_snapshot_list(key):
    accs = open(os.path.join(SNAPSHOT, f"{key}.txt")).read().split("\n")
    assert accs[-1] == ""                       # newline-terminated
    accs = accs[:-1]
    assert len(accs) == TIPS[key]
    assert accs == sorted(set(accs))            # sorted, unique
    assert all(ACCESSION.match(a) for a in accs)


@pytest.mark.parametrize("key", list(PHYLA["phyla"]))
def test_snapshot_matches_archived_tree(key):
    """Runs only where release/archive/ holds the archived trees."""
    path = os.path.join(ROOT, "release", "archive", f"bac120-nt-full-{key}-{PHYLA['marker']}.json")
    if not os.path.exists(path):
        pytest.skip("archived tree not present")
    prefix = PHYLA["phyla"][key]["prefix"] + "_"
    tips = []
    stack = [json.load(open(path))["tree"]]
    while stack:
        n = stack.pop()
        if n.get("children"):
            stack.extend(n["children"])
        else:
            assert n["name"].startswith(prefix)
            tips.append(n["name"][len(prefix):])
    assert sorted(tips) == open(os.path.join(SNAPSHOT, f"{key}.txt")).read().split()
