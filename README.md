# Ed25519 verifier checks

**Can a verifier earn a perfect score by skipping cases?** A run that returns five correct answers while silently skipping fifteen is incomplete. This offline Python harness checks both the verdicts and the coverage of an Ed25519 signature verification run.

[View the recorded results](results.json) · [Download the interactive report](https://raw.githubusercontent.com/uthmansocs/ed25519-verifier-checks/main/index.html) · [RFC 8032 §7.1](https://www.rfc-editor.org/rfc/rfc8032#section-7.1)

## Reproduce the result

Open the downloaded `index.html` locally. The Python and Node.js columns show the recorded run. **Run in this browser** executes the same 20 cases using Web Crypto when supported. The page requires no server and makes no network requests.

For a fresh run, install Python 3.12 and Node.js 24. In a virtual environment, run these commands from the project root.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python check.py --save latest.json
python build_report.py latest.json
```

After dependency installation the checks work offline. The Node adapter uses only built-in modules.

| Input per published example | Expected | Python matched | Node.js matched |
| --- | --- | ---: | ---: |
| Original message, signature and key | Accept | 5/5 | 5/5 |
| Append a zero byte to the message | Reject | 5/5 | 5/5 |
| Toggle one bit in the signature | Reject | 5/5 | 5/5 |
| Supply the next example's public key | Reject | 5/5 | 5/5 |

The 20 cases are shared across the two runtimes. This gives 40 measured verdicts. See [results.json](results.json) for individual outcomes and versions.

## A detail worth checking

The first RFC example signs the empty byte string. A single zero byte is a different message. The first two cases, `1/original` and `1/message`, make that distinction visible. The RFC's test labelled **1024** actually contains 1,023 message bytes. The loader checks these lengths before running either adapter.

## Evaluate a separate verifier

```sh
python check.py --export inputs.json
python check.py --grade candidate.json
```

Between commands, run the verifier you want to evaluate against `inputs.json` and save the output as `candidate.json`. The export contains IDs, public keys, messages and signatures in hexadecimal, with expected verdicts omitted. The grader reads JSON only. It never executes candidate code.

The result must be an array containing one entry for each of the 20 IDs. For example, one entry is `{"id":"1/original","valid":true}`. Order does not matter. A zero exit status requires full coverage, unique known IDs, boolean verdicts and zero mismatches.

| Synthetic control | Grader result |
| --- | --- |
| Accept every input | 5/20 correct |
| Reject every input | 15/20 correct |
| Return only the five correct original cases | Incomplete, 15 missing |
| Duplicate one row to keep the count at 20 | Invalid, duplicate ID |
| Adapter times out | Incomplete, no verdict |

These controls are exercised in [test_check.py](test_check.py). They are simulated outputs, not measurements of an AI model. This public exercise is reproducible and unsuitable for blind scoring because its expected answers can be inferred from the IDs.

## Dependency security review

[Does CVE-2024-26130 affect this project?](docs/advisories/CVE-2024-26130/README.md) The review compares the dependency pin, installed version and saved run. It includes an offline recheck, seven tests and a machine-readable OpenVEX statement.

## Scope and provenance

[Public test data](vectors.json) comes from [RFC 8032, section 7.1](https://www.rfc-editor.org/rfc/rfc8032#section-7.1), by S. Josefsson and I. Liusvaara. Only public keys, messages and signatures are included. The additional controls change one input at a time.

The harness uses Python's `cryptography` and Node's `node:crypto`. Both can use OpenSSL, so agreement alone is insufficient evidence of correctness. The expected results come from the published examples and the specified controls. Passing this finite suite demonstrates functional behavior on these inputs only. It does not certify an implementation or assess cryptographic security.

Developed with AI assistance. The commands above let reviewers reproduce the measurements locally.
