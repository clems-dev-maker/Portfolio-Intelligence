from __future__ import annotations

import argparse
from pathlib import Path

# Archive audit commands must not import financial modules or local catalogs.
from portfolio_intelligence.utils.paths import DEFAULT_REPORT, DEFAULT_PDF_REPORT, EXPORTS_DIR, IMPORTS_DIR, autodetect_file, ensure_data_dirs


def _resolve_inputs(transactions: str | None, net_worth: str | None) -> tuple[Path, Path]:
    ensure_data_dirs()
    tx_path = Path(transactions) if transactions else autodetect_file(IMPORTS_DIR, ".csv", ("transaction", "exportation", "trade"))
    nw_path = Path(net_worth) if net_worth else autodetect_file(IMPORTS_DIR, ".pdf", ("valeur", "net", "patrimoine", "releve"))
    if tx_path is None:
        raise FileNotFoundError("Aucun fichier CSV trouvé dans data/imports.")
    if nw_path is None:
        raise FileNotFoundError("Aucun fichier PDF trouvé dans data/imports.")
    return tx_path, nw_path


def analyze_command(args: argparse.Namespace) -> int:
    from portfolio_intelligence.imports.net_worth_pdf import load_net_worth
    from portfolio_intelligence.imports.trade_republic import load_transactions, summarize_transactions
    from portfolio_intelligence.performance.metrics import build_dashboard_metrics
    from portfolio_intelligence.reports.excel import write_report
    from portfolio_intelligence.reports.pdf import write_pdf_report
    tx_path, nw_path = _resolve_inputs(args.transactions, args.net_worth)
    output = Path(args.output) if args.output else DEFAULT_REPORT
    transactions = load_transactions(tx_path)
    tx_summary = summarize_transactions(transactions)
    net_worth = load_net_worth(nw_path)
    from .demo import demo_mode, report_paths
    demo = demo_mode(transactions, net_worth)
    if demo:
        output, demo_pdf = report_paths(True, Path.cwd())
    from .demo import export_destination
    output = export_destination(output, demo)
    pdf_output = demo_pdf if demo else (Path(args.pdf_output) if getattr(args, "pdf_output", None) else DEFAULT_PDF_REPORT)
    pdf_output = export_destination(pdf_output, demo)
    metrics = build_dashboard_metrics(transactions, tx_summary, net_worth)
    from portfolio_intelligence.lookthrough import build_lookthrough
    from portfolio_intelligence.official_etf import build_official_audit
    official = build_official_audit(build_lookthrough(transactions, net_worth).mapping_audit, folder=output.parent / "synthetic_evidence" if demo else None)
    report = write_report(output, transactions, tx_summary, net_worth, metrics, official_audit=official)
    pdf_report = write_pdf_report(pdf_output, transactions, tx_summary, net_worth, metrics, official_audit=official)
    print(f"Rapport Excel généré : {report.resolve()}")
    print(f"Rapport PDF généré : {pdf_report.resolve()}")
    print(f"Valeur détectée : {metrics.portfolio_value:,.2f} EUR".replace(",", " "))
    return 0


