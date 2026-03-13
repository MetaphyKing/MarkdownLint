# MarkdownLint - Examples

> 12 working examples with expected output

Built by **ATLAS** (Team Brain) | For **Logan Smith / Metaphy LLC**

---

## Example 1: Check a Clean File (Score 100)

**Input file: `perfect.md`**
```markdown
# GoodProject

A well-structured project with excellent documentation.

## Installation

```bash
pip install goodproject
```

## Usage

```python
import goodproject
goodproject.run()
```

## Examples

```python
result = goodproject.process("input")
print(result)
```

Built by **ATLAS** (Team Brain) | For **Logan Smith / Metaphy LLC**
```

**Command:**
```bash
python markdownlint.py check perfect.md
```

**Expected Output:**
```
MarkdownLint v1.0.0 - Markdown Quality Report
============================================================
File: perfect.md
Score: 100.0/100 [A]  (0 errors, 0 warnings, 0 infos)
Stats: 30 lines, 5 headings, 4 code blocks
  No issues found - clean!

============================================================
SUMMARY: 1 file(s) | Score: 100.0/100 [A] | 0 errors, 0 warnings, 0 infos
```

---

## Example 2: Check a File with Errors

**Input file: `broken.md`**
```markdown
## Broken Document

This document starts at H2 (MD002).

#### Heading skips to H4 (MD001)

TODO: Complete this section (MD007)

![Missing alt text](image.png) (MD008)
```

**Command:**
```bash
python markdownlint.py check broken.md
```

**Expected Output:**
```
File: broken.md
Score: 75.0/100 [C]  (3 errors, 2 warnings, 0 infos)

  Issues:
  Line    1  [ERROR]  MD002: First heading is H2, expected H1
  Line    5  [ERROR]  MD001: Heading level skipped: H2 -> H4
  Line    7  [WARN]   MD007: Placeholder text found: 'TODO: Complete this section'
  Line    9  [WARN]   MD008: Image missing alt text: ![](image.png)
  Line    9  [ERROR]  MD015: Unclosed emphasis marker...
```

---

## Example 3: JSON Output for CI Pipelines

**Command:**
```bash
python markdownlint.py check README.md --format json
```

**Expected Output (truncated):**
```json
{
  "tool": "MarkdownLint v1.0.0",
  "timestamp": "2026-03-13 05:00:00",
  "build_protocol_mode": false,
  "summary": {
    "total_files": 1,
    "total_errors": 0,
    "total_warnings": 2,
    "total_infos": 3,
    "overall_score": 94.0,
    "overall_grade": "A"
  },
  "results": [
    {
      "file_path": "README.md",
      "score": 94.0,
      "grade": "A",
      "error_count": 0,
      "warning_count": 2,
      "info_count": 3,
      "issues": [...]
    }
  ]
}
```

---

## Example 4: Build Protocol Compliance Check

**Command:**
```bash
python markdownlint.py check . --build-protocol
```

**Expected Output (short README):**
```
File: README.md
Score: 85.0/100 [B]  (1 errors, 0 warnings, 2 infos)
[BUILD PROTOCOL MODE ENABLED]

  Issues:
  Line  150  [ERROR]  BP001: README too short: 150 lines (minimum 400)
               Suggestion: Expand README to at least 400 lines
```

**Expected Output (compliant README):**
```
File: README.md
Score: 100.0/100 [A]  (0 errors, 0 warnings, 0 infos)
  No issues found - clean!
```

---

## Example 5: CI/CD Gate - Exit Codes

**Fail if any errors:**
```bash
python markdownlint.py check . --exit-on-error
echo "Exit code: $?"  # Linux/Mac
echo "Exit code: $LASTEXITCODE"  # PowerShell
```

**Expected behavior:**
```
# With errors: exit code = 1 (CI fails)
# Without errors: exit code = 0 (CI passes)
```

**Fail if score below threshold:**
```bash
python markdownlint.py check . --threshold 80
# exit 0 if score >= 80
# exit 1 if score < 80
```

---

## Example 6: Auto-Fix Trailing Whitespace

**Input (README.md with trailing spaces):**
```
# Title   
Content    
More content.
```

**Command:**
```bash
python markdownlint.py fix README.md
```

**Expected Output:**
```
README.md: Applied 1 fix(es)
  - MD009: Removed trailing whitespace from 2 lines

Total: 1 fix(es) applied
```

**Verify fix worked:**
```bash
python markdownlint.py check README.md --format summary
# README.md: 100.0/100 [A] (0 errors, 0 warnings, 0 infos)
```

---

## Example 7: Markdown Format Output (for PR Comments)

**Command:**
```bash
python markdownlint.py check README.md --format markdown --output report.md
```

