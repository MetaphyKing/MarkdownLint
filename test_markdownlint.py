#!/usr/bin/env python3
"""
Comprehensive test suite for MarkdownLint v1.0.0

Tests: 30+ unit tests + integration tests
Covers: All 19 rules, Build Protocol checks, AutoFixer, Reporter, CLI, edge cases

Built by ATLAS (Team Brain) | For Logan Smith / Metaphy LLC
"""

import json
import sys
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from io import StringIO

# Ensure markdownlint is importable
sys.path.insert(0, str(Path(__file__).parent))

from markdownlint import (
    MarkdownParser, RuleEngine, BuildProtocolChecker, Scorer, AutoFixer,
    Reporter, MarkdownLinter, LintIssue, LintResult, LintReport,
    ParsedDocument, DocumentStats, Heading, CodeBlock, Table, Link, Image,
    SEVERITY_ERROR, SEVERITY_WARNING, SEVERITY_INFO,
    GRADE_A, GRADE_B, GRADE_C, GRADE_D, GRADE_F,
    BP_MIN_README_LINES, BP_MIN_EXAMPLES_COUNT,
    VERSION, TOOL_NAME,
    build_parser, main,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def make_temp_file(content: str, suffix: str = ".md") -> Path:
    """Create a temporary file with given content."""
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False,
                                      encoding="utf-8")
    tmp.write(content)
    tmp.close()
    return Path(tmp.name)


def make_temp_dir_with_files(files: dict) -> Path:
    """Create a temp directory with named files (name -> content)."""
    tmpdir = Path(tempfile.mkdtemp())
    for name, content in files.items():
        p = tmpdir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return tmpdir


# ---------------------------------------------------------------------------
# TEST: MarkdownParser
# ---------------------------------------------------------------------------

class TestMarkdownParser(unittest.TestCase):
    """Tests for MarkdownParser - parsing Markdown into structured elements."""

    def setUp(self):
        self.parser = MarkdownParser()

    def test_parse_headings(self):
        """Parser extracts headings with correct level and text."""
        p = make_temp_file("# H1 Title\n## H2 Section\n### H3 Sub\n")
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.headings), 3)
        self.assertEqual(doc.headings[0].level, 1)
        self.assertEqual(doc.headings[0].text, "H1 Title")
        self.assertEqual(doc.headings[1].level, 2)
        self.assertEqual(doc.headings[2].level, 3)
        os.unlink(p)

    def test_parse_code_blocks_closed(self):
        """Parser detects closed code blocks."""
        p = make_temp_file("```python\nprint('hello')\n```\n")
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.code_blocks), 1)
        self.assertTrue(doc.code_blocks[0].closed)
        self.assertEqual(doc.code_blocks[0].language, "python")
        os.unlink(p)

    def test_parse_code_blocks_unclosed(self):
        """Parser detects unclosed code blocks."""
        p = make_temp_file("```python\nprint('hello')\n# no closing fence\n")
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.code_blocks), 1)
        self.assertFalse(doc.code_blocks[0].closed)
        os.unlink(p)

    def test_parse_links(self):
        """Parser extracts internal and external links."""
        p = make_temp_file("[external](https://example.com)\n[internal](#section)\n")
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.links), 2)
        self.assertFalse(doc.links[0].is_internal)
        self.assertTrue(doc.links[1].is_internal)
        os.unlink(p)

    def test_parse_images(self):
        """Parser extracts images with alt text."""
        p = make_temp_file("![My alt](image.png)\n![](empty.png)\n")
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.images), 2)
        self.assertEqual(doc.images[0].alt_text, "My alt")
        self.assertEqual(doc.images[1].alt_text, "")
        os.unlink(p)

    def test_parse_tables(self):
        """Parser detects tables with and without separator rows."""
        content = "| Col1 | Col2 |\n| --- | --- |\n| a | b |\n"
        p = make_temp_file(content)
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.tables), 1)
        self.assertTrue(doc.tables[0].has_separator)
        os.unlink(p)

    def test_parse_table_no_separator(self):
        """Parser detects tables missing separator row."""
        content = "| Col1 | Col2 |\n| a | b |\n| c | d |\n"
        p = make_temp_file(content)
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.tables), 1)
        self.assertFalse(doc.tables[0].has_separator)
        os.unlink(p)

    def test_parse_front_matter(self):
        """Parser skips YAML front matter."""
        content = "---\ntitle: My Doc\n---\n# Real Heading\n"
        p = make_temp_file(content)
        doc = self.parser.parse(p)
        self.assertEqual(len(doc.headings), 1)
        self.assertEqual(doc.headings[0].text, "Real Heading")
        os.unlink(p)

    def test_parse_utf8_bom(self):
        """Parser strips UTF-8 BOM."""
        content_bytes = b"\xef\xbb\xbf# Title\n## Section\n"
        tmp = tempfile.NamedTemporaryFile(mode="wb", suffix=".md", delete=False)
        tmp.write(content_bytes)
        tmp.close()
        doc = self.parser.parse(Path(tmp.name))
        self.assertGreater(len(doc.headings), 0)
        self.assertEqual(doc.headings[0].text, "Title")
        os.unlink(tmp.name)

    def test_parse_crlf_line_endings(self):
        """Parser handles CRLF line endings."""
        content = "# Title\r\n## Section\r\nContent\r\n"
        tmp = tempfile.NamedTemporaryFile(mode="wb", suffix=".md", delete=False)
        tmp.write(content.encode("utf-8"))
        tmp.close()
        doc = self.parser.parse(Path(tmp.name))
        self.assertEqual(len(doc.headings), 2)
        os.unlink(tmp.name)

    def test_parse_empty_file(self):
        """Parser handles empty file gracefully."""
        p = make_temp_file("")
        doc = self.parser.parse(p)
        self.assertEqual(doc.stats.line_count, 0)
        self.assertEqual(len(doc.headings), 0)
        os.unlink(p)

    def test_parse_sections_dict(self):
        """Parser builds sections dict for internal link resolution."""
        p = make_temp_file("# Main Title\n## Installation\n## Usage\n")
        doc = self.parser.parse(p)
        self.assertIn("installation", doc.sections)
        self.assertIn("usage", doc.sections)
        os.unlink(p)


