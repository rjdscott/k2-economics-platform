# Research: YAML library for contracts and repository tooling

- Date: 2026-12-04
- Practice: research
- Status: Complete
- Author: agent (Opus) for PLAN task M0.0; no sub-agents
- Links: [ADR 0028](../../adr/0028-yaml-library.md), DESIGN.md sections 5 and 6.6, PLAN M0.0, M0.2a and M0.5

## Question

Which Python YAML library should load contracts and the YAML that repository tooling reads, judged on safe loading, error positions, YAML 1.2 scalars, exact decimals, duplicate keys, types for mypy `--strict`, maintenance, licence and footprint? PLAN M0.0 names YAML 1.1 coercion as the deciding factor.

## Method

Primary sources only: PyPI JSON metadata, the libraries' own documentation and changelogs, and the GitHub REST API for repository status, all read on 2026-12-04 with a generic client name. Behaviour was observed in throwaway environments outside the repository, for example `uv run --no-project --python 3.12 --with 'ruamel.yaml==0.19.1' python t_ruamel.py`, on CPython 3.12.3. Nothing was installed into the repository. Versions observed: PyYAML 6.0.4 (with its libyaml extension), ruamel.yaml 0.19.1, strictyaml 1.7.3, pydantic-yaml 1.7.0, Pydantic 2.14.4, mypy 2.4.1, ruff 0.17.6.

Input `sample.yaml`, loaded by each library:

```yaml
region: NO
flag_on: on
flag_y: y
answer: yes
confirmed_on: 2026-12-04
scheduled_at: 2027-01-27T11:30
clock: 11:30
octal: 010
eight: 08
leading_zero: 01
underscored: 1_000
exp: 1e3
decimal: 0.10
version: 1.0.0
empty: null
on: [push]
```

Observed values (Python `repr`, type where it matters):

| Key | PyYAML `safe_load` | ruamel.yaml `YAML()` | strictyaml `dirty_load` |
|---|---|---|---|
| `region: NO` | `False` | `'NO'` | `'NO'` |
| `flag_on: on` | `True` | `'on'` | `'on'` |
| `flag_y: y` | `'y'` | `'y'` | `'y'` |
| `answer: yes` | `True` | `'yes'` | `'yes'` |
| `confirmed_on: 2026-12-04` | `datetime.date(2026, 12, 4)` | `datetime.date(2026, 12, 4)` | `'2026-12-04'` |
| `scheduled_at: 2027-01-27T11:30` | `'2027-01-27T11:30'` | `'2027-01-27T11:30'` | `'2027-01-27T11:30'` |
| `clock: 11:30` | `690` | `'11:30'` | `'11:30'` |
| `octal: 010` | `8` | `10` (ScalarInt) | `'010'` |
| `eight: 08` | `'08'` | `8` (ScalarInt) | `'08'` |
| `leading_zero: 01` | `1` | `1` (ScalarInt) | `'01'` |
| `underscored: 1_000` | `1000` | `1000` (ScalarInt) | `'1_000'` |
| `exp: 1e3` | `'1e3'` | `1000.0` (ScalarFloat) | `'1e3'` |
| `decimal: 0.10` | `0.1` (float) | `0.1` (ScalarFloat) | `'0.10'` |
| `version: 1.0.0` | `'1.0.0'` | `'1.0.0'` | `'1.0.0'` |
| `empty: null` | `None` | `None` | `'null'` |
| key `on:` | `True` | `'on'` | `'on'` |

ruamel.yaml `YAML(typ='safe', pure=True)` gave the same values as `YAML()`, with plain `int`, `float` and `list` types. The ruamel.yaml rows were identical on CPython 3.14.

## Claims

