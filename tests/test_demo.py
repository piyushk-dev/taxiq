import pytest

pytest.importorskip("rich")
pytest.importorskip("z3")
pytest.importorskip("mcp")

from taxiq.demo import main  # noqa: E402


def test_demo_runs_end_to_end(capsys):
    main(["--no-pause"])
    out = capsys.readouterr().out
    for expected in ("10,400", "63,960", "ITR-4", "24,000", "Proved", "Blocked", "compute_tax"):
        assert expected in out