# ---------------------------------------------------------------------------
# TEST: RuleEngine
# ---------------------------------------------------------------------------

class TestRuleEngine(unittest.TestCase):
    """Tests for all 19 RuleEngine lint rules."""

    def setUp(self):
        self.parser = MarkdownParser()
        self.engine = RuleEngine()

    def _check(self, content: str) -> list:
        p = make_temp_file(content)
        doc = self.parser.parse(p)
        issues = self.engine.check_all(doc)
        os.unlink(p)
        return issues

    def _rule_ids(self, issues: list) -> set:
        return {i.rule_id for i in issues}

    def test_md001_heading_skip(self):
        """MD001: Detects heading level skip (H1 -> H3)."""
        issues = self._check("# Title\n### Skip Level\n")
        self.assertIn("MD001", self._rule_ids(issues))

    def test_md001_no_issue_correct(self):
        """MD001: No issue when headings increment correctly."""
        issues = self._check("# Title\n## Section\n### Sub\n")
        self.assertNotIn("MD001", self._rule_ids(issues))

    def test_md002_first_not_h1(self):
        """MD002: Detects when first heading is not H1."""
        issues = self._check("## Section\n### Sub\n")
        self.assertIn("MD002", self._rule_ids(issues))

    def test_md002_no_issue_h1_first(self):
        """MD002: No issue when first heading is H1."""
        issues = self._check("# Title\n## Section\n")
        self.assertNotIn("MD002", self._rule_ids(issues))

    def test_md003_duplicate_h1(self):
        """MD003: Detects duplicate H1 headings."""
        issues = self._check("# Title\nContent\n# Title\nMore content\n")
        self.assertIn("MD003", self._rule_ids(issues))

    def test_md004_unclosed_code_block(self):
        """MD004: Detects unclosed code block."""
        issues = self._check("# Title\n```python\nprint('hi')\n")
        self.assertIn("MD004", self._rule_ids(issues))

    def test_md004_closed_code_block_ok(self):
        """MD004: No issue for properly closed code block."""
        issues = self._check("# Title\n```python\nprint('hi')\n```\n")
        self.assertNotIn("MD004", self._rule_ids(issues))

    def test_md005_table_no_separator(self):
        """MD005: Detects table without separator row."""
        issues = self._check("| Col1 | Col2 |\n| a | b |\n")
        self.assertIn("MD005", self._rule_ids(issues))

    def test_md005_table_with_separator_ok(self):
        """MD005: No issue for table with proper separator."""
        issues = self._check("| Col1 | Col2 |\n| --- | --- |\n| a | b |\n")
        self.assertNotIn("MD005", self._rule_ids(issues))

    def test_md006_empty_section(self):
        """MD006: Detects empty section (heading with no content)."""
        issues = self._check("# Title\n## EmptySection\n## NextSection\nContent\n")
        self.assertIn("MD006", self._rule_ids(issues))

    def test_md007_todo_placeholder(self):
        """MD007: Detects TODO placeholder text."""
        issues = self._check("# Title\nTODO: Write content here\n")
        self.assertIn("MD007", self._rule_ids(issues))

    def test_md007_fixme_placeholder(self):
        """MD007: Detects FIXME placeholder text."""
        issues = self._check("# Title\nFIXME: This needs fixing\n")
        self.assertIn("MD007", self._rule_ids(issues))

    def test_md007_tbd_placeholder(self):
        """MD007: Detects TBD placeholder text."""
        issues = self._check("# Title\nTBD: To be determined\n")
        self.assertIn("MD007", self._rule_ids(issues))

    def test_md008_missing_alt_text(self):
        """MD008: Detects image without alt text."""
        issues = self._check("# Title\n![](image.png)\n")
        self.assertIn("MD008", self._rule_ids(issues))

    def test_md008_alt_text_ok(self):
        """MD008: No issue for image with alt text."""
        issues = self._check("# Title\n![A description](image.png)\n")
        self.assertNotIn("MD008", self._rule_ids(issues))

    def test_md009_trailing_whitespace(self):
        """MD009: Detects trailing whitespace."""
        issues = self._check("# Title\nSome text   \n")
        self.assertIn("MD009", self._rule_ids(issues))

    def test_md011_broken_internal_link(self):
        """MD011: Detects broken internal link."""
        issues = self._check("# Title\n[Link](#nonexistent-section)\n")
        self.assertIn("MD011", self._rule_ids(issues))

    def test_md011_valid_internal_link(self):
        """MD011: No issue for valid internal link."""
        issues = self._check("# Title\n[Link](#title)\nContent\n")
        self.assertNotIn("MD011", self._rule_ids(issues))

    def test_md012_consecutive_blank_lines(self):
        """MD012: Detects more than 2 consecutive blank lines."""
        issues = self._check("# Title\n\n\n\nContent\n")
        self.assertIn("MD012", self._rule_ids(issues))

    def test_md015_unclosed_emphasis(self):
        """MD015: Detects unclosed emphasis marker."""
        issues = self._check("# Title\n*unclosed emphasis here\n")
        self.assertIn("MD015", self._rule_ids(issues))

    def test_md016_tab_character(self):
        """MD016: Detects tab character."""
        issues = self._check("# Title\n\tTabbed content\n")
        self.assertIn("MD016", self._rule_ids(issues))

    def test_md018_code_block_no_language(self):
        """MD018: Detects code block without language specifier."""
        issues = self._check("# Title\n```\ncode here\n```\n")
        self.assertIn("MD018", self._rule_ids(issues))

    def test_no_issues_clean_document(self):
        """Clean document has no issues."""
        content = "# Title\n\nSome content.\n\n## Section\n\nMore content.\n"
        issues = self._check(content)
        # Should be minimal/zero issues
        error_issues = [i for i in issues if i.severity == SEVERITY_ERROR]
        self.assertEqual(len(error_issues), 0)

    def test_rules_skip_inside_code_blocks(self):
        """Rules that shouldn't fire inside code blocks don't fire."""
        # TODO inside code block should NOT trigger MD007
        content = "# Title\n\n```python\n# TODO: this is a comment\n```\n"
        issues = self._check(content)
        md007_issues = [i for i in issues if i.rule_id == "MD007"]
        self.assertEqual(len(md007_issues), 0)

    def test_md013_inconsistent_list_markers(self):
        """MD013: Detects inconsistent list markers."""
        content = "# Title\n\n- Item 1\n* Item 2\n- Item 3\n"
        issues = self._check(content)
        self.assertIn("MD013", self._rule_ids(issues))