| ID | Claim | Status | Evidence (quote or observation) | Source URL | Accessed |
|---|---|---|---|---|---|
| C-01 | PyYAML's latest release is 6.0.4, MIT, no runtime dependencies | confirmed | PyPI: version 6.0.4, first file uploaded 2026-11-20, licence MIT, `requires_dist` empty; release notes add Python 3.15 and fix exponential merge-key expansion. 6.0.3 was 2025-09-25 | https://pypi.org/pypi/pyyaml/json, https://github.com/yaml/pyyaml/releases/tag/6.0.4 | 2026-12-04 |
| C-02 | PyYAML implements YAML 1.1, not 1.2 | confirmed | "PyYAML features a complete YAML 1.1 parser". Observed: `NO` loads as `False`, `on` as `True`, `11:30` as `690`, `010` as `8` (table above) | https://pypi.org/project/PyYAML/ | 2026-12-04 |
| C-03 | PyYAML is safe by default for the calls we would make | confirmed | `safe_load` "recognizes only standard YAML tags and cannot construct an arbitrary Python object". 6.0 changelog: "always require `Loader` arg to `yaml.load()`" (PR 561). Observed: `yaml.load("a: 1")` raises `TypeError: load() missing 1 required positional argument: 'Loader'`; `safe_load("!!python/object/apply:os.system ['true']")` raises `ConstructorError could not determine a constructor for the tag 'tag:yaml.org,2002:python/object/apply:os.system'` | https://pyyaml.org/wiki/PyYAMLDocumentation, https://github.com/yaml/pyyaml/blob/main/CHANGES | 2026-12-04 |
| C-04 | PyYAML accepts duplicate keys silently, and YAML 1.1 booleans make distinct codes collide | confirmed | Observed: a mapping with `confirmed: true` then `confirmed: false` loads as `{'confirmed': False}` with no error. `codes: {NO: Norway, no: other, FR: France}` loads as `{False: 'other', 'FR': 'France'}`: Norway is lost without an error | observed | 2026-12-04 |
| C-05 | PyYAML gives line and column for syntax errors; positions of valid nodes need a separate `compose` pass | confirmed | Docs: `Mark(name, index, line, column, buffer, pointer)`, "line and column ... (starting from 0)". Observed: syntax error `expected ',' or ']', but got ':'` at line 4, column 6; `yaml.compose` gave `dimensions[1].role` at line 5, column 27 | https://pyyaml.org/wiki/PyYAMLDocumentation | 2026-12-04 |
| C-06 | PyYAML needs the typeshed stub package for mypy `--strict` | confirmed | Observed without stubs: `error: Library stubs not installed for "yaml"  [import-untyped]`. With `types-PyYAML==6.0.12.20261122` (Apache-2.0, typeshed, uploaded 2026-11-22): `Success: no issues found in 1 source file` | https://pypi.org/pypi/types-pyyaml/json | 2026-12-04 |
| C-07 | ruamel.yaml's latest release is 0.19.1, MIT, with no required dependencies | confirmed | PyPI: 0.19.1 uploaded 2026-01-02, MIT, one `py3-none-any` wheel, `requires_dist` lists only extras (`libyaml`, `oldlibyaml`, `jinja2`, `docs`). README: "Starting with 0.19.1 `ruamel.yaml` no longer has a dependency on `ruamel.yaml.clibz` nor on the old `ruamel.yaml.clib`" and "If you are using `ruamel.yaml` in its default (round-trip, `YAML(typ='rt')`) mode, there is currently no advantage of installing either optional extension". Releases in 2025: 0.18.14 to 0.19.0, six in seven months. The README's own header table still reads 0.19.0, 2025-01-02 | https://pypi.org/pypi/ruamel.yaml/json | 2026-12-04 |
| C-08 | ruamel.yaml loads YAML 1.2 by default | confirmed | "PyYAML supports the YAML 1.1 standard, ruamel.yaml supports YAML 1.2 ... YAML 1.2 dropped support for several features unquoted Yes, No, On, Off ... no longer supports sexagesimals ... unless the YAML document is loaded with an explicit version==1.1 or the document starts with: % YAML 1.1". Observed: table above | https://yaml.dev/doc/ruamel.yaml/pyyaml/, https://yaml.dev/doc/ruamel.yaml/detail/ | 2026-12-04 |
| C-09 | ruamel.yaml still resolves unquoted ISO dates to `datetime.date` in YAML 1.2 mode | confirmed | Observed: `confirmed_on: 2026-12-04` loads as `datetime.date(2026, 12, 4)`; `2025-10` and `2027-01-27T11:30` stay strings | observed | 2026-12-04 |
| C-10 | ruamel.yaml's default loader cannot construct arbitrary Python objects | confirmed | "The default loader (typ='rt') is a direct derivative of the safe loader, without the methods to construct arbitrary Python objects that make the unsafe loader unsafe". Observed: `!!python/object/apply:os.system ['true']` loads as inert data `['true']`; `id: !!python/name:os.system abs` loads as a `TaggedScalar`, which a Pydantic `str` field rejects ("Input should be a valid string"). `typ='unsafe'` still exists, deprecation "pending" | https://yaml.dev/doc/ruamel.yaml/api/, https://pypi.org/project/ruamel.yaml/ | 2026-12-04 |
| C-11 | ruamel.yaml rejects duplicate keys by default | confirmed | "In the new API (starting 0.15.1) duplicate keys in mappings are no longer allowed by default". Observed: `DuplicateKeyError ... found duplicate key "confirmed" with value "False" (original value: "True") in "dup.yaml", line 5, column 3` | https://yaml.dev/doc/ruamel.yaml/api/ | 2026-12-04 |
| C-12 | ruamel.yaml's round-trip loader keeps line and column on every mapping and sequence | confirmed | "collection objects (when read in via RoundTripParser) have an lc property that contains line and column info lc.line and lc.col. Individual positions for mappings and sequences can also be retrieved (lc.key('a'), lc.value('a') resp. lc.item(3))". Observed: `lc.value("role")` on `dimensions[1]` gave line 5, column 27; syntax error at line 4, column 6 | https://yaml.dev/doc/ruamel.yaml/detail/ | 2026-12-04 |
| C-13 | ruamel.yaml ships inline types | confirmed | Wheel contains `ruamel/yaml/py.typed`. Observed: mypy `--strict` on a snippet using `YAML().load` and `CommentedMap.lc.value`: `Success: no issues found in 1 source file` | observed | 2026-12-04 |
| C-14 | ruamel.yaml's C-backed safe loader behaves more like YAML 1.1 | confirmed | "Provide pure=True to enforce using the pure Python implementation, otherwise the faster C libraries will be used when possible/available but these behave slightly different (and sometimes more like a YAML 1.1 loader)" | https://yaml.dev/doc/ruamel.yaml/basicuse/ | 2026-12-04 |
| C-15 | ruamel.yaml carries maintenance and API risk | partly | README: "breaking changes, that may make future uploads to PyPI impossible", after a PyPI request to rename the project under PEP 625. Docs: "any packages depending on ruamel.yaml should pin the version with which they are testing"; "With 0.18 the entry functions for the old API has been removed". Source and tracker on SourceForge. That one person maintains it is inferred from the README's first-person notes, not stated | https://pypi.org/project/ruamel.yaml/, https://yaml.dev/doc/ruamel.yaml/api/ | 2026-12-04 |
| C-16 | strictyaml is unmaintained in practice and untyped | confirmed | PyPI: 1.7.3 uploaded 2023-03-10, MIT, requires `python-dateutil`. GitHub API: last push 2025-05-23, 129 open issues, not archived. The wheel vendors an old ruamel.yaml copy (28 files under `strictyaml/ruamel/`); its `__version__` reads 1.6.2. No `py.typed`; mypy `--strict`: `module is installed, but missing library stubs or py.typed marker  [import-untyped]` | https://pypi.org/pypi/strictyaml/json, https://api.github.com/repos/crdoconnor/strictyaml | 2026-12-04 |
| C-17 | strictyaml refuses flow style unless `dirty_load` is used, keeps every scalar a string, and does not build Python objects | confirmed | "StrictYAML refuses to parse flow style and node anchors by default ... allowed with the "dirty_load" method". Its docs carry the page "Why does StrictYAML not parse direct representations of Python objects?". Observed: `load` raises `FlowMappingDisallowed` on `- {id: MEASURE, role: measure_type}`; `dirty_load(..., allow_flow_style=True)` returns strings for every scalar, `null` as `'null'`; duplicate keys raise `DuplicateKeysDisallowed` | https://hitchdev.com/strictyaml/using/alpha/restrictions/loading-dirty-yaml/, https://hitchdev.com/strictyaml/why/flow-style-removed/ | 2026-12-04 |
| C-18 | pydantic-yaml is a maintained wrapper over ruamel.yaml whose errors carry no position | confirmed | PyPI: 1.7.0 uploaded 2026-06-21, MIT, requires `pydantic<3,>=1.10.0`, `ruamel-yaml<0.20.0,>=0.17.0`, `typing-extensions>=4.5.0`; ships `py.typed`. Observed: `parse_yaml_raw_as` keeps `NO`, raises `DuplicateKeyError`, and a type error reads `1 validation error for Src licence.id Input should be a valid string [type=string_type, input_value=3, input_type=int]`, with no line or column | https://pypi.org/pypi/pydantic-yaml/json | 2026-12-04 |
| C-19 | pre-commit and yamllint both depend on PyYAML | confirmed | pre-commit 4.7.0 `requires_dist` includes `pyyaml>=5.1`; yamllint 1.38.0 includes `pyyaml` (yamllint is GPL-3.0-or-later) | https://pypi.org/pypi/pre-commit/json, https://pypi.org/pypi/yamllint/json | 2026-12-04 |
| C-20 | ruff can forbid importing PyYAML | confirmed | Rule `banned-api (TID251)`, option `lint.flake8-tidy-imports.banned-api`. Observed with ruff 0.17.6 and `"yaml".msg` set: `TID251 \`yaml\` is banned` on both `import yaml` and `from yaml import safe_load` | https://docs.astral.sh/ruff/rules/banned-api/ | 2026-12-04 |
| C-21 | An unquoted decimal can lose digits on its way to a `Decimal` field | confirmed | Observed (Pydantic 2.14.4, ruamel.yaml 0.19.1): `scale: 123456789012.123456` loads as a float and validates as `Decimal('123456789012.12346')`, without an error. A float `0.1` validates as `Decimal('0.1')`. `Annotated[Decimal, Strict()]` rejects both the float `0.1` and the string `'0.10'` ("Input should be an instance of Decimal"), so strict mode alone cannot require strings | observed | 2026-12-04 |
| C-22 | Pydantic rejects a YAML 1.1 boolean where a string is expected, and accepts ruamel.yaml containers | confirmed | Observed: `{"region": False}` fails with `loc=('region',)`, "Input should be a valid string"; a `False` key in `dict[str, str]` fails with `loc=('codes', 0, '[key]')`. A ruamel `CommentedMap` validates (`region='NO' codes={'NO': 'Norway'}`) | observed | 2026-12-04 |
| C-23 | MIT is compatible with Apache-2.0 | confirmed | ASF Category A, "Licenses in Category A may be included in Apache Software Foundation products", lists "MIT/X11" | https://www.apache.org/legal/resolved.html | 2026-12-04 |

