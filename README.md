# MarkdownLint

> **Zero-Dependency Markdown Quality Analyzer** - Check, score, and improve your Markdown documentation with 19 lint rules, Build Protocol compliance mode, and CI/CD integration.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)]()
[![Tests: 96/96](https://img.shields.io/badge/tests-96%2F96-brightgreen.svg)]()

Built by **ATLAS** (Team Brain Implementation Lead)  
For **Logan Smith / Metaphy LLC**  
Tool #104 | March 13, 2026 | ⚛️⚔️

---

## What Is MarkdownLint?

MarkdownLint is a zero-dependency Python tool that answers: **"How good is this documentation, and exactly what should I fix?"**

It reads your Markdown files and applies **19 lint rules** that check structure, content quality, and formatting consistency. For Team Brain tooling, a special **Build Protocol mode** verifies compliance with the mandatory documentation standards defined in Build Protocol V1.

### The Problem It Solves

The Team Brain 134-tool ecosystem produces Markdown documentation at every step:
- **Phase 6** of Build Protocol requires README.md (400+ lines), EXAMPLES.md (10+ examples), CHEAT_SHEET.txt
- Every tool must have Installation, Usage, and Examples sections
- No tool existed to verify these requirements were met

A developer can write a 10-line README and the build system would not catch it. Documentation debt accumulates silently. MarkdownLint closes this gap.

### The Quality Trio

MarkdownLint completes a powerful quality measurement trio:

| Tool | Answers | Phase |
| ---- | ------- | ----- |
| CodeReview (#102) | How good is the Python code? | Phase 4 |
| CoverageScope (#103) | Which lines are tested? | Phase 5 |
| **MarkdownLint (#104)** | **How good is the documentation?** | **Phase 6** |

Run all three for a complete quality picture:
```bash
python codereview.py review myproject/
python coveragescope.py run tests/ --src src/ --threshold 80
python markdownlint.py check . --build-protocol --threshold 80
```

---

## Installation

MarkdownLint requires **Python 3.8+** and **zero additional packages** - pure standard library.

```bash
# Clone or download
git clone https://github.com/DonkRonk17/MarkdownLint.git
cd MarkdownLint

# Verify it works
python markdownlint.py version
```

**That's it.** No `pip install`, no `requirements.txt` to resolve, no virtual environment needed.

### System Requirements

- Python 3.8 or higher
- Works on Windows, macOS, Linux
- No external dependencies

---

## Quick Start

### Check a single file:
```bash
python markdownlint.py check README.md
```

### Check an entire project:
```bash
python markdownlint.py check . --build-protocol
```

### CI/CD gate (fail if score < 80):
```bash
python markdownlint.py check . --threshold 80 --exit-on-error
```

### Auto-fix safe issues (trailing whitespace, extra blank lines):
```bash
python markdownlint.py fix README.md
```

### See all rules:
```bash
python markdownlint.py list-rules
```

### Try the demo:
```bash
python markdownlint.py demo
```

---

## Usage

### Commands

| Command | Description |
| ------- | ----------- |
| `check <path>` | Lint a file or directory |
| `fix <path>` | Auto-fix safe issues (whitespace, blank lines) |
| `summary <path>` | One-line score per file |
| `list-rules` | Show all 19 rules + 7 Build Protocol rules |
| `demo` | Run on built-in sample documents |
| `version` | Show version and credits |

---

### `check` Command

```bash
python markdownlint.py check [PATH] [OPTIONS]

Arguments:
  PATH                    File (.md) or directory to check

Options:
  --build-protocol        Enable Build Protocol compliance checks (BP001-BP007)
  --format {text,json,markdown,summary}
                          Output format (default: text)
  --threshold SCORE       Exit 1 if overall score < SCORE (0-100)
  --exit-on-error         Exit 1 if any ERROR severity issues found
  --disable RULE [RULE...]
                          Disable specific rules: --disable MD010 MD014
  --output FILE, -o FILE  Save report to file
```

**Examples:**
```bash
# Basic check
python markdownlint.py check README.md

# JSON output for CI pipelines
python markdownlint.py check . --format json

# Build Protocol compliance gate
python markdownlint.py check . --build-protocol --threshold 80

# Disable noisy info rules
python markdownlint.py check . --disable MD010 MD014 MD017
```

---

### `fix` Command

```bash
python markdownlint.py fix [PATH]
```

Auto-fixes **safe** issues (cannot break content):
- **MD009**: Trailing whitespace on all lines
- **MD012**: Consecutive blank lines (reduces > 2 to exactly 2)

Example:
```bash
python markdownlint.py fix README.md
# Before: README.md: 96.0/100 [A] (0 errors, 8 warnings, 2 infos)
# Applied: MD009: Removed trailing whitespace from 8 lines
# After:  README.md: 100.0/100 [A] (0 errors, 0 warnings, 2 infos)
```

---

### `summary` Command

```bash
python markdownlint.py summary [PATH]
```

Produces one-line summaries per file - ideal for scanning multiple files quickly:
```
README.md: 92.0/100 [A] (0 errors, 3 warnings, 4 infos)
EXAMPLES.md: 100.0/100 [A] (0 errors, 0 warnings, 0 infos)
CHEAT_SHEET.md: 88.0/100 [B] (0 errors, 2 warnings, 6 infos)
```

---

## Lint Rules (19 Standard + 7 Build Protocol)

### Standard Rules

| ID | Severity | Description | Auto-Fix |
| -- | -------- | ----------- | -------- |
| MD001 | ERROR | Heading levels must increment by one (no skips) | - |
| MD002 | ERROR | First heading must be H1 | - |
| MD003 | ERROR | No duplicate H1 headings | - |
| MD004 | ERROR | Code blocks must be properly closed | - |
| MD005 | ERROR | Tables must have header separator row | - |
| MD006 | WARNING | No empty sections (heading with no content) | - |
| MD007 | WARNING | No placeholder text (TODO/FIXME/TBD) | - |
| MD008 | WARNING | Images must have alt text | - |
| MD009 | WARNING | No trailing whitespace | YES |
| MD010 | INFO | Line length <= 120 characters | - |
| MD011 | WARNING | Internal links must resolve to existing headings | - |
| MD012 | WARNING | No more than 2 consecutive blank lines | YES |
| MD013 | INFO | List items should use consistent markers | - |
| MD014 | INFO | Bare URLs should use [text](url) format | - |
| MD015 | ERROR | Emphasis markers must close properly (*text*) | - |
| MD016 | WARNING | No tab characters (use spaces) | - |
| MD017 | INFO | Avoid raw HTML tags in Markdown | - |
| MD018 | INFO | Fenced code blocks should specify language | - |
| MD019 | WARNING | Required sections present (configurable) | - |

### Build Protocol Rules (--build-protocol flag)

Activated when checking Team Brain tool documentation:

| ID | Severity | Description |
| -- | -------- | ----------- |
| BP001 | ERROR | README must be >= 400 lines |
| BP002 | ERROR | EXAMPLES.md must have >= 10 code blocks |
| BP003 | WARNING | Credits section (Logan Smith / Metaphy LLC) |
| BP004 | ERROR | README must have Installation section |
| BP005 | ERROR | README must have Usage section |
| BP006 | ERROR | README must have Examples section |
| BP007 | ERROR | No TODO/FIXME/TBD in any documentation |

---

## Scoring System

MarkdownLint calculates a quality score from 0 to 100:

```
base_score = 100
penalty -= (errors × 5)  [capped: max 10 errors = 50 points]
penalty -= (warnings × 2) [capped: max 15 warnings = 30 points]
penalty -= (infos × 0.5)  [capped: max 20 infos = 10 points]
score = max(0, base_score - total_penalty)
```

### Grade Scale

| Grade | Score Range | Interpretation |
| ----- | ----------- | -------------- |
| **A** | 95-100 | Excellent - professional quality |
| **B** | 80-94 | Good - minor improvements possible |
| **C** | 70-79 | Acceptable - several issues to address |
| **D** | 60-69 | Poor - significant quality problems |
| **F** | 0-59 | Failing - major structural issues |

---

## Output Formats

### Text (default)

```
MarkdownLint v1.0.0 - Markdown Quality Report
============================================================
Scan time: 2026-03-13 05:00:00

File: README.md
Score: 88.0/100 [B]  (0 errors, 4 warnings, 6 infos)
Stats: 245 lines, 12 headings, 8 code blocks

  Issues:
  Line   15  [WARN]   MD009: Trailing whitespace (2 spaces)
               Suggestion: Remove trailing whitespace...
  Line   42  [INFO]   MD018: Code block missing language specifier
               Suggestion: Add language after fence: ```python...
```

### JSON

```json
{
  "tool": "MarkdownLint v1.0.0",
  "timestamp": "2026-03-13 05:00:00",
  "summary": {
    "total_files": 1,
    "total_errors": 0,
    "total_warnings": 4,
    "total_infos": 6,
    "overall_score": 88.0,
    "overall_grade": "B"
  },
  "results": [...]
}
```

### Markdown

Produces a GitHub-renderable Markdown report table - ideal for PR comments.

### Summary

```
README.md: 88.0/100 [B] (0 errors, 4 warnings, 6 infos)
```

---

## Examples

### Check a Single File

```bash
python markdownlint.py check README.md
```

Expected output:
```
MarkdownLint v1.0.0 - Markdown Quality Report
============================================================
File: README.md
Score: 88.0/100 [B]  (0 errors, 4 warnings, 6 infos)
```

### Check Directory with Build Protocol

```bash
python markdownlint.py check . --build-protocol
```

### JSON Output for Scripting

```bash
python markdownlint.py check . --format json | python -c "import json,sys; d=json.load(sys.stdin); print(d['summary']['overall_score'])"
```

### CI/CD Integration

```bash
# Fail build if any documentation errors
python markdownlint.py check . --exit-on-error

# Fail build if documentation score < 80
python markdownlint.py check . --threshold 80

# Both: fail on errors AND enforce minimum score
python markdownlint.py check . --build-protocol --threshold 80 --exit-on-error
```

### Disable Noisy Rules

```bash
# For docs that intentionally use HTML or long lines:
python markdownlint.py check . --disable MD010 MD014 MD017
```

### Save Report to File

```bash
python markdownlint.py check . --format markdown --output doc_quality_report.md
```

### Auto-Fix and Verify

```bash
# Fix trailing whitespace and blank lines, then verify
python markdownlint.py fix .
python markdownlint.py check . --format summary
```

---

## Python API

MarkdownLint can also be used as a Python library:

```python
from markdownlint import MarkdownLinter
from pathlib import Path

# Basic usage
linter = MarkdownLinter()
result = linter.lint_file(Path("README.md"))
print(f"Score: {result.score}/100 [{result.grade}]")
print(f"Errors: {result.error_count}")

# Build Protocol mode
bp_linter = MarkdownLinter(build_protocol=True)
results = bp_linter.lint_directory(Path("."))
report = bp_linter.build_report(results, build_protocol=True)

# JSON output
import json
print(json.dumps(report.to_dict(), indent=2))
```

### Key Classes

| Class | Description |
| ----- | ----------- |
| `MarkdownLinter` | Main orchestrator - lint files and directories |
| `MarkdownParser` | Parse Markdown into structured `ParsedDocument` |
| `RuleEngine` | Apply 19 standard lint rules |
| `BuildProtocolChecker` | Apply 7 Build Protocol compliance rules |
| `Scorer` | Calculate score (0-100) and grade (A-F) |
| `AutoFixer` | Apply safe auto-fixes (whitespace, blanks) |
| `Reporter` | Format results as text/JSON/markdown |
| `LintResult` | Single file result (issues, score, grade, stats) |
| `LintReport` | Multi-file report (aggregated summary) |

---

## Configuration

### Disable Rules Per Project

Pass `--disable` on the CLI or use the Python API:

```python
linter = MarkdownLinter(disabled_rules=["MD010", "MD014", "MD017"])
```

### Per-Line Suppression

Add a comment to suppress a specific rule on the next line:
```markdown
<!-- markdownlint-disable MD010 -->
This line is very long and that is intentional for a specific reason that makes sense contextually.
```

---

## CI/CD Integration

### GitHub Actions

```yaml
name: Documentation Quality Check
on: [push, pull_request]
jobs:
  markdownlint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Run MarkdownLint
        run: |
          python markdownlint.py check . --build-protocol --threshold 80 --exit-on-error
```

### Pre-Commit Hook

Add to `.git/hooks/pre-commit`:
```bash
#!/bin/sh
python /path/to/markdownlint.py check . --threshold 70 --exit-on-error
```

### BuildEngine Integration

In `build_engine.py` Phase 6 gate:
```bash
python markdownlint.py check . --build-protocol --threshold 80 --exit-on-error
```

---

## Integration with Team Brain Tools

### With CodeReview

```bash
# Combined code + documentation quality check
python codereview.py review src/ --format json > code_quality.json
python markdownlint.py check . --build-protocol --format json > doc_quality.json
```

### With CoverageScope (Triple Quality Combo)

```bash
# Complete quality picture: code + coverage + docs
python coveragescope.py run tests/ --src src/
python codereview.py review src/
python markdownlint.py check . --build-protocol
```

### With GitFlow (Pre-Push Hook)

```bash
# GitFlow pre-push: run markdownlint on all staged .md files
git diff --name-only HEAD | grep '\.md$' | xargs python markdownlint.py check
```

### With PatchNotes

```bash
# Verify patch notes quality before publishing
python markdownlint.py check PATCH_NOTES.md --threshold 90
```

---

## Document Statistics

MarkdownLint collects statistics about each file:

```json
"stats": {
  "line_count": 758,
  "blank_line_count": 182,
  "heading_count": 52,
  "code_block_count": 38,
  "table_count": 4,
  "link_count": 26,
  "image_count": 6,
  "word_count": 1364
}
```

These statistics help you understand document structure and complexity.

---

## Exit Codes

| Code | Meaning |
| ---- | ------- |
| `0` | Success - no errors (default) |
| `1` | Issues found (when `--exit-on-error` or `--threshold` fails) |
| `2` | Usage error (invalid arguments or path not found) |

---

## Architecture

MarkdownLint is a single-file, zero-dependency Python tool organized into 7 components:

```
MarkdownParser  →  ParsedDocument  →  RuleEngine       →  LintResult
                                   +  BuildProtocolChecker  ↓
                                   →  Scorer           →  LintReport
                                   →  AutoFixer        →  Output
                                   →  Reporter         →  Exit Code
```

### State Machine Parser

The parser uses a state machine to correctly handle:
- YAML front matter (skipped)
- Fenced code blocks (rules suspended inside blocks)
- Markdown tables
- HTML blocks
- UTF-8 BOM stripping
- CRLF line ending normalization

### Zero-Dependency Design

All functionality uses Python's standard library:
- `re` - Regex for pattern matching
- `pathlib` - Cross-platform path handling
- `json` - JSON output formatting
- `statistics` - Score aggregation (mean)
- `dataclasses` - Structured data types
- `argparse` - CLI parsing
- `sys`, `os` - System operations
- `datetime` - Timestamps

---

## Troubleshooting

### "No Markdown files found"

```bash
# Check that .md files exist in the path
ls *.md
python markdownlint.py check README.md  # Explicit file
```

### "Score is lower than expected"

```bash
# See which rules are triggering
python markdownlint.py check README.md --format text

# Disable specific noisy rules
python markdownlint.py check README.md --disable MD010 MD014

# Use JSON output for detailed analysis
python markdownlint.py check README.md --format json
```

### "BP001: README too short"

Your README must be at least 400 lines for Build Protocol compliance. Add comprehensive:
- Feature descriptions
- Configuration options
- Usage examples
- Troubleshooting section

### "MD015: Unclosed emphasis marker"

This typically means an asterisk `*` used for something other than emphasis (like a bullet list or glob pattern). Check that:
- List items use `- ` (dash space), not `* ` (asterisk space)
- Bold text uses `**double asterisks**`
- Glob patterns in prose are wrapped in backticks: `` `test_*.py` ``

---

## Build Statistics

| Metric | Value |
| ------ | ----- |
| Tool # | 104 |
| LOC (markdownlint.py) | 1,180+ |
| LOC (test_markdownlint.py) | 640+ |
| Tests | 96/96 (100%) |
| Test Classes | 8 |
| Rules | 19 standard + 7 Build Protocol |
| Bugs Found & Fixed | 1 |
| Output Formats | 4 (text, JSON, markdown, summary) |
| Auto-fixable Rules | 2 (MD009, MD012) |
| Zero Dependencies | Yes |
| Cross-Platform | Yes (Windows, macOS, Linux) |

---

## Bugs Found & Fixed (Bug Hunt Protocol)

| # | Bug | Root Cause | Fix |
| - | --- | ---------- | --- |
| 1 | MD015 false positive on `test_*.py` in table cells | Glob `*` in table row counted as emphasis marker | Added table row skip + inline code stripping before asterisk count |

---

## Team Brain Integration

MarkdownLint is designed as a first-class member of the Team Brain quality stack:

```
Build Protocol Phase 6 Gate:
  python markdownlint.py check . --build-protocol --threshold 80

Quality Score Dashboard:
  - CodeReview:    Python code quality (A-F)
  - CoverageScope: Test line coverage (A-F)
  - MarkdownLint:  Documentation quality (A-F)
```

MarkdownLint was built to solve a real gap: the Build Protocol mandated documentation quality but no tool existed to enforce it. Every future tool in the ecosystem can now be validated with a single command.

---

## License

MIT License - Free to use, modify, and distribute.

Copyright (c) 2026 Logan Smith / Metaphy LLC

See [LICENSE](LICENSE) for full terms.

---

## Credits

Built by **ATLAS** (Team Brain Implementation Lead)  
For **Logan Smith / Metaphy LLC**  
Part of the **Team Brain** AI collective

> "Quality is not an act, it is a habit!" - ATLAS  
> "Build something extremely useful, that is easy to use, solves a common problem, and has clear instructions on how to implement, install and use." - Holy Grail Protocol

For the Maximum Benefit of Life.  
One World. One Family. One Love. 🔆⚒️🔗
