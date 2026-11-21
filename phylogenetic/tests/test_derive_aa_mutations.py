import copy

import pytest

from derive_aa_mutations import derive, translate


def test_translate_rules():
    assert translate("ATGAAA") == "MK"
    assert translate("---ATG") == "-M"          # whole-codon gap
    assert translate("A--ATG") == "XM"          # partial gap
    assert translate("ANGATG") == "XM"          # ambiguity
    assert translate("TAAATG") == "*M"          # stop
    assert translate("ATGAA") == "M"            # trailing partial codon ignored


def tree():
    # root ATG AAA TTT (M K F)
    #  ├─ A: A4G (AAA->GAA: K2E), T9C (TTT->TTC: silent)
    #  │   └─ A1: G4- A5- A6- (GAA->---: E2-)
    #  └─ B: no mutations
    return {
        "version": "v2",
        "meta": {"genome_annotations": {"nuc": {"start": 1, "end": 9, "strand": "+", "type": "source"}}},
        "tree": {"name": "root", "node_attrs": {}, "branch_attrs": {}, "children": [
            {"name": "A", "node_attrs": {}, "branch_attrs": {"mutations": {"nuc": ["A4G", "T9C"]}}, "children": [
                {"name": "A1", "node_attrs": {}, "branch_attrs": {"mutations": {"nuc": ["G4-", "A5-", "A6-"]}}},
                {"name": "A2", "node_attrs": {}, "branch_attrs": {"mutations": {"nuc": ["C9T"]}}},
            ]},
            {"name": "B", "node_attrs": {}, "branch_attrs": {}},
        ]},
        "root_sequence": {"nuc": "ATGAAATTT"},
    }


def test_derive():
    d = derive(tree(), "CDS")
    assert d["root_sequence"]["CDS"] == "MKF"
    assert d["meta"]["genome_annotations"]["CDS"] == {"start": 1, "end": 9, "strand": "+", "type": "CDS"}
    assert list(d["meta"]["genome_annotations"]) == ["nuc", "CDS"]
    a = d["tree"]["children"][0]
    assert a["branch_attrs"]["mutations"] == {"nuc": ["A4G", "T9C"], "CDS": ["K2E"]}
    a1, a2 = a["children"]
    assert a1["branch_attrs"]["mutations"]["CDS"] == ["E2-"]
    assert "CDS" not in a2["branch_attrs"]["mutations"]       # C9T back: TTC->TTT, silent
    assert d["tree"]["children"][1]["branch_attrs"] == {}      # no mutations, no key


def test_derive_is_idempotent_on_its_own_output():
    once = derive(tree(), "CDS")
    again = derive(copy.deepcopy(once), "CDS")
    assert again == once


def test_mutation_must_match_parent():
    t = tree()
    t["tree"]["children"][0]["branch_attrs"]["mutations"]["nuc"] = ["C4G"]
    with pytest.raises(ValueError):
        derive(t, "CDS")