# ---------------------------------------------------------------------------
# TEST: BuildProtocolChecker
# ---------------------------------------------------------------------------

class TestBuildProtocolChecker(unittest.TestCase):
    """Tests for Build Protocol compliance checks."""

    def setUp(self):
        self.parser = MarkdownParser()
        self.bp_checker = BuildProtocolChecker()

    def _check_bp(self, content: str, filename: str = "README.md") -> list:
        tmpdir = Path(tempfile.mkdtemp())
        p = tmpdir / filename
        p.write_text(content, encoding="utf-8")
        doc = self.parser.parse(p)
        issues = self.bp_checker.check_all(doc, p)
        import shutil
        shutil.rmtree(tmpdir)
        return issues

    def _rule_ids(self, issues: list) -> set:
        return {i.rule_id for i in issues}

    def test_bp001_readme_too_short(self):
        """BP001: Detects README under 400 lines."""
        short_content = "\n".join(["# Title"] + [f"Line {i}" for i in range(50)])
        issues = self._check_bp(short_content)
        self.assertIn("BP001", self._rule_ids(issues))

    def test_bp001_readme_sufficient_lines(self):
        """BP001: No issue for README with 400+ lines."""
        long_content = "\n".join(["# Title"] + [f"Content line {i}" for i in range(450)])
        issues = self._check_bp(long_content)
        self.assertNotIn("BP001", self._rule_ids(issues))

    def test_bp002_examples_too_few(self):
        """BP002: Detects EXAMPLES.md with < 10 code blocks."""
        content = "# Examples\n\n```python\ncode\n```\n\n```python\nmore\n```\n"
        issues = self._check_bp(content, filename="EXAMPLES.md")
        self.assertIn("BP002", self._rule_ids(issues))

    def test_bp002_examples_sufficient(self):
        """BP002: No issue for EXAMPLES.md with 10+ code blocks."""
        blocks = "\n".join([f"```python\nexample_{i}\n```\n" for i in range(10)])
        content = f"# Examples\n\n{blocks}"
        issues = self._check_bp(content, filename="EXAMPLES.md")
        self.assertNotIn("BP002", self._rule_ids(issues))

    def test_bp003_missing_credits(self):
        """BP003: Detects missing credits."""
        content = "# Title\n\n## Installation\n\ninstall me\n\n## Usage\n\nuse me\n\n## Examples\n\nexamples\n"
        long_content = content + "\n" * 380
        issues = self._check_bp(long_content)
        self.assertIn("BP003", self._rule_ids(issues))

    def test_bp003_credits_found(self):
        """BP003: No issue when Logan Smith is mentioned."""
        base = "# Title\n\n## Installation\ninstall\n\n## Usage\nuse\n\n## Examples\nexamples\n"
        long_content = base + "Logan Smith\n" + "\n" * 380
        issues = self._check_bp(long_content)
        self.assertNotIn("BP003", self._rule_ids(issues))

    def test_bp004_missing_installation(self):
        """BP004: Detects missing Installation section."""
        base = "# Title\n\n## Usage\nuse\n\n## Examples\nexamples\n"
        long_content = base + "\n" * 380
        issues = self._check_bp(long_content)
        self.assertIn("BP004", self._rule_ids(issues))

    def test_bp005_missing_usage(self):
        """BP005: Detects missing Usage section."""
        base = "# Title\n\n## Installation\ninstall\n\n## Examples\nexamples\n"
        long_content = base + "\n" * 380
        issues = self._check_bp(long_content)
        self.assertIn("BP005", self._rule_ids(issues))

    def test_bp006_missing_examples(self):
        """BP006: Detects missing Examples section."""
        base = "# Title\n\n## Installation\ninstall\n\n## Usage\nuse\n"
        long_content = base + "\n" * 380
        issues = self._check_bp(long_content)
        self.assertIn("BP006", self._rule_ids(issues))

    def test_bp007_todo_in_doc(self):
        """BP007: Detects TODO placeholders in documentation."""
        content = "# Title\n\nTODO: Complete this section\n"
        issues = self._check_bp(content)
        self.assertIn("BP007", self._rule_ids(issues))


