import copy

from compare_trees import compare


def tree():
    return {
        "tree": {"name": "NODE_0000000", "node_attrs": {"div": 0}, "children": [
            {"name": "NODE_0000001", "node_attrs": {"div": 0.1, "confidence": {"value": 0.9}},
             "branch_attrs": {"mutations": {"nuc": ["A1G"], "CDS": ["K1E"]}}, "children": [
                {"name": "a", "node_attrs": {"div": 0.2}, "branch_attrs": {}},
                {"name": "b", "node_attrs": {"div": 0.3}, "branch_attrs": {"mutations": {"nuc": ["T3C"]}}}]},
            {"name": "c", "node_attrs": {"div": 0.4}, "branch_attrs": {}},
            {"name": "d", "node_attrs": {"div": 0.5}, "branch_attrs": {}}]},
        "root_sequence": {"nuc": "AAT", "CDS": "K"},
    }


def test_identical():
    out = compare(tree(), tree(), "CDS")
    assert out["tips"]["shared"] == 4
    assert out["alignment"]["nuc"] == {"tips_identical": 4, "tips_compared": 4}
    assert out["clades"]["robinson_foulds"] == 0
    assert out["names"] == {"shared_clades_same_name": 2, "shared_clades": 2}
    assert out["matched_nodes"]["nuc_mutations_identical"] == out["matched_nodes"]["matched_nodes"] == 6


def test_moved_tip_and_changed_mutation():
    new = copy.deepcopy(tree())
    inner = new["tree"]["children"][0]
    c = new["tree"]["children"].pop(1)          # move c into the inner clade
    inner["children"].append(c)
    inner["children"][1]["branch_attrs"]["mutations"]["nuc"] = ["T3G"]
    out = compare(tree(), new, "CDS")
    assert out["clades"]["only_reference"] == 1 and out["clades"]["only_rebuilt"] == 1
    # b changed its own mutation, and c now inherits the inner node's A1G: only a and d are unchanged
    assert out["alignment"]["nuc"]["tips_identical"] == 2
