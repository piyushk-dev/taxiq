from pathlib import Path

from taxiq import Profile
from taxiq.checks.itr_form import choose_itr_form
from taxiq.checks.matching import name_similarity, same_income
from taxiq.checks.prefiling import FIX, INFO, profile_from_documents, run_checks
from taxiq.engine.evaluator import compute
from taxiq.ingest.ais import load_documents

RIYA = Path(__file__).parent.parent / "examples" / "riya.json"


def test_riya_findings():
    docs = load_documents(RIYA)
    findings = run_checks(docs["ais"], docs["form26as"], docs["draft"], docs["form16"])
    by_check = {f.check: f for f in findings}

    assert by_check["right_form"].severity == FIX
    assert "ITR-4" in by_check["right_form"].message
    assert by_check["income_left_out"].amount == 18_240
    assert by_check["counted_twice"].severity == INFO
    assert by_check["counted_twice"].amount == 3_100
    assert "tds_claimable" not in by_check


def test_riya_refund_from_documents():
    docs = load_documents(RIYA)
    profile = profile_from_documents(docs["ais"], docs["form26as"])
    result = compute(profile, docs["tax_year"])
    assert result.tax == 0 and result.refund == 24_000


def test_form_choice():
    assert choose_itr_form(Profile(salary=9_00_000, deposit_interest=20_000)).form == "ITR-1"
    assert choose_itr_form(Profile(professional_receipts=2_40_000)).form == "ITR-4"
    assert not choose_itr_form(Profile(salary=9_00_000, capital_gains=10_000)).in_scope


def test_name_matching():
    assert name_similarity("STATE BANK OF INDIA", "SBI Savings A/c") == 1.0
    assert same_income("HDFC BANK", 3_100, "HDFC Savings A/c 1234", 3_100)
    assert not same_income("HDFC BANK", 3_100, "ICICI BANK", 3_100)
