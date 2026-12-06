<p align="center">
  <img src="assets/branchscope-banner.svg" alt="BranchScope — see the path, run the right tests" width="100%">
</p>

<p align="center">
  <strong>Know which tests your Python changes are likely to affect.</strong><br>
  Static import analysis · Clear reasons · CI-ready output
</p>

<p align="center">
  <a href="https://github.com/codboy-labs/branchscope/releases/latest"><img src="https://img.shields.io/github/v/release/codboy-labs/branchscope?label=latest%20release" alt="Latest release"></a>
  <a href="https://github.com/codboy-labs/branchscope/actions/workflows/ci.yml"><img src="https://github.com/codboy-labs/branchscope/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB" alt="Python 3.11 or newer">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/codboy-labs/branchscope" alt="MIT license"></a>
</p>

## Install

~~~bash
python -m pip install "git+https://github.com/codboy-labs/branchscope.git@v0.3.0"
~~~

Then run this in your Python repository:

~~~bash
branchscope impact . --base origin/main
~~~

Or try the included sample project:

~~~bash
branchscope impact examples/sample_project --changed src/nebula/engine.py
~~~

<p align="center"><a href="https://github.com/codboy-labs/branchscope">⭐ Star BranchScope on GitHub</a> · <a href="https://github.com/codboy-labs/branchscope/releases">See releases</a></p>

## Why BranchScope

- **See why a test was selected:** reports show the shortest import chain from changed code to each recommended test.
- **Spend CI time where it matters:** export selected tests to GitHub Actions and fall back to the full suite when impact is unknown.
- **Keep analysis safe and simple:** source is parsed with Python's AST; BranchScope never imports or executes your project code.
- **Use the report anywhere:** terminal, JSON, Markdown, Mermaid, or standalone HTML.
- **No runtime dependencies:** the analyzer uses only Python's standard library.

## Commands

### Map imports

~~~bash
branchscope graph .
branchscope graph . --format json --output reports/graph.json
branchscope graph . --format mermaid --output reports/imports.mmd
branchscope graph . --format html --output reports/imports.html
~~~

The graph includes internal modules only. Standard-library and third-party imports are intentionally left out.

### Find impacted tests

~~~bash
branchscope impact .
branchscope impact . --base origin/main
branchscope impact . --changed src/my_package/service.py --changed tests/test_service.py
branchscope impact . --base origin/main --format markdown --output reports/impact.md
~~~

Without --base, BranchScope checks staged, unstaged, and untracked files. With --base, it also compares BASE...HEAD. Explicit --changed arguments replace Git-based change discovery.

### Use the BranchScope GitHub Action

The action publishes `test_paths` and `run_all` outputs for your workflow. Fetch full history so Git can compare your branch with the base ref:

~~~yaml
- uses: actions/checkout@v7
  with:
    fetch-depth: 0

- uses: actions/setup-python@v7
  with:
    python-version: "3.12"

- id: impact
  uses: codboy-labs/branchscope@v0.3.0
  with:
    path: .
    base: origin/main

- name: Run recommended tests
  if: ${{ steps.impact.outputs.run_all == 'false' }}
  env:
    TEST_PATHS: ${{ steps.impact.outputs.test_paths }}
  run: python -c 'import json, os, subprocess, sys; sys.exit(subprocess.call([sys.executable, "-m", "pytest", *json.loads(os.environ["TEST_PATHS"])]))'

- name: Run the full suite when impact is unknown
  if: ${{ steps.impact.outputs.run_all == 'true' }}
  run: pytest
~~~

`test_paths` is a JSON array. `run_all` is `true` when no impacted tests are found, so the example falls back to the full suite.

### Use the CLI in GitHub Actions

Append the machine-readable output directly to `$GITHUB_OUTPUT`:

~~~yaml
- id: impact
  run: branchscope impact . --base origin/main --format github-actions >> "$GITHUB_OUTPUT"
- name: Run recommended tests
  if: steps.impact.outputs.run_all == 'false'
  env:
    TEST_PATHS: ${{ steps.impact.outputs.test_paths }}
  run: python -c 'import json, os, subprocess, sys; sys.exit(subprocess.call([sys.executable, "-m", "pytest", *json.loads(os.environ["TEST_PATHS"])]))'
- name: Run full suite when impact is unknown
  if: steps.impact.outputs.run_all == 'true'
  run: pytest
~~~

The output contains `test_paths` as a JSON array and `run_all` as `true` when the analyzer finds no impacted tests. This fallback avoids accidentally skipping CI for changes outside the Python import graph.

### Configure the scan

Run branchscope init to create a starter .branchscope.toml:

~~~toml
[branchscope]
source_roots = ["src", "tests"]
test_paths = ["tests", "test"]
exclude = [".git", ".venv", "venv", "__pycache__", "build", "dist", "node_modules"]
~~~

When source_roots is empty and a src directory exists, BranchScope scans src plus configured test directories. Otherwise, it scans the repository root. Root paths are relative to the repository.

## Risk levels

The distance is the number of internal import edges between a changed module and an affected test:

| Level | Distance |
| --- | ---: |
| High | 0–1 |
| Medium | 2–3 |
| Low | 4+ |

These are prioritization hints, not a guarantee that a test will fail. Run the full suite before merging when the change warrants it.

## Example

The sample project in examples/sample_project contains a small application and two tests. From the BranchScope repository root:

~~~bash
python -m branchscope graph examples/sample_project --format mermaid
python -m branchscope impact examples/sample_project --changed src/nebula/engine.py
~~~

Example import chain explaining the recommendation:

~~~mermaid
flowchart LR
  engine["nebula.engine"] --> route["nebula.route"]
  route --> test_route["test_route"]
~~~

## How the analysis works

1. Walk configured source roots while skipping excluded directories.
2. Parse Python files with ast.parse and collect import statements.
3. Resolve imports against modules found inside the repository.
4. Walk the reverse graph from changed modules and report test modules in that closure.

BranchScope does not execute project code, install project dependencies, or call external services.

## Limits

- Dynamic imports, plugin registries, reflection, and runtime-generated modules are not visible to static AST analysis.
- Imports that cannot be resolved to a scanned repository module are omitted from the graph.
- Test detection uses common file names and configured test directory names.
- A test recommendation is a useful subset candidate, not a replacement for a full test run.
- Deleted files are reported as changes but cannot always be linked to dependents if their module was absent from the scanned source tree.

## Development

~~~bash
python -m pip install -e ".[dev]"
ruff check .
pytest
~~~

Pull requests run the same lint and test commands on Python 3.12.

## License

BranchScope is licensed under the MIT License. See LICENSE.

