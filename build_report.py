"""Build a single offline HTML file from measured results and public test data."""
import json
import sys
from pathlib import Path

from check import ROOT, grade, make_cases


def build(source):
    data = json.loads(source.read_text())
    cases = make_cases(json.loads((ROOT / "vectors.json").read_text()))
    for engine in ("python", "node"):
        rows = data["results"][engine]
        grade(cases, rows)
        by_id = {row["id"]: row["valid"] for row in rows}
        for case in cases:
            case[engine] = by_id[case["id"]]
    payload = json.dumps({"cases": cases, "versions": data["versions"]}).replace("<", r"\u003c")
    template = (ROOT / "report.template.html").read_text(encoding="utf-8")
    (ROOT / "index.html").write_text(template.replace("/*DATA*/null", payload), encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results.json")
