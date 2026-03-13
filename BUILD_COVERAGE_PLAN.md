# BUILD COVERAGE PLAN - MarkdownLint v1.0.0
**Phase 1 Output | Build Protocol V1**
**Tool #104 | Builder: ATLAS | Date: 2026-03-13**

---

## 1. PROJECT OVERVIEW

### Tool Name
MarkdownLint

### Problem Statement
The Team Brain 134-tool arsenal has no Markdown quality checker.
- CodeReview (#102) analyzes Python code quality
- CoverageScope (#103) measures test line coverage
- **MarkdownLint answers: "Is this documentation any good?"**

Every Build Protocol Phase 6 requires:
- README.md (400+ lines, professional)
- EXAMPLES.md (10+ working examples)
- CHEAT_SHEET.txt (quick reference)
- All docs: clear, structured, properly formatted

But nothing verifies these requirements are met. A developer can write a 10-line README
and the build system won't catch it. Documentation debt accumulates silently.

### Solution
Zero-dependency Python Markdown linter using `re` + `pathlib`. Checks structural
completeness, content quality, formatting consistency, and Build Protocol compliance.
Scores A-F, flags specific issues with line numbers, integrates with CI/CD.

---

## 2. SCOPE DEFINITION

### In Scope

**Structural Checks:**
- Heading hierarchy (H1 before H2 before H3, no skips)
- Required sections (for Build Protocol: Installation, Usage, Examples, etc.)
- Minimum line count per file type (README: 400+, EXAMPLES: 10+ examples)
- Code block syntax (fenced ``` blocks are properly closed)
- Table formatting (pipes aligned, header separator row present)

**Content Quality Checks:**
- Broken internal links (links to sections that don't exist)
- Empty sections (heading with no content before next heading)
- Placeholder text detection ("TODO", "FIXME", "TBD", "Insert here")
- Missing alt text on images
- Duplicate headings at same level
- Trailing whitespace in lines
- Line length warnings (> 120 chars in prose)

**Build Protocol Compliance Checks (Special Mode):**
- `--build-protocol` flag activates strict Team Brain standards
- Verifies: README >= 400 lines, EXAMPLES >= 10 code blocks, CHEAT_SHEET present
- Verifies: Credits section present (Logan Smith / Metaphy LLC)
- Verifies: Required headings: Installation, Usage, Examples, Configuration
- Grades: A (95+), B (80+), C (70+), D (60+), F (<60)

**Output Formats:**
- text (human-readable, default)
- JSON (machine-readable, for CI)
- markdown (report as Markdown doc)

### Out of Scope
- HTML rendering of Markdown
- Spell checking (separate domain)
- Grammar checking (requires NLP)
- Link checking to external URLs (network dependency)
- YAML front matter validation

### CLI Commands (8 planned)
1. `check <file.md>` - Lint a single Markdown file
2. `check <directory>` - Lint all Markdown files in directory
3. `report` - Detailed report with all issues
4. `summary` - One-line summary: "README.md: 87/100 [B] (3 errors, 5 warnings)"
5. `check --build-protocol` - Strict Build Protocol compliance mode
6. `fix` - Auto-fix safe issues (trailing whitespace, double blank lines)
7. `list-rules` - Show all rules with descriptions
8. `demo` - Demo on built-in sample documents

---

## 3. INTEGRATION POINTS

### Tools That MarkdownLint Consumes
- None required (zero dependencies philosophy)
- Optional: SynapseLink (for `--synapse` flag notifications)

### Tools That Will Use MarkdownLint
| Tool | How |
|------|-----|
| BuildEngine | Phase 6 gate: `markdownlint check README.md --build-protocol --threshold 90` |
| CodeReview | Natural pairing: code quality + doc quality = complete project score |
| CoverageScope | Triple combo: coverage + performance + docs = full quality picture |
| BugHuntEngine | "Are the bug fix docs complete?" documentation compliance |
| PatchNotes | Verify patch note quality before publishing |
| SynapseLink | Post doc quality reports to Team Brain |

### Build Protocol Integration
The most important integration: Automated Phase 6 verification.
```
markdownlint check . --build-protocol --exit-on-fail
```
This single command verifies ALL Phase 6 documentation requirements:
- README >= 400 lines
- EXAMPLES >= 10 examples
- Credits present
- Required sections present
- No placeholder text

---

## 4. LINT RULES (19 Rules)

| ID | Rule | Severity |
|----|------|----------|
| MD001 | Heading levels must increment by one (no skips) | ERROR |
| MD002 | First heading must be H1 | ERROR |
| MD003 | No duplicate H1 headings | ERROR |
| MD004 | Code blocks must be properly closed | ERROR |
| MD005 | Tables must have header separator row | ERROR |
| MD006 | No empty sections (heading with no content) | WARNING |
| MD007 | No placeholder text (TODO/FIXME/TBD) | WARNING |
| MD008 | Images must have alt text | WARNING |
| MD009 | No trailing whitespace | WARNING |
| MD010 | Line length <= 120 characters (prose only) | INFO |
| MD011 | Internal links must resolve to headings | WARNING |
| MD012 | No more than 2 consecutive blank lines | WARNING |
| MD013 | Lists must be consistent (all `- ` or all `* `) | INFO |
| MD014 | No bare URLs (use [text](url) format) | INFO |
| MD015 | Emphasis must close properly (*text* not *text) | ERROR |
| MD016 | No tabs (use spaces) | WARNING |
| MD017 | No HTML in Markdown (unless intentional) | INFO |
| MD018 | Fenced code blocks should specify language | INFO |
| MD019 | Required sections present (configurable list) | WARNING |

**Build Protocol Rules (--build-protocol flag):**
| ID | Rule | Severity |
|----|------|----------|
| BP001 | README must be >= 400 lines | ERROR |
| BP002 | EXAMPLES must have >= 10 code blocks | ERROR |
| BP003 | Credits section must mention Logan Smith or Metaphy LLC | WARNING |
| BP004 | README must have Installation section | ERROR |
| BP005 | README must have Usage section | ERROR |
| BP006 | README must have Examples section | ERROR |
| BP007 | No TODO/FIXME/TBD in any documentation file | ERROR |

---

## 5. RISK ASSESSMENT

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| Complex Markdown edge cases (nested code, escape chars) | HIGH | MEDIUM | Comprehensive test suite with edge cases |
| False positives on valid content | MEDIUM | HIGH | Allow per-line `<!-- markdownlint-disable MD001 -->` ignores |
| Windows encoding (UTF-8 BOM, CRLF) | MEDIUM | MEDIUM | Handle BOM, normalize line endings (lesson from CoverageScope) |
| Performance on large docs (1000+ lines) | LOW | LOW | Process line-by-line, no whole-file regex on multi-MB files |
| Regex complexity causing catastrophic backtracking | LOW | HIGH | Test all regexes with long inputs, use simple patterns |

---

## 6. ARCHITECTURE PREVIEW

### Core Components
1. **RuleEngine** - Applies 19 lint rules to parsed document
2. **MarkdownParser** - Tokenizes Markdown into structural elements
3. **BuildProtocolChecker** - Specialized checks for Team Brain standards
4. **IssueSorter** - Groups issues by severity, sorts by line number
5. **Reporter** - text/JSON/markdown formatters
6. **AutoFixer** - Safe auto-fixes (whitespace, blank lines)
7. **CLI** - argparse command dispatcher

### Key Design Decisions
- Line-by-line processing (not regex over whole file = safe on large docs)
- State machine parser (tracks: in_code_block, in_table, heading_depth)
- Issue objects with: rule_id, severity, line_number, message, suggestion
- Configurable via `.markdownlintrc` JSON (custom rules, ignore patterns)
- ASCII-safe output (CoverageScope lesson)
- Microsecond timestamps (CoverageScope lesson)

---

## 7. PHASE QUALITY SCORES TARGET

| Phase | Target |
|-------|--------|
| Phase 1: Coverage Plan | 100% |
| Phase 2: Tool Audit | 100% |
| Phase 3: Architecture | 100% |
| Phase 4: Implementation | 100% |
| Phase 5: Testing | 100% |
| Phase 6: Documentation | 100% |
| Phase 7: Quality Gates | 6/6 |
| Phase 8: Build Report | 100% |
| Phase 9: Deployment | 100% |

---

## 8. ESTIMATED METRICS

| Metric | Estimate |
|--------|----------|
| LOC (markdownlint.py) | 1,000-1,300 |
| LOC (test_markdownlint.py) | 800-1,000 |
| Unit tests | 20+ |
| Integration tests | 8+ |
| Total tests | 30+ |
| README lines | 500+ |
| EXAMPLES count | 12+ |

---

*Phase 1 Complete | ATLAS - Build Protocol V1 | 2026-03-13*
*Quality is not an act, it is a habit!*