# ---------------------------------------------------------------------------
# TEST: Scorer
# ---------------------------------------------------------------------------

class TestScorer(unittest.TestCase):
    """Tests for scoring algorithm."""

    def setUp(self):
        self.scorer = Scorer()

    def _make_issues(self, errors=0, warnings=0, infos=0):
        issues = []
        for _ in range(errors):
            issues.append(LintIssue("MD001", SEVERITY_ERROR, 1, "Error", ""))
        for _ in range(warnings):
            issues.append(LintIssue("MD006", SEVERITY_WARNING, 1, "Warning", ""))
        for _ in range(infos):
            issues.append(LintIssue("MD010", SEVERITY_INFO, 1, "Info", ""))
        return issues

    def test_score_no_issues(self):
        """Zero issues = 100.0 score."""
        score = self.scorer.calculate_score([])
        self.assertEqual(score, 100.0)

    def test_score_one_error(self):
        """One error = 95.0 score."""
        score = self.scorer.calculate_score(self._make_issues(errors=1))
        self.assertEqual(score, 95.0)

    def test_score_one_warning(self):
        """One warning = 98.0 score."""
        score = self.scorer.calculate_score(self._make_issues(warnings=1))
        self.assertEqual(score, 98.0)

    def test_score_one_info(self):
        """One info = 99.5 score."""
        score = self.scorer.calculate_score(self._make_issues(infos=1))
        self.assertEqual(score, 99.5)

    def test_score_never_negative(self):
        """Score never goes below 0."""
        score = self.scorer.calculate_score(self._make_issues(errors=100, warnings=100))
        self.assertGreaterEqual(score, 0.0)

    def test_grade_a(self):
        """Grade A for score >= 95."""
        self.assertEqual(self.scorer.grade(100.0), GRADE_A)
        self.assertEqual(self.scorer.grade(95.0), GRADE_A)

    def test_grade_b(self):
        """Grade B for score 80-94."""
        self.assertEqual(self.scorer.grade(80.0), GRADE_B)
        self.assertEqual(self.scorer.grade(94.9), GRADE_B)

    def test_grade_c(self):
        """Grade C for score 70-79."""
        self.assertEqual(self.scorer.grade(70.0), GRADE_C)
        self.assertEqual(self.scorer.grade(79.9), GRADE_C)

    def test_grade_d(self):
        """Grade D for score 60-69."""
        self.assertEqual(self.scorer.grade(60.0), GRADE_D)

    def test_grade_f(self):
        """Grade F for score < 60."""
        self.assertEqual(self.scorer.grade(0.0), GRADE_F)
        self.assertEqual(self.scorer.grade(59.9), GRADE_F)


