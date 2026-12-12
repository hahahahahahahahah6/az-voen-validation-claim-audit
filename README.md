# Azerbaijan tax identifier claim audit

This tool compares selected documentation statements about the Azerbaijan VOEN tax identifier with static Python call evidence. It does not execute the inspected project or establish ownership of an identifier. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m az_voen_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.az.voen` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate voen number
no voen validation
documented-az-voen-validation-claim-false
documented-no-az-voen-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, VOEN is a ten-digit Azerbaijan tax number. Its first two digits identify a territorial unit, the next six form a serial, the ninth is a check digit, and the final digit indicates a legal person (1) or natural person (2). The module checks length, digit format, final component, then checksum. The checksum uses weights 4, 1, 8, 6, 2, 7, 5, 3 on the first eight digits, with the sum modulo 11 compared to the ninth digit; a result of 10 cannot match. Compaction removes spaces and surrounding whitespace, and pads a nine-character result with a leading zero; hyphens remain. The module exposes `validate`, `is_valid`, `compact` and `clean`, but not `format`, `calc_check_digit` or a public `checksum`. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
