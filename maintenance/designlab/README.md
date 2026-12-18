# OpenPE DesignLab

Offline maintenance experiment for exchanging design knowledge and reproducing verification decisions. Python 3.12 standard library only. It has no desktop hooks, writes no native files and never signs off a design. The project-specific solver registry and evidence stay with the design.

```sh
python -m unittest discover -s tests
python exchange.py A.json B.json C.json
python exchange.py A.json B.json C.json --target target.json --aliases approved.json
```

See the synthetic `sample()` in `tests/test_core.py` for the package schema. Each version identifies immutable content. Keep names stable across authors. A claim specifies equality conditions, typed metric names, roles, mechanism, intent, spatial relationship and a dependency graph of required capabilities and checks. No shell commands, code or numerical acceptance authority are imported. Review free text before sharing. Hashes detect content changes but do not authenticate authors.

An example local target is

```json
{"context":{"topology":"converter"},"roles":{"switch":["local-reference"]},"units":{"peak":"V"},"capabilities":[["simulate","complete"],["maximum","finite"]]}
```

An alias file maps a qualified source such as `B@1.0.0/same` to a reviewed canonical name such as `stress`. Identical claims share a record and keep all sources. Disjoint scopes coexist. Overlap with different content under one name blocks automatic selection. Different names with shared metrics generate review pairs. An optional `--decisions` object maps each disputed name to its exact sorted `candidates` hash list, `choice` hash, `reviewer` and `reason`. Missing roles, units or tools remain blocked. Selection is a proposal for human review, never activation. No semantic equivalence, free-text conflict detection or general inequality solving is assumed.

The kernel handles dependency validation, caching and reverse lookups. A fresh graph represents a single immutable run. Providers must list all inputs and versions. The embedding host supplies trusted capabilities, gates and evidence storage. Use the observation functions with a single writer and a reviewed measurement identity. Raw checksums and residuals support review only. Preserve historical predictions and evaluate revisions on independent held-out data.

Focused tests cover the offline Python modules on Linux. No desktop, Windows or macOS integration is claimed.