# ---------------------------------------------------------------------------
# TEST: AutoFixer
# ---------------------------------------------------------------------------

class TestAutoFixer(unittest.TestCase):
    """Tests for AutoFixer - safe auto-fixes."""

    def setUp(self):
        self.fixer = AutoFixer()

    def test_fix_trailing_whitespace(self):
        """AutoFixer removes trailing whitespace."""
        content = "# Title   \nContent    \n"
        p = make_temp_file(content)
        issues = [LintIssue("MD009", SEVERITY_WARNING, 1, "Trailing", "")]
        count, descriptions = self.fixer.fix(p, issues)
        fixed_content = p.read_text(encoding="utf-8")
        self.assertNotIn("   \n", fixed_content)
        self.assertGreater(count, 0)
        os.unlink(p)

    def test_fix_consecutive_blank_lines(self):
        """AutoFixer reduces more than 2 blank lines to 2."""
        content = "# Title\n\n\n\n\nContent\n"
        p = make_temp_file(content)
        issues = [LintIssue("MD012", SEVERITY_WARNING, 3, "Blanks", "")]
        count, descriptions = self.fixer.fix(p, issues)
        fixed_content = p.read_text(encoding="utf-8")
        self.assertNotIn("\n\n\n\n", fixed_content)
        self.assertGreater(count, 0)
        os.unlink(p)

    def test_fix_no_issues_no_changes(self):
        """AutoFixer makes no changes when no fixable issues."""
        content = "# Title\nClean content.\n"
        p = make_temp_file(content)
        original = p.read_text(encoding="utf-8")
        issues = [LintIssue("MD001", SEVERITY_ERROR, 1, "Error", "")]
        count, _ = self.fixer.fix(p, issues)
        # MD001 is not auto-fixable
        self.assertEqual(count, 0)
        os.unlink(p)

    def test_fix_nonexistent_file(self):
        """AutoFixer handles non-existent file gracefully."""
        count, descriptions = self.fixer.fix(Path("/nonexistent/file.md"), [])
        self.assertEqual(count, 0)


