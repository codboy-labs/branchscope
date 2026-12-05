# BranchScope

Static test-impact analysis for Python repositories. BranchScope maps internal imports, follows reverse dependencies from changed modules, and recommends the test files most likely to need a run.

It reads source with Python's AST module. It never imports or executes code from the repository being analyzed.

## What it does

- Builds an internal Python import graph, including relative imports.
- Finds direct and transitive dependents of changed modules.
- Ranks affected tests by distance from the changed code.
- Shows the shortest import chain that explains each test recommendation.
- Reads branch changes and local edits from Git, or accepts an explicit changed-file list.
- Prints reports as terminal text, JSON, Markdown, Mermaid, or standalone HTML.
- Exports selected tests for GitHub Actions, with a full-suite fallback when no tests match.
- Uses only the Python standard library at runtime.

## Quick start

~~~powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
branchscope init
branchscope graph
branchscope impact --base origin/main
~~~

On macOS or Linux, activate the environment with:

~~~bash
source .venv/bin/activate
~~~

For a quick one-off analysis without installing the command:

~~~bash
python -m branchscope graph .
python -m branchscope impact . --changed src/my_package/service.py
~~~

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

### Use in GitHub Actions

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

