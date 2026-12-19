"""Source-only archive. Review source contents before public release."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from src.portfolio_intelligence.privacy_guard import allowed, audit_archive
from src.portfolio_intelligence.release import source_archive_name

root = Path(__file__).resolve().parent
output = root / source_archive_name()
with NamedTemporaryFile(dir=root, suffix='.tmp', delete=False) as handle:
    temporary = Path(handle.name)
try:
    with ZipFile(temporary, 'w', ZIP_DEFLATED) as archive:
        for file in sorted(root.rglob('*')):
            relative = file.relative_to(root)
            if not allowed(relative.as_posix()):
                continue
            if not file.is_file() or any(p.is_symlink() for p in (file, *file.parents) if p != root.parent):
                continue
            info = ZipInfo(relative.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, file.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    findings = audit_archive(temporary)
    if findings:
        for name, code in findings:
            print(f'{name}: {code}')
        raise SystemExit('Archive bloquée : revue nécessaire')
    temporary.replace(output)
finally:
    temporary.unlink(missing_ok=True)
print(f'Archive créée : {output}')
