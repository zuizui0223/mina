"""Read-only independent Stage 13 sign-set and extraction-preservation audit.

Uses pinned local source files; never imports the extraction modules,
downloads climate data, joins biological observations, or fits a model.
"""
import argparse
import ast
import csv
import hashlib
import importlib.util
import itertools
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

COMMIT = "809e111ceca845c199b0177816d35a2db9c03ee2"
PINS = {
    "diagnostic": "47747c23e100f56463626526fbe5a9f18b05adb5",
    "stage12": "771968d6fa8aece04f55802b6bc4e8fc8cdceb27",
    "stage13": "338c4b92dd716bb321880ec913d459a3f44b61f5",
}


def pinned_source(path, expected):
    raw = path.read_bytes()
    git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    assert git_blob == expected, (path.name, git_blob, expected)
    return raw.decode(), {
        "filename": path.name,
        "git_blob_sha1": git_blob,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def verify_sign_sets(diagnostic):
    # 27 candidate states; choose 1, 2, or 3 distinct candidates without order.
    # Every set is checked twice: wide == local, or wide additionally has zero.
    vectors = list(itertools.product((-2.0, 0.0, 2.0), repeat=3))
    count = 0
    for n in (1, 2, 3):
        for indices in itertools.combinations(range(27), n):
            local = np.asarray([vectors[i] for i in indices])[None, :, :]
            patterns = [
                frozenset((axis, "lower" if v < -1 else "upper")
                          for axis, v in enumerate(vectors[i]) if abs(v) > 1)
                for i in indices
            ]
            minimum = min(map(len, patterns))
            minima = {p for p in patterns if len(p) == minimum}
            for restored in (False, True):
                wide = (np.concatenate([local, np.zeros((1, 1, 3))], axis=1)
                        if restored else local)
                actual = diagnostic.diagnose(local, wide, 1.0)
                wide_match = restored or minimum == 0
                wf = minima == {frozenset({(1, "upper"), (2, "lower")})}
                expected = {f"min{k}": float(minimum == k) for k in range(4)}
                expected.update(
                    local_availability=float(minimum == 0),
                    wide_availability=float(wide_match),
                    local_compound=float(minimum >= 2),
                    compound_recovered=float(minimum >= 2 and wide_match),
                    compound_unmatched=float(minimum >= 2 and not wide_match),
                    single_unmatched=float(minimum == 1 and not wide_match),
                    compound_unique_minimal=float(minimum >= 2 and len(minima) == 1),
                    compound_alternative_minimal=float(minimum >= 2 and len(minima) > 1),
                    unique_warming_freshening=float(wf),
                    unique_warming_freshening_unmatched=float(wf and not wide_match),
                )
                assert actual == expected, (indices, restored, actual, expected)
                count += 1
    assert count == 2 * (27 + 351 + 2925) == 6606
    return count


class RemoveCompoundHook(ast.NodeTransformer):
    def __init__(self):
        self.removed = {"initialization": 0, "series_hook": 0, "return_item": 0}

    def visit_Assign(self, node):
        if (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "compound_rows"):
            assert isinstance(node.value, ast.List) and not node.value.elts
            self.removed["initialization"] += 1
            return None
        return self.generic_visit(node)

    def visit_Expr(self, node):
        call = node.value
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id == "compound_rows" and call.func.attr == "extend"):
            assert len(call.args) == 1 and isinstance(call.args[0], ast.Call)
            assert ast.dump(call.args[0].func) == ast.dump(ast.parse("compound.series", mode="eval").body)
            self.removed["series_hook"] += 1
            return None
        return self.generic_visit(node)

    def visit_Return(self, node):
        if isinstance(node.value, ast.Tuple):
            last = ast.parse("pd.DataFrame(compound_rows)", mode="eval").body
            assert ast.dump(node.value.elts[-1]) == ast.dump(last)
            node.value.elts.pop()
            self.removed["return_item"] += 1
        return self.generic_visit(node)


def verify_native_preservation(stage12, stage13):
    def native(source):
        matches = [n for n in ast.parse(source).body
                   if isinstance(n, ast.FunctionDef) and n.name == "native"]
        assert len(matches) == 1
        return matches[0]
    previous, current = native(stage12), native(stage13)
    transform = RemoveCompoundHook()
    current = transform.visit(current)
    assert transform.removed == {"initialization": 1, "series_hook": 1, "return_item": 1}
    assert ast.dump(previous, include_attributes=False) == ast.dump(current, include_attributes=False)
    return {"equal_after_normalization": True, "removed_nodes": transform.removed,
            "ignored": "AST source-location metadata; comments and formatting are not AST nodes"}


def inspect_export(path):
    raw = path.read_bytes()
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1800
    assert len({(r["site"], int(r["year"]), float(r["multiplier"])) for r in rows}) == 1800
    metrics = ("unique_warming_freshening", "unique_warming_freshening_unmatched")
    assert all(float(r[k]) == 0 for r in rows for k in metrics)
    nonzero = {}
    for r in rows:
        if 2005 <= int(r["year"]) <= 2018 and float(r["multiplier"]) == 1 and float(r["compound_unmatched"]) > 0:
            nonzero.setdefault(r["region"], set()).add(int(r["year"]))
    return {"filename": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
            "rows": len(rows), "years": sorted({int(r["year"]) for r in rows}),
            "multipliers": sorted({float(r["multiplier"]) for r in rows}),
            "unique_warming_freshening_metrics_all_zero": True,
            "standard_nonzero_years_2005_2018": {k: sorted(v) for k, v in sorted(nonzero.items())},
            "scope": "Inspection of derived CSV only; no raw climate-array recomputation"}


def main():
    source = Path(__file__).resolve().parent / "source"
    if not source.is_dir():
        # In the repository this verifier sits one directory below the sources.
        source = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostic", type=Path, default=source / "stage13_compound_diagnostic.py")
    parser.add_argument("--stage12", type=Path, default=source / "stage12_historical_features.py")
    parser.add_argument("--stage13", type=Path, default=source / "stage13_historical_compound_features.py")
    parser.add_argument("--observed-csv", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    texts, pins = {}, {}
    for key, expected in PINS.items():
        texts[key], pins[key] = pinned_source(getattr(args, key), expected)
    spec = importlib.util.spec_from_file_location("audited_stage13_diagnostic", args.diagnostic)
    diagnostic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diagnostic)
    assert diagnostic.selftest() == 8
    result = {
        "status": "PASSED", "source_commit": COMMIT,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(), "source_pins": pins,
        "bundled_edge_cases": 8,
        "independent_oracle_comparisons": verify_sign_sets(diagnostic),
        "case_construction": "2 * (C(27,1) + C(27,2) + C(27,3)); 27 states = {-2,0,2}^3; f=1; wide equals local or additionally contains zero",
        "native_preservation": verify_native_preservation(texts["stage12"], texts["stage13"]),
        "observed_export": inspect_export(args.observed_csv) if args.observed_csv else None,
        "limits": ["No independent recomputation from original OSI/GLORYS arrays",
                   "Finite synthetic state-space verification is not an exhaustive proof over floating-point inputs",
                   "Zero unique warming-freshening does not establish absence from alternative minimal patterns",
                   "No biological outcomes read, no models fitted, no eligibility promoted"],
    }
    rendered = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(rendered)
    print(rendered, end="")


if __name__ == "__main__":
    main()
