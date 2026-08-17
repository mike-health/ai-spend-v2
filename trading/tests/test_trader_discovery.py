import json
from pathlib import Path

from tesla_dislocation.trader_discovery import run_nightly_trader_scan, save_report


def test_nightly_trader_scan():
    report = run_nightly_trader_scan()
    assert len(report.top_candidates) >= 3
    assert any("Raschke" in c.handle_or_name for c in report.top_candidates)
    assert any("Qullamaggie" in c.handle_or_name for c in report.top_candidates)
    assert any("Brandt" in c.handle_or_name for c in report.top_candidates)
    assert len(report.recommended_gates_to_incorporate) >= 3


def test_save_report(tmp_path: Path):
    report = run_nightly_trader_scan()
    out = tmp_path / "trader_scan.json"
    save_report(report, out)
    assert out.exists()
    data = json.loads(out.read_text())
    assert data["date"] == report.date
    assert len(data["top_candidates"]) == len(report.top_candidates)
