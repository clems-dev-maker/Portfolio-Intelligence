from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_gui_version():
    source = (ROOT / "src/portfolio_intelligence/gui/app.py").read_text(encoding="utf-8")
    assert "Portfolio Intelligence v3.0.54.1 — Interactive Analytics Dashboard" in source
    assert "Executive Dashboard — v3.0.54.1" in source

def test_report_versions():
    excel = (ROOT / "src/portfolio_intelligence/reports/excel.py").read_text(encoding="utf-8")
    pdf = (ROOT / "src/portfolio_intelligence/reports/pdf.py").read_text(encoding="utf-8")
    assert "Portfolio Intelligence v3.0.54.1 — Portfolio Management Platform" in excel
    assert "Portfolio Intelligence v3.0.54.1" in pdf
