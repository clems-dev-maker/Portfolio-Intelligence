"""Run locally against the previous source ZIP; never share the output."""
import ast, json, sys
from pathlib import Path
from zipfile import ZipFile

MODULES = {'instrument_classification': ['EQUITY_IDS', 'BOND_IDS', 'MANDATES'], 'lookthrough': ['ETF_HOLDINGS', 'DIRECT_COMPANY_META', 'ISIN_MODELS'], 'official_etf': ['FACTORS'], 'official_sources': ['SOURCES']}

def migrate(archive, target):
    data = {}
    with ZipFile(archive) as z:
        for module, keys in MODULES.items():
            tree = ast.parse(z.read("src/portfolio_intelligence/" + module + ".py"))
            for node in tree.body:
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    name = node.targets[0] if isinstance(node, ast.Assign) else node.target
                    if isinstance(name, ast.Name) and name.id in keys:
                        value = ast.literal_eval(node.value)
                        data[name.id] = sorted(value) if isinstance(value,set) else value
            if module in ("instrument_classification", "official_etf"):
                labels = iter(["COMMODITY_IDS"] if module == "instrument_classification" else ["THEMATIC_IDS","SECTOR_IDS","INDEX_IDS"])
                for node in sorted(ast.walk(tree),key=lambda n:getattr(n,"lineno",0)):
                    if isinstance(node,ast.Compare) and isinstance(node.left,ast.Name) and node.left.id == "symbol":
                        try: value = ast.literal_eval(node.comparators[0])
                        except (ValueError,TypeError): continue
                        values = [value] if isinstance(value,str) else sorted(value) if isinstance(value,set) else []
                        if values and all(isinstance(x,str) and len(x)==12 for x in values):
                            data[next(labels)] = values
    expected = {k for keys in MODULES.values() for k in keys} | {"COMMODITY_IDS","THEMATIC_IDS","SECTOR_IDS","INDEX_IDS"}
    if set(data) != expected: raise ValueError("Catalogue incomplet")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)

if __name__ == "__main__":
    migrate(sys.argv[1],Path("private_data/legacy_catalog.json"))
    print("Catalogue local créé.")
