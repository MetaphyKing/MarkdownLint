# ARCHITECTURE - MarkdownLint v1.0.0
**Phase 3 Output | Build Protocol V1**
**Tool #104 | Builder: ATLAS | Date: 2026-03-13**

---

## 1. OVERVIEW

MarkdownLint is a single-file, zero-dependency Python tool that analyzes Markdown files
for quality, consistency, and Build Protocol compliance. It uses a state-machine parser
to tokenize Markdown structure, applies 19 lint rules + 7 Build Protocol rules, and
produces scored reports with specific, actionable issues.

---

## 2. CORE DESIGN PRINCIPLES

1. **Zero Dependencies** - Pure Python 3.8+ stdlib only (`re`, `pathlib`, `json`, `sys`, `argparse`, `dataclasses`, `statistics`, `datetime`, `typing`)
2. **Line-by-Line Processing** - No whole-file regex (safe on large docs, no catastrophic backtracking)
3. **State Machine Parser** - Tracks document state (in_code_block, in_table, heading_depth)
4. **ASCII-Safe Output** - Windows charmap-safe (lesson from CoverageScope bug #4)
5. **Microsecond Timestamps** - No file name collisions (lesson from CoverageScope bug #1)
6. **Delta Philosophy** - Simple regex patterns first, complexity only when required
7. **Actionable Issues** - Every issue has: rule_id, severity, line_number, message, suggestion

---

## 3. MODULE STRUCTURE

```
markdownlint.py  (single file, ~1100 lines)
│
├── CONSTANTS & CONFIG
│   ├── VERSION = "1.0.0"
│   ├── SEVERITY levels: ERROR, WARNING, INFO
│   ├── Rule definitions (ID, name, description, severity)
│   └── Build Protocol requirements
│
├── DATA CLASSES
│   ├── LintIssue(rule_id, severity, line_number, message, suggestion)
│   ├── DocumentStats(line_count, heading_count, code_block_count, ...)
│   ├── LintResult(file_path, issues, stats, score, grade)
│   └── LintReport(results, summary, timestamp)
│
├── MarkdownParser
│   ├── parse(lines) -> ParsedDocument
│   ├── _tokenize_line(line, state) -> Token
│   └── State machine: in_code_block, in_table, current_heading_depth
│
├── RuleEngine
│   ├── check_all(parsed_doc) -> List[LintIssue]
│   ├── check_md001_heading_increment(doc) -> List[LintIssue]
│   ├── check_md002_first_heading_h1(doc) -> List[LintIssue]
│   ├── check_md003_no_duplicate_h1(doc) -> List[LintIssue]
│   ├── check_md004_code_blocks_closed(doc) -> List[LintIssue]
│   ├── check_md005_table_header_separator(doc) -> List[LintIssue]
│   ├── check_md006_no_empty_sections(doc) -> List[LintIssue]
│   ├── check_md007_no_placeholder_text(doc) -> List[LintIssue]
│   ├── check_md008_image_alt_text(doc) -> List[LintIssue]
│   ├── check_md009_no_trailing_whitespace(doc) -> List[LintIssue]
│   ├── check_md010_line_length(doc) -> List[LintIssue]
│   ├── check_md011_internal_links(doc) -> List[LintIssue]
│   ├── check_md012_consecutive_blank_lines(doc) -> List[LintIssue]
│   ├── check_md013_list_consistency(doc) -> List[LintIssue]
│   ├── check_md014_bare_urls(doc) -> List[LintIssue]
│   ├── check_md015_emphasis_closure(doc) -> List[LintIssue]
│   ├── check_md016_no_tabs(doc) -> List[LintIssue]
│   ├── check_md017_no_html(doc) -> List[LintIssue]
│   ├── check_md018_code_block_language(doc) -> List[LintIssue]
│   └── check_md019_required_sections(doc) -> List[LintIssue]
│
├── BuildProtocolChecker
│   ├── check_all(parsed_doc, file_path) -> List[LintIssue]
│   ├── check_bp001_readme_line_count(doc) -> List[LintIssue]
│   ├── check_bp002_examples_code_blocks(doc) -> List[LintIssue]
│   ├── check_bp003_credits_present(doc) -> List[LintIssue]
│   ├── check_bp004_installation_section(doc) -> List[LintIssue]
│   ├── check_bp005_usage_section(doc) -> List[LintIssue]
│   ├── check_bp006_examples_section(doc) -> List[LintIssue]
│   └── check_bp007_no_todos(doc) -> List[LintIssue]
│
├── Scorer
│   ├── calculate_score(issues, total_lines) -> float (0-100)
│   └── grade(score) -> str (A/B/C/D/F)
│
├── AutoFixer
│   ├── fix(file_path, issues) -> int (fixes applied)
│   ├── fix_md009_trailing_whitespace(lines) -> lines
│   └── fix_md012_consecutive_blank_lines(lines) -> lines
│
├── Reporter
│   ├── format_text(report) -> str
│   ├── format_json(report) -> str
│   └── format_markdown(report) -> str
│
└── CLI (main entry point)
    ├── cmd_check(args) - lint file or directory
    ├── cmd_report(args) - detailed report
    ├── cmd_summary(args) - one-line output
    ├── cmd_fix(args) - auto-fix safe issues
    ├── cmd_list_rules(args) - show all rules
    ├── cmd_demo(args) - built-in demo
    └── cmd_version(args) - show version
```

---

## 4. DATA FLOW

```
Input (file.md or directory/)
        |
        v
[MarkdownParser]
  Read lines -> Tokenize -> ParsedDocument
  (tracks: headings, code_blocks, tables, links, images, blank_lines)
        |
        v
[RuleEngine]  +  [BuildProtocolChecker (if --build-protocol)]
  Apply 19 rules -> List[LintIssue]
        |
        v
[Scorer]
  score = 100 - (errors*5 + warnings*2 + infos*0.5) / max_issues * 100
  grade = A/B/C/D/F
        |
        v
[Reporter]
  Format as text / JSON / markdown
        |
        v
Output (stdout / file) + Exit code (0=ok, 1=errors, 2=usage error)
```

---

## 5. PARSEDDOCUMENT STRUCTURE

```python
@dataclass
class ParsedDocument:
    file_path: Path
    lines: List[str]           # Raw lines (with newlines stripped)
    headings: List[Heading]    # (level, text, line_number)
    code_blocks: List[CodeBlock]  # (start_line, end_line, language, closed)
    tables: List[Table]        # (start_line, has_separator)
    links: List[Link]          # (text, url, is_internal, line_number)
    images: List[Image]        # (alt_text, url, line_number)
    sections: Dict[str, int]   # heading_text_lower -> line_number
    stats: DocumentStats
```

---

## 6. SCORING ALGORITHM

```
base_score = 100
penalty = 0

for each ERROR:   penalty += 5  (capped: max 10 errors = 50 points)
for each WARNING: penalty += 2  (capped: max 15 warnings = 30 points)
for each INFO:    penalty += 0.5 (capped: max 20 infos = 10 points)

score = max(0, base_score - penalty)
grade: A=95+, B=80+, C=70+, D=60+, F=<60
```

Build Protocol mode: Any BP001-BP007 ERROR = maximum 79 (cannot get A or B with BP errors)

---

## 7. CI/CD EXIT CODES

| Exit Code | Meaning |
|-----------|---------|
| 0 | No errors or warnings - clean |
| 1 | Errors found (use with `--exit-on-error`) |
| 2 | Usage error (wrong arguments) |

Default: exits 0 unless `--exit-on-error` flag set.
`--threshold N`: exit 1 if score < N.

---

## 8. CONFIGURATION FILE (.markdownlintrc)

```json
{
  "disabled_rules": ["MD010", "MD014"],
  "max_line_length": 120,
  "required_sections": ["Installation", "Usage", "Examples"],
  "min_readme_lines": 400,
  "min_examples_count": 10,
  "credits_patterns": ["Logan Smith", "Metaphy LLC", "Team Brain"]
}
```

---

## 9. STATE MACHINE STATES

```
NORMAL           -> default state
IN_CODE_BLOCK    -> inside fenced ``` block (skip most rules)
IN_TABLE         -> inside Markdown table
IN_HTML_BLOCK    -> inside raw HTML block
```

Transitions:
- ` ``` ` (fence start) -> IN_CODE_BLOCK
- ` ``` ` (fence end)   -> NORMAL
- Line matching `| ... |` -> IN_TABLE
- Non-table line -> NORMAL (exits table)
- `<div`, `<p`, etc. -> IN_HTML_BLOCK
- Blank line -> NORMAL (exits HTML block)

---

## 10. KNOWN EDGE CASES TO HANDLE

1. **Code block inside code block** - GitHub allows nested ``` using 4-space indent; we warn but don't fail
2. **CRLF line endings** - Normalize to LF before processing (Windows lesson)
3. **UTF-8 BOM** - Strip BOM from first line before processing
4. **Inline code with backticks** - Don't trigger code block rules on single backtick
5. **Escaped characters** - `\*` and `\[` don't trigger emphasis/link rules
6. **YAML front matter** - Lines between opening and closing `---` are skipped
7. **HTML comments** - `<!-- ... -->` are ignored for placeholder text detection
8. **markdownlint-disable comments** - `<!-- markdownlint-disable MD001 -->` inline ignores

---

## 11. INTEGRATION DESIGN

### BuildEngine Integration
```bash
# Phase 6 gate in BuildEngine Phase 6:
python markdownlint.py check . --build-protocol --threshold 80 --exit-on-error
```

### CodeReview Pairing
```bash
# Full quality check (code + docs):
python codereview.py review myproject/
python markdownlint.py check myproject/ --build-protocol
# Together: code quality + documentation quality
```

### CoverageScope Triple Combo
```bash
# Complete quality picture:
python coveragescope.py run tests/ --src src/ --threshold 80  # Which lines run?
python codereview.py review src/                               # How good is the code?
python markdownlint.py check . --build-protocol --threshold 80 # How good are the docs?
```

---

*Phase 3 Complete | ATLAS - Build Protocol V1 | 2026-03-13*
*Quality is not an act, it is a habit!*
