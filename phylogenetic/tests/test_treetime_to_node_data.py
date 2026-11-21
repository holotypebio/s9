from treetime_to_node_data import node_data, parse_muts


def test_parse_muts_and_node_data(tmp_path):
    nexus = tmp_path / "annotated_tree.nexus"
    nexus.write_text(
        "#NEXUS\nBegin Trees;\n Tree tree1="
        '((tipA:0.1[&mutations="A1G,C3T"],tipB:0.2[&mutations=""])NODE_0000001:0.05[&mutations="G2A"],'
        'tipC:0.3[&mutations="T3C"])NODE_0000000[&mutations=""];\nEnd;\n')
    muts, root = parse_muts(nexus)
    assert root == "NODE_0000000"
    assert muts == {"tipA": ["A1G", "C3T"], "tipB": [], "NODE_0000001": ["G2A"], "tipC": ["T3C"],
                    "NODE_0000000": []}
    nd = node_data(muts, {"NODE_0000000": "AGC", "tipA": "GGT"}, root)
    assert nd["reference"] == {"nuc": "AGC"}
    assert nd["annotations"] == {"nuc": {"start": 1, "end": 3, "strand": "+", "type": "source"}}
    assert nd["nodes"]["tipA"] == {"muts": ["A1G", "C3T"]}
