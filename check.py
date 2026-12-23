"""Offline Ed25519 conformance checks. Only public test data enters this tool."""
import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path

import cryptography
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path(__file__).resolve().parent
LENGTHS = {"1": 0, "2": 1, "3": 2, "1024": 1023, "SHA(abc)": 64}


def make_cases(vectors):
    if [v["id"] for v in vectors] != list(LENGTHS):
        raise ValueError("Expected all five RFC 8032 section 7.1 vectors in order")
    cases = []
    for i, v in enumerate(vectors):
        name = v["id"]
        for field, size in (("key", 32), ("message", LENGTHS[name]), ("signature", 64)):
            raw = bytes.fromhex(v[field])
            if len(raw) != size or raw.hex() != v[field]:
                raise ValueError(f"Invalid {field} in TEST {name}")
        signature = bytearray.fromhex(v["signature"])
        signature[0] ^= 1
        variants = [
            ("original", {}, True),
            ("message", {"message": v["message"] + "00"}, False),
            ("signature", {"signature": signature.hex()}, False),
            ("key", {"key": vectors[(i + 1) % len(vectors)]["key"]}, False),
        ]
        for kind, changes, expected in variants:
            cases.append({**v, **changes, "id": f"{name}/{kind}", "expected": expected})
    return cases


def python_verify(case):
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(case["key"]))
    try:
        key.verify(bytes.fromhex(case["signature"]), bytes.fromhex(case["message"]))
    except InvalidSignature:
        return False
    return True


def grade(cases, rows):
    """Require complete, unambiguous evidence even if every reported value is right."""
    if not isinstance(rows, list) or not cases:
        raise ValueError("Expected a result list and a nonempty reference set")
    expected = {c["id"]: c["expected"] for c in cases}
    seen = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "valid"}:
            raise ValueError("Every result needs exactly id and valid")
        name = row["id"]
        if not isinstance(name, str) or name not in expected or name in seen:
            raise ValueError(f"Unknown or duplicate case ID: {name!r}")
        if type(row["valid"]) is not bool:
            raise ValueError(f"Expected a JSON boolean for {name}")
        seen[name] = row["valid"]
    missing = expected.keys() - seen.keys()
    if missing:
        raise ValueError(f"Missing {len(missing)} cases: {', '.join(sorted(missing))}")
    return [name for name, value in expected.items() if seen[name] != value]


def run(cases):
    # Do not send expected verdicts to the second runtime.
    requests = [{k: v for k, v in c.items() if k != "expected"} for c in cases]
    py = [{"id": c["id"], "valid": python_verify(c)} for c in requests]
    node = json.loads(subprocess.run(
        ["node", str(ROOT / "verify.mjs")], input=json.dumps(requests),
        text=True, capture_output=True, check=True, timeout=15,
    ).stdout)
    results = {"python": py, "node": node["rows"]}
    mismatches = {name: grade(cases, rows) for name, rows in results.items()}
    return {
        "versions": {"python": platform.python_version(), "cryptography": cryptography.__version__,
                     "node": node["version"], "node_openssl": node["openssl"]},
        "results": results, "mismatches": mismatches,
        "passed": not any(mismatches.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--grade", type=Path, help="Check another verifier's JSON results")
    action.add_argument("--export", type=Path, help="Export test inputs without verdicts")
    action.add_argument("--save", type=Path, help="Write measured results as JSON")
    args = parser.parse_args()
    cases = make_cases(json.loads((ROOT / "vectors.json").read_text()))
    if args.export:
        inputs = [{k: v for k, v in c.items() if k != "expected"} for c in cases]
        args.export.write_text(json.dumps(inputs, indent=2) + "\n")
        return 0
    if args.grade:
        mismatches = grade(cases, json.loads(args.grade.read_text()))
        print(f"{len(cases) - len(mismatches)}/{len(cases)} correct")
        for case_id in mismatches:
            print(f"Wrong verdict: {case_id}")
        return int(bool(mismatches))
    report = run(cases)
    if args.save:
        args.save.write_text(json.dumps(report, indent=2) + "\n")
    for engine, failures in report["mismatches"].items():
        print(f"{engine}: {len(cases) - len(failures)}/{len(cases)} correct")
        for name in failures:
            print(f"  Wrong verdict: {name}")
    print("PASS" if report["passed"] else "FAIL")
    return int(not report["passed"])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Verification incomplete: Node exited {exc.returncode}. {exc.stderr.strip()}")
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"Verification incomplete: {exc}")