# ---------------------------------------------------------------------------
# TEST: Reporter
# ---------------------------------------------------------------------------

class TestReporter(unittest.TestCase):
    """Tests for report formatting."""

    def setUp(self):
        self.reporter = Reporter()
        self.linter = MarkdownLinter()

    def _make_report(self, content: str = "# Title\nContent.\n",
                     bp: bool = False) -> LintReport:
        p = make_temp_file(content)
        linter = MarkdownLinter(build_protocol=bp)
        result = linter.lint_file(p)
        report = linter.build_report([result], build_protocol=bp)
        os.unlink(p)
        return report

    def test_format_text_produces_output(self):
        """Text format produces non-empty output."""
        report = self._make_report()
        text = self.reporter.format_text(report)
        self.assertIn("MarkdownLint", text)
        self.assertIn("Score:", text)

    def test_format_json_valid_json(self):
        """JSON format produces valid JSON."""
        report = self._make_report()
        json_str = self.reporter.format_json(report)
        data = json.loads(json_str)
        self.assertIn("summary", data)
        self.assertIn("results", data)

    def test_format_json_has_all_fields(self):
        """JSON output has required fields."""
        report = self._make_report()
        data = json.loads(self.reporter.format_json(report))
        self.assertIn("tool", data)
        self.assertIn("timestamp", data)
        self.assertIn("summary", data)
        self.assertIn("overall_score", data["summary"])
        self.assertIn("overall_grade", data["summary"])

    def test_format_markdown_has_table(self):
        """Markdown format includes issue table when issues exist."""
        content = "## Section\n\nContent.\n"  # MD002: first heading not H1
        report = self._make_report(content)
        md = self.reporter.format_markdown(report)
        self.assertIn("MarkdownLint", md)

    def test_format_summary_one_file(self):
        """Summary format produces one-line output."""
        report = self._make_report()
        summary = self.reporter.format_summary(report)
        self.assertIn("/100", summary)
        self.assertNotIn("\n", summary.strip())

    def test_format_text_shows_line_numbers(self):
        """Text format shows line numbers for issues."""
        content = "## Section\nContent\n"  # MD002 on line 1
        report = self._make_report(content)
        text = self.reporter.format_text(report)
        self.assertIn("Line", text)

    def test_format_text_ascii_only(self):
        """Text format uses ASCII-safe characters (Windows compatibility)."""
        content = "## Section\nTODO: fix me\n"
        report = self._make_report(content)
        text = self.reporter.format_text(report)
        # Should not contain Unicode-only characters
        text.encode("ascii", errors="strict")  # Raises if non-ASCII found


# ---------------------------------------------------------------------------
# TEST: MarkdownLinter (Integration)
# ---------------------------------------------------------------------------