def gui_command(args: argparse.Namespace) -> int:
    from portfolio_intelligence.gui.app import main as gui_main
    return gui_main()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="portfolio-intelligence")
    sub = parser.add_subparsers(dest="command")

    analyze = sub.add_parser("analyze", help="Importe les fichiers et génère un rapport Excel.")
    analyze.add_argument("--transactions", default=None, help="Chemin du CSV de transactions.")
    analyze.add_argument("--net-worth", default=None, help="Chemin du PDF de valeur nette.")
    analyze.add_argument("--output", default=str(DEFAULT_REPORT), help="Chemin du rapport Excel de sortie.")
    analyze.add_argument("--pdf-output", default=str(DEFAULT_PDF_REPORT), help="Chemin du rapport PDF de sortie.")
    analyze.set_defaults(func=analyze_command)

    gui = sub.add_parser("gui", help="Lance le Dashboard Desktop PySide6.")
    gui.set_defaults(func=gui_command)
    templates = sub.add_parser("etf-templates", help="Crée les modèles de revue ETF sans écraser les fichiers.")
    templates.set_defaults(func=lambda args: ( __import__("portfolio_intelligence.official_etf", fromlist=["create_templates"]).create_templates(IMPORTS_DIR) or 0))
    intake = sub.add_parser("etf-ingest", help="Import documentaire ETF local, sans certification.")
    for name in ("symbol", "issuer", "benchmark", "registry-url", "publication-date", "registry-file", "holdings-url", "as-of", "holdings-file"):
        intake.add_argument("--" + name, required=True)
    def run_intake(args):
        from .evidence_ingestion import ingest
        values = {k:v for k,v in vars(args).items() if k not in {"command", "func"}}
        print(ingest(IMPORTS_DIR, **values))
        return 0
    intake.set_defaults(func=run_intake)
    archive = sub.add_parser("etf-archive-reference", help="Archive un PDF de référence sans certification.")
    archive.add_argument("--symbol", required=True)
    archive.add_argument("--file", required=True)
    def run_archive(args):
        from .source_archive import archive_reference
        print(archive_reference(IMPORTS_DIR, args.symbol, args.file))
        return 0
    archive.set_defaults(func=run_archive)
    integrity = sub.add_parser("etf-audit-documents", help="Contrôle les archives locales du catalogue ETF.")
    def run_integrity(args):
        import pandas as pd
        from .official_sources import SOURCES
        from .document_integrity import documentary_catalog
        frame = documentary_catalog(pd.DataFrame([{"symbol": s, "factor": "À vérifier"} for s in SOURCES]), IMPORTS_DIR)
        print(frame.to_string(index=False))
        return 0
    integrity.set_defaults(func=run_integrity)
    validate = sub.add_parser("etf-validate-evidence", help="Revue locale des preuves ETF, sans certification.")
    validate.add_argument("--output", default=str(EXPORTS_DIR / "etf_evidence_validation_v339.csv"))
    def run_validation(args):
        import pandas as pd
        from .official_sources import SOURCES
        from .evidence_validation import validation_catalog
        frame = validation_catalog(pd.DataFrame({"symbol": list(SOURCES)}), IMPORTS_DIR)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(output, index=False, encoding="utf-8-sig")
        print(frame[["symbol", "validation", "certification"]].to_string(index=False))
        return 0
    validate.set_defaults(func=run_validation)
    acquire = sub.add_parser("etf-acquire", help="Import local explicite d’un PDF émetteur.")
    acquire.add_argument("--symbol", required=True)
    acquire.add_argument("--file", required=True)
    def run_acquire(args):
        from .acquisition import acquire
        print(acquire(IMPORTS_DIR, args.symbol, args.file))
        return 0
    acquire.set_defaults(func=run_acquire)
    queue = sub.add_parser("etf-review-queue", help="Liste des preuves à acquérir ou revoir.")
    queue.add_argument("--output", default=str(EXPORTS_DIR / "etf_review_queue_v340.csv"))
    def run_queue(args):
        from .acquisition import review_queue
        frame = review_queue(IMPORTS_DIR)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(output, index=False, encoding="utf-8-sig")
        print(frame[["symbol", "next_action", "certification"]].to_string(index=False))
        return 0
    queue.set_defaults(func=run_queue)
    privacy = sub.add_parser("privacy-audit", help="Contrôle heuristique d’une archive source.")
    privacy.add_argument("--file", required=True)
    def run_privacy(args):
        from .privacy_guard import audit_archive
        findings = audit_archive(args.file)
        for name, code in findings:
            print(f"{name}: {code}")
        print("REVUE_REQUISE" if findings else "AUCUN_SIGNAL_DETECTE (revue humaine requise)")
        return int(bool(findings))
    privacy.set_defaults(func=run_privacy)
    demo = sub.add_parser("demo-generate", help="Génère des données fictives isolées.")
    demo.add_argument("--directory", default="data/demo")
    def run_demo(args):
        from .release import generate_demo
        for path in generate_demo(args.directory, enriched=True): print(path)
        return 0
    demo.set_defaults(func=run_demo)
    release = sub.add_parser("release-audit", help="Contrôle les prérequis de publication.")
    release.add_argument("--file", required=True)
    release.add_argument("--manifest", default=None)
    def run_release(args):
        from .release import release_audit, write_manifest
        result = write_manifest(args.file, args.manifest) if args.manifest else release_audit(args.file)
        print(result["status"])
        for name, code in result["findings"]: print(f"{name}: {code}")
        print(f"Fichiers inventoriés : {len(result['files'])}")
        return int(bool(result["findings"]))
    release.set_defaults(func=run_release)
    verify = sub.add_parser("manifest-verify", help="Compare une archive et son manifeste.")
    verify.add_argument("--file", required=True)
    verify.add_argument("--manifest", required=True)
    def run_verify(args):
        from .manifest_verify import verify_manifest
        differences = verify_manifest(args.file, args.manifest)
        print("MANIFESTE_NON_CONFORME" if differences else "MANIFESTE_CONFORME (revue humaine requise)")
        for difference in differences:
            print(difference)
        return int(bool(differences))
    verify.set_defaults(func=run_verify)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    return int(args.func(args))