**Expected Output (report.md):**
```markdown
# MarkdownLint v1.0.0 - Markdown Quality Report

**Scan time:** 2026-03-13 05:00:00  
**Files:** 1  
**Overall Score:** 88.0/100 [B]

## README.md

**Score:** 88.0/100 [B]  
**Issues:** 0 errors, 4 warnings, 6 infos

| Line | Severity | Rule | Message |
| ---- | -------- | ---- | ------- |
| 15 | WARNING | MD009 | Trailing whitespace (2 spaces) |
| 42 | INFO | MD018 | Code block missing language specifier |
```

---

## Example 8: Summary Mode for Multiple Files

**Command:**
```bash
python markdownlint.py summary .
```

**Expected Output:**
```
README.md: 92.0/100 [A] (0 errors, 3 warnings, 4 infos)
EXAMPLES.md: 100.0/100 [A] (0 errors, 0 warnings, 0 infos)
CHEAT_SHEET.md: 88.0/100 [B] (0 errors, 2 warnings, 6 infos)
ARCHITECTURE.md: 95.0/100 [A] (0 errors, 1 warnings, 1 infos)
BUILD_REPORT.md: 98.0/100 [A] (0 errors, 1 warnings, 0 infos)
```

---

## Example 9: Disable Specific Rules

**Command:**
```bash
# Disable line-length and bare-URL rules for docs with intentional long lines
python markdownlint.py check . --disable MD010 MD014 MD017
```

**Expected behavior:**
- MD010 (line length) issues suppressed
- MD014 (bare URLs) issues suppressed
- MD017 (raw HTML) issues suppressed
- All other rules still active

---

## Example 10: Python API Usage

```python
from markdownlint import MarkdownLinter
from pathlib import Path

# Lint a single file
linter = MarkdownLinter()
result = linter.lint_file(Path("README.md"))

print(f"Score: {result.score}/100 [{result.grade}]")
print(f"Errors: {result.error_count}")
print(f"Warnings: {result.warning_count}")

for issue in result.issues:
    print(f"  Line {issue.line_number}: [{issue.severity}] {issue.rule_id}: {issue.message}")
```

**Expected Output:**
```
Score: 88.0/100 [B]
Errors: 0
Warnings: 4
  Line 15: [WARNING] MD009: Trailing whitespace (2 spaces)
  Line 42: [INFO] MD018: Code block missing language specifier
```

---

## Example 11: Build Protocol API Usage

```python
from markdownlint import MarkdownLinter
from pathlib import Path
import json

# Build Protocol compliance check
linter = MarkdownLinter(build_protocol=True)
results = linter.lint_directory(Path("."))
report = linter.build_report(results, build_protocol=True)

# Print summary
print(f"Overall: {report.overall_score:.1f}/100 [{report.overall_grade}]")
print(f"Files: {report.total_files}")
print(f"BP Errors: {report.total_errors}")

# Get JSON
data = json.loads(linter.reporter.format_json(report))
for r in data["results"]:
    bp_issues = [i for i in r["issues"] if i["rule_id"].startswith("BP")]
    if bp_issues:
        print(f"\n{r['file_path']}: {len(bp_issues)} BP violations")
        for issue in bp_issues:
            print(f"  {issue['rule_id']}: {issue['message']}")
```

---

## Example 12: Integration with BuildEngine (Phase 6 Gate)

This example shows how MarkdownLint integrates with the BuildEngine as a mandatory Phase 6 documentation quality gate:

```bash
# In BuildEngine Phase 6 validation:
echo "=== Phase 6: Documentation Quality Gate ==="
python markdownlint.py check . --build-protocol --threshold 80 --exit-on-error
if [ $? -eq 0 ]; then
    echo "PASS: Documentation quality gate passed"
else
    echo "FAIL: Documentation quality gate FAILED - fix docs before proceeding"
    exit 1
fi
```

```powershell
# PowerShell version (Windows):
Write-Host "=== Phase 6: Documentation Quality Gate ==="
python markdownlint.py check . --build-protocol --threshold 80 --exit-on-error
if ($LASTEXITCODE -eq 0) {
    Write-Host "PASS: Documentation quality gate passed"
} else {
    Write-Host "FAIL: Documentation quality gate FAILED"
    exit 1
}
```

**Expected Output (passing):**
```
=== Phase 6: Documentation Quality Gate ===
MarkdownLint v1.0.0 - Markdown Quality Report
[BUILD PROTOCOL MODE ENABLED]
...
SUMMARY: 5 file(s) | Score: 91.2/100 [A] | 0 errors, 8 warnings, 12 infos
PASS: Documentation quality gate passed
```

---

*Built by ATLAS (Team Brain) | For Logan Smith / Metaphy LLC | Tool #104 | March 13, 2026*  
*"Quality is not an act, it is a habit!" - ATLAS*
