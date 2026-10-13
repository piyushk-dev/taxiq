import pytest

from bench.generator import MIX, generate
from taxiq.rules.citations import map_section


def test_map_section():
    assert map_section("87A") == {"rule": "rebate", "1961": "87A", "2025": "156"}
    assert map_section("123", from_act="2025")["1961"] == "80C"
    assert map_section("999")["rule"] is None


def test_generator_is_reproducible_and_never_answers():
    a, b = generate(200, seed=7), generate(200, seed=7)
    assert a == b
    assert len(a) == sum(MIX.values())
    assert all(case["expected_tax"] is None for case in a)
    assert any(case["planted_mistakes"] for case in a)


def test_mcp_tools():
    pytest.importorskip("mcp")
    from taxiq.mcp_server import server

    out = server.compute_tax(salary=12_85_000)
    assert out["tax"] == 10_400 and out["act"] == "2025"
    assert server.choose_itr_form(professional_receipts=2_40_000)["form"] == "ITR-4"
    assert server.compare_regimes(salary=15_00_000)["better"] == "new"