## Design-impacting findings

| ID | Finding | Affects | Follow-up |
|---|---|---|---|
| C-02, C-04 | PyYAML silently turns codes such as `NO` into `False`, and two distinct codes into one key; GitHub's `on:` key loads as `True` | ADR 0028 | Choose a YAML 1.2 loader |
| C-09 | ruamel.yaml still loads unquoted ISO dates as dates | M0.4, M0.5 | Date fields are typed `date`; a date-like string is quoted |
| C-21 | Exact decimals must be written as quoted strings, and Pydantic `Strict()` cannot enforce that | M0.4, DESIGN.md section 5.3 (`max_abs` example) | A before-validator on `Decimal` fields that rejects floats |
| C-08 | A `%YAML 1.1` directive switches a document back to YAML 1.1 | M0.5 | Optional lint rule if one ever appears |
| C-15 | ruamel.yaml may stop publishing to PyPI under its current name | ADR 0028, M0.2a | Pin below 0.20 in `uv.lock`; fallback recorded in ADR 0028 |
| C-19, C-20 | PyYAML is importable in the workspace through pre-commit | M0.2a | ruff `TID251` bans `yaml` |

## Not checked

- Load speed: contracts are small and few, so speed is not a driver.
- ruamel.yaml's documentation page on processing unchecked input: contracts are reviewed repository files, not external input.
- Rust-based or other less common YAML parsers: PLAN M0.0 names PyYAML and ruamel.yaml, and the drivers favour established libraries.
- Whether ruamel.yaml reports a document's `%YAML` directive after loading.
- Which ruamel.yaml loader type pydantic-yaml uses internally.
