# Security policy

## Supported versions

| Version | Supported |
|---|---|
| 1.0.0 | yes |

## Reporting a vulnerability

Please open a private security advisory on this repository rather than a public
issue. Include the affected path, a minimal reproduction, and the impact you
observed. Do not include real credentials in the report.

## Scope

This is an offline audit toolchain. It does not connect to brokers, does not
trade, and does not require API keys. The only runtime input is a local
configuration JSON plus local CSV fixtures.

Known design boundaries (not vulnerabilities):

- `fin-audit verify` computes SHA-256 over a fixed set of local files. It detects
  byte changes to files already listed in the report; it is not a tamper-proof
  seal. See `fin_audit/report.py` and the `SELF_HASH_SCOPE_NOTE` constant.
- Gate states F=NOT_OPEN / D=BLOCKED / D1=PENDING are hard-pinned constants.
  A green pipeline run does not open any gate.

## Credentials

No credentials are stored in this repository.
