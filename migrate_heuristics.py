"""Local-only migration from the original 3.0.53.1 source ZIP.

Reads only a fixed set of verified source modules. Never executes legacy code,
prints the rules, overwrites an existing configuration or changes the ZIP.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, BadZipFile

# Hashes authenticate the exact supported source modules, without storing their contents.
EXPECTED = {
    'analytics.py': '6b739f196cec138ff64d7d92cfe9327a6cb05e1402617a9f13bb6d3649085dfc',
    'risk/engine.py': 'b0e37a43ccb13378b2a1c742cecced52669f8c90f5b26989358aafef87ec0686',
    'lookthrough.py': '0db2963ec41f11f4096d7f059b013c84d777250c76f0a0f720c0b82593bcc24c',
    'etf_evidence.py': 'a699559cb3eac9b191a47aa18278c04f4ac05a1c3cf9d544ea1c5b8c2e5cddd5',
}


def _get_assignment(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign):
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            target = node.target
        else:
            continue
        if isinstance(target, ast.Name) and target.id == name:
            return ast.literal_eval(node.value)
    raise ValueError('Structure historique incompatible')


def _function(tree, name):
    return next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)


def _contains(test):
    comparisons = test.values if isinstance(test, ast.BoolOp) else [test]
    return [ast.literal_eval(node.left) for node in comparisons]


def _name_rules(tree):
    rules = []
    for node in _function(tree, '_name_key').body:
        if isinstance(node, ast.If):
            trigger = _contains(node.test)
            result = node.body[0].value
            requires, pattern = [], None
            if isinstance(result, ast.IfExp):
                test = result.test
                if isinstance(test, ast.Call):
                    pattern = ast.literal_eval(test.args[0])
                else:
                    requires = _contains(test)
                result = result.body
            rules.append(dict(trigger=trigger, requires=requires, fullmatch=pattern, model=ast.literal_eval(result)))
        elif isinstance(node, ast.For):
            for key in ast.literal_eval(node.iter):
                rules.append(dict(trigger=[key], requires=[], fullmatch=None, model=key))
    return rules


def extract(archive):
    from portfolio_intelligence.private_heuristics import validate
    trees = {}
    with ZipFile(archive) as z:
        for name, digest in EXPECTED.items():
            path = 'src/portfolio_intelligence/' + name
            if z.namelist().count(path) != 1 or z.getinfo(path).file_size > 1024 * 1024:
                raise ValueError('Archive historique incompatible')
            data = z.read(path).replace(b'\r\n', b'\n')
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Archive 3.0.53.1 originale requise')
            trees[name] = ast.parse(data.decode('utf-8'))
    a, r, lt, e = (trees[n] for n in EXPECTED)
    result = {k: _get_assignment(a, k) for k in ('SECTOR_RULES', 'GEO_RULES', 'CURRENCY_RULES')}
    result.update({k: _get_assignment(r, k) for k in ('VOL_RULES', 'EXPECTED_RETURN_RULES')})
    result['ETF_NAME_RULES'] = _name_rules(lt)
    allowed = _get_assignment(_function(lt, 'resolve_etf'), 'allowed')
    result['ETF_MODEL_CONSTRAINTS'] = {key: sorted(values) for key, values in allowed.items()}
    models = {}
    for node in lt.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Subscript):
            target = node.targets[0]
            if isinstance(target.value, ast.Name) and target.value.id == 'ETF_HOLDINGS':
                key = ast.literal_eval(target.slice)
                if key != 'demo quality':
                    models[key] = ast.literal_eval(node.value)
    result['ETF_SECTOR_MODELS'] = models
    direct = _function(lt, '_direct_meta')
    result['DIRECT_CRYPTO_KEYWORDS'] = [ast.literal_eval(c.left) for node in direct.body
        if isinstance(node, ast.If) and isinstance(node.test, ast.BoolOp)
        and any(isinstance(c, ast.Compare) and isinstance(c.left, ast.Call) for c in node.test.values)
        for c in node.test.values if isinstance(c, ast.Compare) and isinstance(c.left, ast.Constant)]
    result['ISSUER_DOMAINS'] = _get_assignment(e, 'DOMAINS')
    return validate(result)


def migrate(archive, root=None):
    root = Path.cwd() if root is None else Path(root)
    folder = root / 'private_data'
    target = folder / 'legacy_heuristics.json'
    if folder.is_symlink() or target.exists() or target.is_symlink():
        raise FileExistsError('Configuration existante ou chemin non autorise')
    data = extract(archive)
    folder.mkdir(exist_ok=True)
    # Exclusive write; remove incomplete output if an I/O failure occurs.
    created = False
    try:
        with target.open('x', encoding='utf-8') as f:
            created = True
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
    except (OSError, ValueError):
        if created:
            target.unlink(missing_ok=True)
        raise
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    args = parser.parse_args()
    try:
        migrate(args.archive)
    except (OSError, ValueError, KeyError, TypeError, StopIteration, SyntaxError, BadZipFile, RuntimeError):
        print('Migration refusee : verifier l archive originale et la destination locale.')
        return 1
    print('Configuration heuristique privee creee. Ne jamais la publier.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