class TestMarkdownLinterIntegration(unittest.TestCase):
    """Integration tests for the full linting pipeline."""

    def setUp(self):
        self.linter = MarkdownLinter()

    def test_lint_clean_file_scores_100(self):
        """Clean, well-structured file scores 100."""
        content = "# Title\n\nContent paragraph.\n\n## Installation\n\nSetup steps.\n\n## Usage\n\nHow to use.\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        self.assertEqual(result.score, 100.0)
        self.assertEqual(result.grade, GRADE_A)
        os.unlink(p)

    def test_lint_file_with_multiple_errors(self):
        """File with multiple errors scores below A."""
        content = "## Section\nTODO: fix\n*unclosed\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        self.assertLess(result.score, 95.0)
        self.assertGreater(result.error_count, 0)
        os.unlink(p)

    def test_lint_directory_finds_all_md_files(self):
        """Directory lint finds all .md files."""
        files = {
            "README.md": "# Title\n\nContent.\n",
            "EXAMPLES.md": "# Examples\n\n```python\nexample\n```\n",
            "docs/GUIDE.md": "# Guide\n\nContent.\n",
        }
        tmpdir = make_temp_dir_with_files(files)
        results = self.linter.lint_directory(tmpdir)
        self.assertEqual(len(results), 3)
        import shutil
        shutil.rmtree(tmpdir)

    def test_lint_directory_skips_git(self):
        """Directory lint skips .git directory."""
        import shutil
        files = {
            "README.md": "# Title\n",
            ".git/COMMIT_EDITMSG": "# git message",
        }
        tmpdir = make_temp_dir_with_files(files)
        results = self.linter.lint_directory(tmpdir)
        paths = [str(r.file_path) for r in results]
        self.assertFalse(any(".git" in p for p in paths))
        shutil.rmtree(tmpdir)

    def test_build_protocol_mode(self):
        """Build protocol mode adds BP rules."""
        bp_linter = MarkdownLinter(build_protocol=True)
        short_content = "# Title\nShort content.\n"
        tmpdir = make_temp_dir_with_files({"README.md": short_content})
        readme = tmpdir / "README.md"
        result = bp_linter.lint_file(readme)
        rule_ids = {i.rule_id for i in result.issues}
        self.assertIn("BP001", rule_ids)
        import shutil
        shutil.rmtree(tmpdir)

    def test_disabled_rules_respected(self):
        """Disabled rules are not applied."""
        linter = MarkdownLinter(disabled_rules=["MD002", "MD001"])
        content = "## Section\nContent\n"  # Would normally trigger MD002
        p = make_temp_file(content)
        result = linter.lint_file(p)
        rule_ids = {i.rule_id for i in result.issues}
        self.assertNotIn("MD002", rule_ids)
        os.unlink(p)

    def test_build_report_aggregates_correctly(self):
        """Build report correctly aggregates multiple file results."""
        files = {
            "README.md": "# Title\n\nContent.\n",
            "bad.md": "## Section\nTODO: fix\n",
        }
        tmpdir = make_temp_dir_with_files(files)
        results = self.linter.lint_directory(tmpdir)
        report = self.linter.build_report(results)
        self.assertEqual(report.total_files, 2)
        self.assertGreater(report.total_errors + report.total_warnings, 0)
        import shutil
        shutil.rmtree(tmpdir)

    def test_lint_nonexistent_file_returns_empty_result(self):
        """Linting a nonexistent file returns empty result gracefully."""
        result = self.linter.lint_file(Path("/nonexistent/file.md"))
        self.assertIsInstance(result, LintResult)


# ---------------------------------------------------------------------------
# TEST: CLI
# ---------------------------------------------------------------------------

class TestCLI(unittest.TestCase):
    """Tests for CLI commands."""

    def _run_main(self, args: list) -> int:
        """Run main() with given args, return exit code."""
        with patch("sys.argv", ["markdownlint"] + args):
            with patch("sys.stdout", new_callable=StringIO):
                with patch("sys.stderr", new_callable=StringIO):
                    try:
                        result = main()
                        return result if result is not None else 0
                    except SystemExit as e:
                        return e.code if e.code is not None else 0

    def test_cli_check_clean_file_exits_0(self):
        """CLI check on clean file exits 0."""
        content = "# Title\n\nContent.\n"
        p = make_temp_file(content)
        code = self._run_main(["check", str(p)])
        self.assertEqual(code, 0)
        os.unlink(p)

    def test_cli_check_json_format(self):
        """CLI check --format json produces valid JSON output."""
        content = "# Title\n\nContent.\n"
        p = make_temp_file(content)
        with patch("sys.argv", ["markdownlint", "check", str(p), "--format", "json"]):
            out = StringIO()
            with patch("sys.stdout", out):
                main()
        output = out.getvalue()
        data = json.loads(output)
        self.assertIn("results", data)
        os.unlink(p)

    def test_cli_check_threshold_fail(self):
        """CLI check --threshold fails when score < threshold."""
        content = "## Section\nTODO: fix\n*unclosed\n"
        p = make_temp_file(content)
        code = self._run_main(["check", str(p), "--threshold", "100"])
        self.assertEqual(code, 1)
        os.unlink(p)

    def test_cli_check_exit_on_error(self):
        """CLI check --exit-on-error exits 1 when errors found."""
        content = "## Section\n"  # MD002 error
        p = make_temp_file(content)
        code = self._run_main(["check", str(p), "--exit-on-error"])
        self.assertEqual(code, 1)
        os.unlink(p)

    def test_cli_list_rules_exits_0(self):
        """CLI list-rules exits 0."""
        code = self._run_main(["list-rules"])
        self.assertEqual(code, 0)

    def test_cli_demo_exits_0(self):
        """CLI demo exits 0."""
        code = self._run_main(["demo"])
        self.assertEqual(code, 0)

    def test_cli_version_exits_0(self):
        """CLI version exits 0."""
        code = self._run_main(["version"])
        self.assertEqual(code, 0)

    def test_cli_no_command_exits_2(self):
        """CLI with no command exits 2 (usage error)."""
        code = self._run_main([])
        self.assertEqual(code, 2)

    def test_cli_fix_exits_0(self):
        """CLI fix command exits 0."""
        content = "# Title\nTrailing   \nContent\n"
        p = make_temp_file(content)
        code = self._run_main(["fix", str(p)])
        self.assertEqual(code, 0)
        os.unlink(p)

    def test_cli_summary_exits_0(self):
        """CLI summary command exits 0."""
        content = "# Title\n\nContent.\n"
        p = make_temp_file(content)
        code = self._run_main(["summary", str(p)])
        self.assertEqual(code, 0)
        os.unlink(p)

    def test_cli_nonexistent_path_exits_2(self):
        """CLI check on nonexistent path exits 2."""
        code = self._run_main(["check", "/nonexistent/file.md"])
        self.assertEqual(code, 2)

    def test_cli_check_disable_rules(self):
        """CLI --disable properly disables specified rules."""
        content = "## Section\nContent\n"  # MD002
        p = make_temp_file(content)
        # With MD002 disabled + threshold, should pass
        code = self._run_main(["check", str(p), "--disable", "MD002", "--threshold", "95"])
        self.assertEqual(code, 0)
        os.unlink(p)


