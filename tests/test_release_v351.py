from zipfile import ZipFile
from portfolio_intelligence.privacy_guard import allowed, audit_archive


def test_nested_sensitive_directories():
    for directory in ('data', 'Backups', 'LOGS'):
        assert not allowed(f'docs/{directory}/example.md')


def test_additional_token_patterns(tmp_path):
    path = tmp_path / 'sample.zip'
    with ZipFile(path, 'w') as archive:
        archive.writestr('README.md', 'sk_' + 'live_' + 'A'*24 + '\n' + 'xox' + 'b-' + 'B'*24)
    assert {code for _, code in audit_archive(path)} == {'STRIPE_SECRET', 'SLACK_TOKEN'}
