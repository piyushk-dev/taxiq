from taxiq import Profile, compute
from taxiq.llm.explain import template_explanation
from taxiq.llm.number_guard import check, extract

RESULT = compute(Profile(salary=12_85_000), "2026-27", "new")


def test_correct_explanation_passes():
    text = (
        "Your tax is ₹10,400. After the ₹75,000 standard deduction your taxable income is ₹12,10,000, "
        "just over the ₹12 lakh limit, so marginal relief caps the tax at ₹10,000 plus 4% cess. "
        "See sections 19, 202 and 156 of the Income-tax Act, 2025, for tax year 2026-27."
    )
    assert check(text, RESULT).ok


def test_wrong_number_is_blocked():
    g = check("Your tax is ₹63,960.", RESULT)
    assert not g.ok and g.unknown_numbers == ["63,960"]


def test_lakh_wording_is_understood():
    assert check("Your taxable income is 12.1 lakh.", RESULT).ok
    assert not check("Your taxable income is 13 lakh.", RESULT).ok


def test_unknown_section_is_blocked():
    g = check("This falls under section 80CCD.", RESULT)
    assert not g.ok and g.unknown_sections == ["80CCD"]


def test_wrong_percentage_is_blocked():
    assert not check("Cess is 3% of the tax.", RESULT).ok


def test_extract_handles_indian_formats():
    amounts, percents, sections = extract("₹12,10,000 or Rs 1210000 or 12.1 lakh, at 4%, under s. 87A")
    assert [v for _, v in amounts] == [1_210_000, 1_210_000, 1_210_000]
    assert [v for _, v in percents] == [4]
    assert sections == ["87A"]


def test_template_explanation_always_passes():
    text = template_explanation(RESULT)
    assert check(text, RESULT).ok, check(text, RESULT)