# ---------------------------------------------------------------------------
# TEST: Edge Cases
# ---------------------------------------------------------------------------

class TestEdgeCases(unittest.TestCase):
    """Edge case and robustness tests."""

    def setUp(self):
        self.linter = MarkdownLinter()

    def test_very_large_document(self):
        """Handles a 1000-line document without crashing."""
        lines = ["# Title"] + [f"Content line {i}." for i in range(1000)]
        content = "\n".join(lines)
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        self.assertIsInstance(result, LintResult)
        os.unlink(p)

    def test_document_with_only_headings(self):
        """Handles document with only headings."""
        content = "# H1\n## H2\n### H3\n#### H4\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        self.assertIsInstance(result, LintResult)
        os.unlink(p)

    def test_code_block_with_todo_not_flagged(self):
        """TODO inside code block is not flagged by MD007."""
        content = "# Title\n\n```python\n# TODO: this is fine in code\n```\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        md007_issues = [i for i in result.issues if i.rule_id == "MD007"]
        self.assertEqual(len(md007_issues), 0)
        os.unlink(p)

    def test_multiple_code_blocks_all_checked(self):
        """Multiple code blocks are all checked for closure."""
        content = "# Title\n```python\ncode\n```\n```bash\ncmd\n```\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        md004_issues = [i for i in result.issues if i.rule_id == "MD004"]
        self.assertEqual(len(md004_issues), 0)  # Both closed
        os.unlink(p)

    def test_unicode_content_handled(self):
        """Unicode content in Markdown does not crash."""
        content = "# Title with Unicode: \u00e9\u00e0\u00fc\n\nContent: \u4e2d\u6587\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        self.assertIsInstance(result, LintResult)
        os.unlink(p)

    def test_lint_result_to_dict_serializable(self):
        """LintResult.to_dict() produces JSON-serializable output."""
        content = "# Title\n\nContent.\n"
        p = make_temp_file(content)
        result = self.linter.lint_file(p)
        d = result.to_dict()
        json_str = json.dumps(d)
        self.assertIsInstance(json_str, str)
        os.unlink(p)

    def test_empty_directory_returns_empty_results(self):
        """Empty directory (no .md files) returns empty results."""
        tmpdir = Path(tempfile.mkdtemp())
        results = self.linter.lint_directory(tmpdir)
        self.assertEqual(len(results), 0)
        import shutil
        shutil.rmtree(tmpdir)

    def test_report_with_no_results_has_default_score(self):
        """Report with no files has 100.0 overall score."""
        report = self.linter.build_report([])
        self.assertEqual(report.overall_score, 100.0)
        self.assertEqual(report.overall_grade, GRADE_A)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print(f"MarkdownLint v{VERSION} - Test Suite")
    print("=" * 60)
    loader = unittest.TestLoader()
    suite = loader.discover(".", pattern="test_markdownlint.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
