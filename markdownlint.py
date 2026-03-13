#!/usr/bin/env python3
"""
MarkdownLint v1.0.0 - Zero-Dependency Markdown Quality Analyzer

Checks Markdown files for structure, quality, consistency, and Build Protocol
compliance. Scores A-F, flags issues with line numbers, integrates with CI/CD.

Built by ATLAS (Team Brain Implementation Lead)
For Logan Smith / Metaphy LLC
Tool #104 | March 13, 2026

Usage:
    python markdownlint.py check README.md
    python markdownlint.py check . --build-protocol
    python markdownlint.py check README.md --format json --threshold 80
    python markdownlint.py fix README.md
    python markdownlint.py list-rules
    python markdownlint.py demo
"""

import re
import sys
import json
import argparse
import statistics
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple, Set

# ---------------------------------------------------------------------------
# VERSION & CONSTANTS
# ---------------------------------------------------------------------------

VERSION = "1.0.0"
TOOL_NAME = "MarkdownLint"
BUILDER = "ATLAS (Team Brain Implementation Lead)"
OWNER = "Logan Smith / Metaphy LLC"
BUILD_DATE = "2026-03-13"

SEVERITY_ERROR = "ERROR"
SEVERITY_WARNING = "WARNING"
SEVERITY_INFO = "INFO"

GRADE_A = "A"
GRADE_B = "B"
GRADE_C = "C"
GRADE_D = "D"
GRADE_F = "F"

# Scoring weights
SCORE_PENALTY_ERROR = 5
SCORE_PENALTY_WARNING = 2
SCORE_PENALTY_INFO = 0.5

# Build Protocol thresholds
BP_MIN_README_LINES = 400
BP_MIN_EXAMPLES_COUNT = 10  # code blocks in EXAMPLES.md
BP_CREDITS_PATTERNS = ["logan smith", "metaphy llc", "team brain"]

# Required sections for Build Protocol README compliance
BP_REQUIRED_SECTIONS = ["installation", "usage", "examples"]

# Placeholder text patterns
PLACEHOLDER_PATTERNS = [
    r"\bTODO\b",
    r"\bFIXME\b",
    r"\bTBD\b",
    r"\bPLACEHOLDER\b",
    r"\bINSERT HERE\b",
    r"\bXXX\b",
]

# ---------------------------------------------------------------------------
# DATA CLASSES
# ---------------------------------------------------------------------------

@dataclass
class LintIssue:
    """A single lint issue found in a document."""
    rule_id: str
    severity: str
    line_number: int
    message: str
    suggestion: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Heading:
    """A Markdown heading."""
    level: int
    text: str
    line_number: int
    anchor: str = ""

    def __post_init__(self):
        # Convert heading text to GitHub-style anchor
        self.anchor = re.sub(r"[^\w\s-]", "", self.text.lower())
        self.anchor = re.sub(r"[\s]+", "-", self.anchor.strip())


@dataclass
class CodeBlock:
    """A fenced code block."""
    start_line: int
    end_line: int
    language: str
    closed: bool


@dataclass
class Table:
    """A Markdown table."""
    start_line: int
    end_line: int
    has_separator: bool


@dataclass
class Link:
    """A Markdown link."""
    text: str
    url: str
    is_internal: bool  # starts with #
    line_number: int


@dataclass
class Image:
    """A Markdown image."""
    alt_text: str
    url: str
    line_number: int


@dataclass
class DocumentStats:
    """Statistics about a parsed document."""
    line_count: int = 0
    blank_line_count: int = 0
    heading_count: int = 0
    code_block_count: int = 0
    table_count: int = 0
    link_count: int = 0
    image_count: int = 0
    word_count: int = 0


@dataclass
class ParsedDocument:
    """Fully parsed Markdown document."""
    file_path: Path
    lines: List[str] = field(default_factory=list)
    headings: List[Heading] = field(default_factory=list)
    code_blocks: List[CodeBlock] = field(default_factory=list)
    tables: List[Table] = field(default_factory=list)
    links: List[Link] = field(default_factory=list)
    images: List[Image] = field(default_factory=list)
    sections: Dict[str, int] = field(default_factory=dict)  # anchor -> line_number
    stats: DocumentStats = field(default_factory=DocumentStats)
    front_matter_end: int = 0  # Line where YAML front matter ends (0 if none)


@dataclass
class LintResult:
    """Result of linting a single file."""
    file_path: Path
    issues: List[LintIssue] = field(default_factory=list)
    stats: DocumentStats = field(default_factory=DocumentStats)
    score: float = 100.0
    grade: str = "A"
    error_count: int = 0
    warning_count: int = 0
    info_count: int = 0

    def to_dict(self) -> dict:
        return {
            "file_path": str(self.file_path),
            "score": round(self.score, 1),
            "grade": self.grade,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "info_count": self.info_count,
            "issues": [i.to_dict() for i in self.issues],
            "stats": asdict(self.stats),
        }


@dataclass
class LintReport:
    """Report covering one or more files."""
    results: List[LintResult] = field(default_factory=list)
    timestamp: str = ""
    total_files: int = 0
    total_errors: int = 0
    total_warnings: int = 0
    total_infos: int = 0
    overall_score: float = 100.0
    overall_grade: str = "A"
    build_protocol_mode: bool = False

    def to_dict(self) -> dict:
        return {
            "tool": f"{TOOL_NAME} v{VERSION}",
            "timestamp": self.timestamp,
            "build_protocol_mode": self.build_protocol_mode,
            "summary": {
                "total_files": self.total_files,
                "total_errors": self.total_errors,
                "total_warnings": self.total_warnings,
                "total_infos": self.total_infos,
                "overall_score": round(self.overall_score, 1),
                "overall_grade": self.overall_grade,
            },
            "results": [r.to_dict() for r in self.results],
        }


# ---------------------------------------------------------------------------
# MARKDOWN PARSER
# ---------------------------------------------------------------------------

class MarkdownParser:
    """
    Tokenizes Markdown into structured elements using a state machine.
    Processes line-by-line for safety on large documents.
    """

    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse a Markdown file into a ParsedDocument."""
        doc = ParsedDocument(file_path=file_path)

        try:
            raw = file_path.read_bytes()
            # Strip UTF-8 BOM if present
            if raw.startswith(b"\xef\xbb\xbf"):
                raw = raw[3:]
            text = raw.decode("utf-8", errors="replace")
        except (OSError, IOError) as e:
            return doc  # Return empty doc on read error

        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = text.split("\n")

        # Remove trailing empty line from split artifact
        if lines and lines[-1] == "":
            lines = lines[:-1]

        doc.lines = lines
        doc.stats.line_count = len(lines)
        doc.stats.blank_line_count = sum(1 for l in lines if l.strip() == "")

        # Parse state machine
        in_code_block = False
        code_fence_char = ""
        code_block_start = -1
        code_block_language = ""
        in_front_matter = False
        front_matter_done = False
        in_table = False
        table_start = -1
        table_has_separator = False
        in_html_block = False

        # Track list marker for consistency check
        first_list_marker: Optional[str] = None
        list_marker_inconsistent = False

        for i, line in enumerate(lines):
            line_num = i + 1  # 1-indexed

            # --- YAML Front Matter ---
            if i == 0 and line.strip() == "---":
                in_front_matter = True
                doc.front_matter_end = 1
                continue
            if in_front_matter:
                doc.front_matter_end = line_num
                if line.strip() == "---":
                    in_front_matter = False
                    front_matter_done = True
                continue

            # --- Code Block Detection ---
            fence_match = re.match(r"^(`{3,}|~{3,})(.*)", line)
            if fence_match and not in_code_block:
                in_code_block = True
                code_fence_char = fence_match.group(1)[0]
                code_fence_len = len(fence_match.group(1))
                code_block_language = fence_match.group(2).strip().split()[0] if fence_match.group(2).strip() else ""
                code_block_start = line_num
                continue
            elif in_code_block:
                close_match = re.match(r"^(`{3,}|~{3,})", line)
                if close_match and close_match.group(1)[0] == code_fence_char:
                    doc.code_blocks.append(CodeBlock(
                        start_line=code_block_start,
                        end_line=line_num,
                        language=code_block_language,
                        closed=True,
                    ))
                    in_code_block = False
                    doc.stats.code_block_count += 1
                continue  # Skip all content inside code blocks

            # --- HTML Block Detection ---
            if re.match(r"^\s*<(div|p|section|article|header|footer|nav|aside|main|ul|ol|table|blockquote|pre)\b", line, re.IGNORECASE):
                in_html_block = True
            if in_html_block:
                if line.strip() == "":
                    in_html_block = False
                continue

            # --- Skip markdownlint-disable comments ---
            if re.match(r"<!--\s*markdownlint", line):
                continue

            # --- Headings ---
            heading_match = re.match(r"^(#{1,6})\s+(.*)", line)
            if heading_match:
                level = len(heading_match.group(1))
                text = heading_match.group(2).strip()
                # Strip trailing # from ATX headings
                text = re.sub(r"\s+#+\s*$", "", text).strip()
                h = Heading(level=level, text=text, line_number=line_num)
                doc.headings.append(h)
                doc.sections[h.anchor] = line_num
                doc.stats.heading_count += 1

                # Track table end when heading appears
                if in_table:
                    doc.tables.append(Table(
                        start_line=table_start,
                        end_line=line_num - 1,
                        has_separator=table_has_separator,
                    ))
                    doc.stats.table_count += 1
                    in_table = False
                continue

            # --- Tables ---
            if line.strip().startswith("|") and "|" in line[1:]:
                if not in_table:
                    in_table = True
                    table_start = line_num
                    table_has_separator = False
                # Check for separator row: | --- | --- |
                if re.match(r"^\|[\s\-:|]+\|", line):
                    table_has_separator = True
            else:
                if in_table:
                    doc.tables.append(Table(
                        start_line=table_start,
                        end_line=line_num - 1,
                        has_separator=table_has_separator,
                    ))
                    doc.stats.table_count += 1
                    in_table = False

            # --- Links ---
            link_pattern = re.compile(r"(?<!!)\[([^\[\]]*)\]\(([^)]*)\)")
            for m in link_pattern.finditer(line):
                link_text = m.group(1)
                link_url = m.group(2).split()[0] if m.group(2).strip() else ""
                is_internal = link_url.startswith("#")
                doc.links.append(Link(
                    text=link_text,
                    url=link_url,
                    is_internal=is_internal,
                    line_number=line_num,
                ))
                doc.stats.link_count += 1

            # --- Images ---
            image_pattern = re.compile(r"!\[([^\[\]]*)\]\(([^)]*)\)")
            for m in image_pattern.finditer(line):
                doc.images.append(Image(
                    alt_text=m.group(1),
                    url=m.group(2).split()[0] if m.group(2).strip() else "",
                    line_number=line_num,
                ))
                doc.stats.image_count += 1

            # --- Word count (approximate) ---
            doc.stats.word_count += len(line.split())

        # Handle unclosed code block at end of file
        if in_code_block:
            doc.code_blocks.append(CodeBlock(
                start_line=code_block_start,
                end_line=len(lines),
                language=code_block_language,
                closed=False,
            ))
            doc.stats.code_block_count += 1

        # Handle unclosed table at end of file
        if in_table:
            doc.tables.append(Table(
                start_line=table_start,
                end_line=len(lines),
                has_separator=table_has_separator,
            ))
            doc.stats.table_count += 1

        return doc


# ---------------------------------------------------------------------------
# RULE ENGINE
# ---------------------------------------------------------------------------

class RuleEngine:
    """Applies 19 Markdown lint rules to a parsed document."""

    def check_all(self, doc: ParsedDocument) -> List[LintIssue]:
        """Run all rules and return list of issues."""
        issues: List[LintIssue] = []
        issues.extend(self.check_md001_heading_increment(doc))
        issues.extend(self.check_md002_first_heading_h1(doc))
        issues.extend(self.check_md003_no_duplicate_h1(doc))
        issues.extend(self.check_md004_code_blocks_closed(doc))
        issues.extend(self.check_md005_table_header_separator(doc))
        issues.extend(self.check_md006_no_empty_sections(doc))
        issues.extend(self.check_md007_no_placeholder_text(doc))
        issues.extend(self.check_md008_image_alt_text(doc))
        issues.extend(self.check_md009_no_trailing_whitespace(doc))
        issues.extend(self.check_md010_line_length(doc))
        issues.extend(self.check_md011_internal_links(doc))
        issues.extend(self.check_md012_consecutive_blank_lines(doc))
        issues.extend(self.check_md013_list_consistency(doc))
        issues.extend(self.check_md014_bare_urls(doc))
        issues.extend(self.check_md015_emphasis_closure(doc))
        issues.extend(self.check_md016_no_tabs(doc))
        issues.extend(self.check_md017_no_html(doc))
        issues.extend(self.check_md018_code_block_language(doc))
        issues.extend(self.check_md019_required_sections(doc))
        return sorted(issues, key=lambda x: x.line_number)

    def _in_code_block(self, line_num: int, doc: ParsedDocument) -> bool:
        """Check if a line number is inside a code block."""
        for cb in doc.code_blocks:
            if cb.start_line <= line_num <= cb.end_line:
                return True
        return False

    def check_md001_heading_increment(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD001: Heading levels must increment by one (no skips)."""
        issues = []
        prev_level = 0
        for h in doc.headings:
            if prev_level > 0 and h.level > prev_level + 1:
                issues.append(LintIssue(
                    rule_id="MD001",
                    severity=SEVERITY_ERROR,
                    line_number=h.line_number,
                    message=f"Heading level skipped: H{prev_level} -> H{h.level} ('{h.text}')",
                    suggestion=f"Change to H{prev_level + 1} or add intermediate heading levels",
                ))
            prev_level = h.level
        return issues

    def check_md002_first_heading_h1(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD002: First heading must be H1."""
        if not doc.headings:
            return []
        first = doc.headings[0]
        if first.level != 1:
            return [LintIssue(
                rule_id="MD002",
                severity=SEVERITY_ERROR,
                line_number=first.line_number,
                message=f"First heading is H{first.level}, expected H1",
                suggestion="Change first heading to # (H1)",
            )]
        return []

    def check_md003_no_duplicate_h1(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD003: No duplicate H1 headings."""
        issues = []
        h1_texts = []
        for h in doc.headings:
            if h.level == 1:
                if h.text.lower() in [t.lower() for t in h1_texts]:
                    issues.append(LintIssue(
                        rule_id="MD003",
                        severity=SEVERITY_ERROR,
                        line_number=h.line_number,
                        message=f"Duplicate H1 heading: '{h.text}'",
                        suggestion="Remove or rename duplicate H1 heading",
                    ))
                h1_texts.append(h.text)
        return issues

    def check_md004_code_blocks_closed(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD004: Code blocks must be properly closed."""
        issues = []
        for cb in doc.code_blocks:
            if not cb.closed:
                issues.append(LintIssue(
                    rule_id="MD004",
                    severity=SEVERITY_ERROR,
                    line_number=cb.start_line,
                    message=f"Unclosed code block (started at line {cb.start_line})",
                    suggestion="Add closing ``` fence",
                ))
        return issues

    def check_md005_table_header_separator(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD005: Tables must have a header separator row."""
        issues = []
        for t in doc.tables:
            if not t.has_separator and (t.end_line - t.start_line) >= 1:
                issues.append(LintIssue(
                    rule_id="MD005",
                    severity=SEVERITY_ERROR,
                    line_number=t.start_line,
                    message=f"Table at line {t.start_line} is missing header separator row (| --- | --- |)",
                    suggestion="Add a separator row after the header: | --- | --- | --- |",
                ))
        return issues

    def check_md006_no_empty_sections(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD006: No empty sections (heading with no content or sub-headings)."""
        issues = []
        for idx, h in enumerate(doc.headings):
            if idx + 1 < len(doc.headings):
                next_h = doc.headings[idx + 1]
                # Get lines between this heading and the next
                between_lines = doc.lines[h.line_number:next_h.line_number - 1]
                # Section is only empty if there are NO non-blank lines at all
                # (sub-headings count as content - they appear as headings in doc.headings,
                # but the section IS empty if the next heading is a deeper level with no prose)
                non_blank = [l for l in between_lines if l.strip()]
                # If next heading is a child (deeper level), section can serve as an intro
                # Only flag as truly empty if no content AT ALL and next heading is same/higher level
                if not non_blank and next_h.level <= h.level:
                    issues.append(LintIssue(
                        rule_id="MD006",
                        severity=SEVERITY_WARNING,
                        line_number=h.line_number,
                        message=f"Empty section: '{h.text}' has no content before next heading",
                        suggestion="Add content to this section or remove the heading",
                    ))
        return issues

    def check_md007_no_placeholder_text(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD007: No placeholder text (TODO/FIXME/TBD)."""
        issues = []
        compiled = [re.compile(p) for p in PLACEHOLDER_PATTERNS]
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            # Skip table rows that document these keywords (common in rule reference tables)
            # A table row describing "No placeholder text (TODO/FIXME/TBD)" is documentation, not a placeholder
            stripped = line.strip()
            if stripped.startswith("|") and stripped.endswith("|"):
                # Table row - only flag if the placeholder is clearly used as a placeholder
                # (i.e., not part of a description like "No TODO/FIXME patterns")
                # Look for standalone TODO/FIXME not embedded in a larger phrase
                is_desc = any(phrase in line for phrase in [
                    "No TODO", "No FIXME", "No TBD", "no TODO", "no FIXME",
                    "placeholder text", "Placeholder text",
                    "TODO/FIXME", "FIXME/TBD", "TODO:", "FIXME:",
                ])
                if is_desc:
                    continue
            # Skip inline code spans containing these keywords
            clean_line = re.sub(r"`[^`]*`", "", line)
            for pattern in compiled:
                if pattern.search(clean_line):
                    issues.append(LintIssue(
                        rule_id="MD007",
                        severity=SEVERITY_WARNING,
                        line_number=line_num,
                        message=f"Placeholder text found: '{line.strip()[:60]}'",
                        suggestion="Replace placeholder with actual content",
                    ))
                    break  # One issue per line
        return issues

    def check_md008_image_alt_text(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD008: Images must have alt text."""
        issues = []
        for img in doc.images:
            if not img.alt_text.strip():
                issues.append(LintIssue(
                    rule_id="MD008",
                    severity=SEVERITY_WARNING,
                    line_number=img.line_number,
                    message=f"Image missing alt text: ![]({img.url[:50]})",
                    suggestion="Add descriptive alt text: ![Description of image](...)",
                ))
        return issues

    def check_md009_no_trailing_whitespace(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD009: No trailing whitespace (allows 2-space line breaks)."""
        issues = []
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            rstripped = line.rstrip()
            if line != rstripped:
                trailing = len(line) - len(rstripped)
                # Allow exactly 2 trailing spaces (intentional Markdown line break <br>)
                if trailing == 2 and line.endswith("  "):
                    continue
                issues.append(LintIssue(
                    rule_id="MD009",
                    severity=SEVERITY_WARNING,
                    line_number=line_num,
                    message=f"Trailing whitespace ({trailing} spaces)",
                    suggestion="Remove trailing whitespace (use editor 'trim trailing whitespace' setting)",
                ))
        return issues

    def check_md010_line_length(self, doc: ParsedDocument, max_len: int = 120) -> List[LintIssue]:
        """MD010: Line length should be <= 120 characters."""
        issues = []
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            # Skip table lines (they can be long)
            if line.strip().startswith("|"):
                continue
            # Skip headings
            if line.strip().startswith("#"):
                continue
            if len(line) > max_len:
                issues.append(LintIssue(
                    rule_id="MD010",
                    severity=SEVERITY_INFO,
                    line_number=line_num,
                    message=f"Line too long: {len(line)} chars (max {max_len})",
                    suggestion=f"Break this line to stay under {max_len} characters",
                ))
        return issues

    def check_md011_internal_links(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD011: Internal links must resolve to existing headings."""
        issues = []
        for link in doc.links:
            if not link.is_internal:
                continue
            anchor = link.url.lstrip("#")
            if anchor and anchor not in doc.sections:
                issues.append(LintIssue(
                    rule_id="MD011",
                    severity=SEVERITY_WARNING,
                    line_number=link.line_number,
                    message=f"Broken internal link: [{link.text}](#{anchor}) - target not found",
                    suggestion=f"Check that '#{anchor}' matches an existing heading anchor",
                ))
        return issues

    def check_md012_consecutive_blank_lines(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD012: No more than 2 consecutive blank lines."""
        issues = []
        consecutive_blank = 0
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                consecutive_blank = 0
                continue
            if line.strip() == "":
                consecutive_blank += 1
                if consecutive_blank == 3:
                    issues.append(LintIssue(
                        rule_id="MD012",
                        severity=SEVERITY_WARNING,
                        line_number=line_num,
                        message="More than 2 consecutive blank lines",
                        suggestion="Remove extra blank lines (max 2 consecutive allowed)",
                    ))
            else:
                consecutive_blank = 0
        return issues

    def check_md013_list_consistency(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD013: List items should use consistent markers (- or *)."""
        issues = []
        first_marker: Optional[str] = None
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            m = re.match(r"^(\s*)([-*+])\s", line)
            if m:
                marker = m.group(2)
                if first_marker is None:
                    first_marker = marker
                elif marker != first_marker and marker in ("-", "*"):
                    issues.append(LintIssue(
                        rule_id="MD013",
                        severity=SEVERITY_INFO,
                        line_number=line_num,
                        message=f"Inconsistent list marker: found '{marker}', expected '{first_marker}'",
                        suggestion=f"Use '{first_marker}' consistently for all unordered list items",
                    ))
        return issues

    def check_md014_bare_urls(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD014: Bare URLs should be wrapped in <> or formatted as links."""
        issues = []
        # Match http(s):// URLs not already inside []() or <>
        bare_url_re = re.compile(r"(?<!\(|<)https?://[^\s\)>\]\"']+")
        link_re = re.compile(r"\[[^\]]*\]\(https?://")
        angle_re = re.compile(r"<https?://")
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            # Skip lines that are already properly formatted
            clean_line = link_re.sub("", angle_re.sub("", line))
            matches = bare_url_re.findall(clean_line)
            if matches:
                issues.append(LintIssue(
                    rule_id="MD014",
                    severity=SEVERITY_INFO,
                    line_number=line_num,
                    message=f"Bare URL found: {matches[0][:60]}",
                    suggestion="Format as [Link Text](url) or <url>",
                ))
        return issues

    def check_md015_emphasis_closure(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD015: Emphasis markers must close properly (*text* not *text)."""
        issues = []
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            # Skip table rows - they often contain glob patterns like test_*.py
            if line.strip().startswith("|"):
                continue
            # Remove inline code first (backtick spans may contain *)
            clean = re.sub(r"`[^`]*`", "", line)
            # Remove escaped asterisks
            clean = clean.replace(r"\*", "")
            # Remove HTML entities and image syntax
            clean = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", clean)
            # Count unpaired * (not **, which is bold)
            # Simple heuristic: odd number of non-** asterisks on a line
            clean_no_bold = re.sub(r"\*{2,}", "", clean)
            stars = clean_no_bold.count("*")
            if stars % 2 != 0:
                issues.append(LintIssue(
                    rule_id="MD015",
                    severity=SEVERITY_ERROR,
                    line_number=line_num,
                    message="Unclosed emphasis marker (odd number of * on line)",
                    suggestion="Ensure all * emphasis markers are properly closed: *text*",
                ))
        return issues

    def check_md016_no_tabs(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD016: No tab characters (use spaces)."""
        issues = []
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            if "\t" in line:
                issues.append(LintIssue(
                    rule_id="MD016",
                    severity=SEVERITY_WARNING,
                    line_number=line_num,
                    message="Tab character found (use spaces for indentation)",
                    suggestion="Replace tabs with spaces",
                ))
        return issues

    def check_md017_no_html(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD017: Avoid raw HTML tags in Markdown (informational)."""
        issues = []
        html_re = re.compile(r"<(?!--)[a-zA-Z/][^>]*>")
        for i, line in enumerate(doc.lines):
            line_num = i + 1
            if self._in_code_block(line_num, doc):
                continue
            if html_re.search(line):
                issues.append(LintIssue(
                    rule_id="MD017",
                    severity=SEVERITY_INFO,
                    line_number=line_num,
                    message=f"Raw HTML found: {html_re.search(line).group()[:40]}",
                    suggestion="Consider using Markdown syntax instead of raw HTML",
                ))
        return issues

    def check_md018_code_block_language(self, doc: ParsedDocument) -> List[LintIssue]:
        """MD018: Fenced code blocks should specify a language."""
        issues = []
        for cb in doc.code_blocks:
            if not cb.language:
                issues.append(LintIssue(
                    rule_id="MD018",
                    severity=SEVERITY_INFO,
                    line_number=cb.start_line,
                    message="Code block missing language specifier",
                    suggestion="Add language after fence: ```python, ```bash, ```json, etc.",
                ))
        return issues

    def check_md019_required_sections(self, doc: ParsedDocument,
                                      required: Optional[List[str]] = None) -> List[LintIssue]:
        """MD019: Required sections must be present (configurable)."""
        issues = []
        if required is None:
            return issues  # No required sections by default in standard mode
        section_anchors = set(doc.sections.keys())
        for section in required:
            anchor = re.sub(r"[^\w\s-]", "", section.lower())
            anchor = re.sub(r"[\s]+", "-", anchor.strip())
            if anchor not in section_anchors:
                issues.append(LintIssue(
                    rule_id="MD019",
                    severity=SEVERITY_WARNING,
                    line_number=doc.stats.line_count,
                    message=f"Required section missing: '{section}'",
                    suggestion=f"Add a '## {section}' heading to the document",
                ))
        return issues


# ---------------------------------------------------------------------------
# BUILD PROTOCOL CHECKER
# ---------------------------------------------------------------------------

class BuildProtocolChecker:
    """
    Specialized checks for Team Brain Build Protocol compliance.
    Activated with --build-protocol flag.
    """

    def check_all(self, doc: ParsedDocument, file_path: Path) -> List[LintIssue]:
        """Run all Build Protocol rules."""
        issues: List[LintIssue] = []
        fname = file_path.name.lower()

        # BP001: README must be >= 400 lines
        if fname in ("readme.md",):
            issues.extend(self._check_bp001_readme_line_count(doc))
            issues.extend(self._check_bp003_credits(doc))
            issues.extend(self._check_bp004_installation(doc))
            issues.extend(self._check_bp005_usage(doc))
            issues.extend(self._check_bp006_examples_section(doc))

        # BP002: EXAMPLES.md must have >= 10 code blocks
        if fname in ("examples.md",):
            issues.extend(self._check_bp002_examples_count(doc))

        # BP007: No TODO/FIXME in any doc
        issues.extend(self._check_bp007_no_todos(doc))

        return issues

    def _check_bp001_readme_line_count(self, doc: ParsedDocument) -> List[LintIssue]:
        if doc.stats.line_count < BP_MIN_README_LINES:
            return [LintIssue(
                rule_id="BP001",
                severity=SEVERITY_ERROR,
                line_number=doc.stats.line_count,
                message=f"README too short: {doc.stats.line_count} lines (minimum {BP_MIN_README_LINES})",
                suggestion=f"Expand README to at least {BP_MIN_README_LINES} lines with comprehensive documentation",
            )]
        return []

    def _check_bp002_examples_count(self, doc: ParsedDocument) -> List[LintIssue]:
        count = doc.stats.code_block_count
        if count < BP_MIN_EXAMPLES_COUNT:
            return [LintIssue(
                rule_id="BP002",
                severity=SEVERITY_ERROR,
                line_number=doc.stats.line_count,
                message=f"EXAMPLES.md has only {count} code blocks (minimum {BP_MIN_EXAMPLES_COUNT})",
                suggestion=f"Add at least {BP_MIN_EXAMPLES_COUNT - count} more code examples with expected output",
            )]
        return []

    def _check_bp003_credits(self, doc: ParsedDocument) -> List[LintIssue]:
        content_lower = "\n".join(doc.lines).lower()
        for pattern in BP_CREDITS_PATTERNS:
            if pattern in content_lower:
                return []
        return [LintIssue(
            rule_id="BP003",
            severity=SEVERITY_WARNING,
            line_number=doc.stats.line_count,
            message="Credits section missing (Logan Smith / Metaphy LLC / Team Brain not found)",
            suggestion="Add credits: 'Built by ATLAS (Team Brain) | For Logan Smith / Metaphy LLC'",
        )]

    def _check_bp004_installation(self, doc: ParsedDocument) -> List[LintIssue]:
        anchors = doc.sections.keys()
        if not any("install" in a for a in anchors):
            return [LintIssue(
                rule_id="BP004",
                severity=SEVERITY_ERROR,
                line_number=doc.stats.line_count,
                message="README missing 'Installation' section",
                suggestion="Add an '## Installation' section with install/setup instructions",
            )]
        return []

    def _check_bp005_usage(self, doc: ParsedDocument) -> List[LintIssue]:
        anchors = doc.sections.keys()
        if not any("usage" in a or "quick-start" in a or "getting-started" in a for a in anchors):
            return [LintIssue(
                rule_id="BP005",
                severity=SEVERITY_ERROR,
                line_number=doc.stats.line_count,
                message="README missing 'Usage' section",
                suggestion="Add a '## Usage' section with CLI commands and examples",
            )]
        return []

    def _check_bp006_examples_section(self, doc: ParsedDocument) -> List[LintIssue]:
        anchors = doc.sections.keys()
        if not any("example" in a for a in anchors):
            return [LintIssue(
                rule_id="BP006",
                severity=SEVERITY_ERROR,
                line_number=doc.stats.line_count,
                message="README missing 'Examples' section",
                suggestion="Add an '## Examples' section with working code examples",
            )]
        return []

    def _check_bp007_no_todos(self, doc: ParsedDocument) -> List[LintIssue]:
        issues = []
        patterns = [re.compile(p) for p in PLACEHOLDER_PATTERNS]
        for i, line in enumerate(doc.lines):
            for pat in patterns:
                if pat.search(line):
                    issues.append(LintIssue(
                        rule_id="BP007",
                        severity=SEVERITY_ERROR,
                        line_number=i + 1,
                        message=f"Build Protocol violation: placeholder text in documentation: '{line.strip()[:60]}'",
                        suggestion="All documentation must be complete - remove all TODO/FIXME/TBD placeholders",
                    ))
                    break
        return issues


# ---------------------------------------------------------------------------
# SCORER
# ---------------------------------------------------------------------------

class Scorer:
    """Calculates quality score (0-100) and grade from lint issues."""

    def calculate_score(self, issues: List[LintIssue]) -> float:
        """Calculate score as 100 minus weighted penalty."""
        penalty = 0.0
        error_count = sum(1 for i in issues if i.severity == SEVERITY_ERROR)
        warning_count = sum(1 for i in issues if i.severity == SEVERITY_WARNING)
        info_count = sum(1 for i in issues if i.severity == SEVERITY_INFO)

        # Cap individual categories to prevent negative scores
        penalty += min(error_count, 10) * SCORE_PENALTY_ERROR
        penalty += min(warning_count, 15) * SCORE_PENALTY_WARNING
        penalty += min(info_count, 20) * SCORE_PENALTY_INFO

        # Extra penalty for many errors
        if error_count > 10:
            penalty += (error_count - 10) * 1.0

        return max(0.0, 100.0 - penalty)

    def grade(self, score: float) -> str:
        """Convert score to letter grade."""
        if score >= 95:
            return GRADE_A
        elif score >= 80:
            return GRADE_B
        elif score >= 70:
            return GRADE_C
        elif score >= 60:
            return GRADE_D
        else:
            return GRADE_F


# ---------------------------------------------------------------------------
# AUTO FIXER
# ---------------------------------------------------------------------------

class AutoFixer:
    """
    Applies safe auto-fixes to Markdown files.
    Only fixes issues that cannot break content:
    - MD009: trailing whitespace
    - MD012: consecutive blank lines (>2 -> exactly 2)
    """

    def fix(self, file_path: Path, issues: List[LintIssue]) -> Tuple[int, List[str]]:
        """
        Apply fixes. Returns (count_of_fixes_applied, list_of_descriptions).
        """
        try:
            raw = file_path.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                raw = raw[3:]
            text = raw.decode("utf-8", errors="replace")
        except (OSError, IOError):
            return 0, []

        text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = text.split("\n")

        fixes: List[str] = []
        rule_ids = {i.rule_id for i in issues}

        # Fix MD009: trailing whitespace
        if "MD009" in rule_ids:
            new_lines = [l.rstrip() for l in lines]
            count = sum(1 for a, b in zip(lines, new_lines) if a != b)
            if count > 0:
                lines = new_lines
                fixes.append(f"MD009: Removed trailing whitespace from {count} lines")

        # Fix MD012: consecutive blank lines
        if "MD012" in rule_ids:
            new_lines = []
            blank_count = 0
            for l in lines:
                if l.strip() == "":
                    blank_count += 1
                    if blank_count <= 2:
                        new_lines.append(l)
                else:
                    blank_count = 0
                    new_lines.append(l)
            removed = len(lines) - len(new_lines)
            if removed > 0:
                lines = new_lines
                fixes.append(f"MD012: Removed {removed} extra blank lines")

        if fixes:
            try:
                file_path.write_text("\n".join(lines), encoding="utf-8")
            except (OSError, IOError) as e:
                return 0, [f"Error writing file: {e}"]

        return len(fixes), fixes


# ---------------------------------------------------------------------------
# REPORTER
# ---------------------------------------------------------------------------

class Reporter:
    """Formats LintReport as text, JSON, or Markdown."""

    def format_text(self, report: LintReport) -> str:
        """Human-readable text report."""
        lines = []
        lines.append(f"{TOOL_NAME} v{VERSION} - Markdown Quality Report")
        lines.append(f"{'=' * 60}")
        lines.append(f"Scan time: {report.timestamp}")
        if report.build_protocol_mode:
            lines.append("[BUILD PROTOCOL MODE ENABLED]")
        lines.append("")

        for result in report.results:
            lines.append(f"File: {result.file_path}")
            lines.append(f"Score: {result.score:.1f}/100 [{result.grade}]  "
                         f"({result.error_count} errors, "
                         f"{result.warning_count} warnings, "
                         f"{result.info_count} infos)")
            lines.append(f"Stats: {result.stats.line_count} lines, "
                         f"{result.stats.heading_count} headings, "
                         f"{result.stats.code_block_count} code blocks")

            if result.issues:
                lines.append("")
                lines.append("  Issues:")
                for issue in result.issues:
                    sev_label = {"ERROR": "[ERROR]", "WARNING": "[WARN] ", "INFO": "[INFO] "}
                    label = sev_label.get(issue.severity, "[?]    ")
                    lines.append(f"  Line {issue.line_number:4d}  {label}  {issue.rule_id}: {issue.message}")
                    if issue.suggestion:
                        lines.append(f"               Suggestion: {issue.suggestion}")
            else:
                lines.append("  No issues found - clean!")
            lines.append("")

        lines.append(f"{'=' * 60}")
        lines.append(f"SUMMARY: {report.total_files} file(s) | "
                     f"Score: {report.overall_score:.1f}/100 [{report.overall_grade}] | "
                     f"{report.total_errors} errors, "
                     f"{report.total_warnings} warnings, "
                     f"{report.total_infos} infos")
        return "\n".join(lines)

    def format_json(self, report: LintReport) -> str:
        """Machine-readable JSON report."""
        return json.dumps(report.to_dict(), indent=2, ensure_ascii=True)

    def format_markdown(self, report: LintReport) -> str:
        """Markdown-formatted report."""
        lines = []
        lines.append(f"# {TOOL_NAME} v{VERSION} - Markdown Quality Report")
        lines.append(f"")
        lines.append(f"**Scan time:** {report.timestamp}  ")
        if report.build_protocol_mode:
            lines.append(f"**Mode:** Build Protocol Compliance  ")
        lines.append(f"**Files:** {report.total_files}  ")
        lines.append(f"**Overall Score:** {report.overall_score:.1f}/100 [{report.overall_grade}]")
        lines.append("")

        for result in report.results:
            lines.append(f"## {result.file_path}")
            lines.append("")
            lines.append(f"**Score:** {result.score:.1f}/100 [{result.grade}]  ")
            lines.append(f"**Issues:** {result.error_count} errors, "
                         f"{result.warning_count} warnings, "
                         f"{result.info_count} infos  ")
            lines.append(f"**Stats:** {result.stats.line_count} lines, "
                         f"{result.stats.heading_count} headings, "
                         f"{result.stats.code_block_count} code blocks")
            lines.append("")

            if result.issues:
                lines.append("| Line | Severity | Rule | Message |")
                lines.append("| ---- | -------- | ---- | ------- |")
                for issue in result.issues:
                    msg = issue.message.replace("|", "\\|")
                    lines.append(f"| {issue.line_number} | {issue.severity} | {issue.rule_id} | {msg} |")
            else:
                lines.append("*No issues found - clean!*")
            lines.append("")

        lines.append("---")
        lines.append(f"*Generated by [{TOOL_NAME}](https://github.com/DonkRonk17/MarkdownLint) "
                     f"v{VERSION} | Built by {BUILDER} | For {OWNER}*")
        return "\n".join(lines)

    def format_summary(self, report: LintReport) -> str:
        """Single-line summary."""
        if report.total_files == 1:
            r = report.results[0]
            return (f"{r.file_path}: {r.score:.1f}/100 [{r.grade}] "
                    f"({r.error_count} errors, {r.warning_count} warnings, {r.info_count} infos)")
        else:
            return (f"{report.total_files} files: {report.overall_score:.1f}/100 [{report.overall_grade}] "
                    f"({report.total_errors} errors, {report.total_warnings} warnings, {report.total_infos} infos)")


# ---------------------------------------------------------------------------
# LINTER (MAIN ORCHESTRATOR)
# ---------------------------------------------------------------------------

class MarkdownLinter:
    """
    Main linting orchestrator. Parses files, applies rules, builds reports.
    """

    def __init__(self, build_protocol: bool = False, disabled_rules: Optional[List[str]] = None):
        self.build_protocol = build_protocol
        self.disabled_rules = set(disabled_rules or [])
        self.parser = MarkdownParser()
        self.rule_engine = RuleEngine()
        self.bp_checker = BuildProtocolChecker()
        self.scorer = Scorer()
        self.reporter = Reporter()
        self.fixer = AutoFixer()

    def lint_file(self, file_path: Path) -> LintResult:
        """Lint a single Markdown file."""
        doc = self.parser.parse(file_path)
        issues = self.rule_engine.check_all(doc)

        if self.build_protocol:
            issues.extend(self.bp_checker.check_all(doc, file_path))

        # Filter disabled rules
        if self.disabled_rules:
            issues = [i for i in issues if i.rule_id not in self.disabled_rules]

        score = self.scorer.calculate_score(issues)
        grade = self.scorer.grade(score)

        error_count = sum(1 for i in issues if i.severity == SEVERITY_ERROR)
        warning_count = sum(1 for i in issues if i.severity == SEVERITY_WARNING)
        info_count = sum(1 for i in issues if i.severity == SEVERITY_INFO)

        return LintResult(
            file_path=file_path,
            issues=issues,
            stats=doc.stats,
            score=score,
            grade=grade,
            error_count=error_count,
            warning_count=warning_count,
            info_count=info_count,
        )

    def lint_directory(self, directory: Path) -> List[LintResult]:
        """Lint all Markdown files in a directory (recursive)."""
        results = []
        md_files = sorted(directory.rglob("*.md"))
        # Skip common non-doc directories
        skip_dirs = {".git", "node_modules", "__pycache__", ".pytest_cache", "venv", ".venv"}
        for md_file in md_files:
            if any(skip in md_file.parts for skip in skip_dirs):
                continue
            results.append(self.lint_file(md_file))
        return results

    def build_report(self, results: List[LintResult], build_protocol: bool = False) -> LintReport:
        """Build a summary report from multiple file results."""
        total_errors = sum(r.error_count for r in results)
        total_warnings = sum(r.warning_count for r in results)
        total_infos = sum(r.info_count for r in results)

        if results:
            scores = [r.score for r in results]
            overall_score = statistics.mean(scores)
        else:
            overall_score = 100.0

        overall_grade = self.scorer.grade(overall_score)

        return LintReport(
            results=results,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_files=len(results),
            total_errors=total_errors,
            total_warnings=total_warnings,
            total_infos=total_infos,
            overall_score=overall_score,
            overall_grade=overall_grade,
            build_protocol_mode=build_protocol,
        )


# ---------------------------------------------------------------------------
# DEMO DOCUMENTS
# ---------------------------------------------------------------------------

DEMO_GOOD_MD = '''# GoodProject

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
# Example 1: Basic usage
result = goodproject.process("input")
print(result)
```

## Configuration

Settings can be adjusted via config file.

Built by **ATLAS** (Team Brain) | For **Logan Smith / Metaphy LLC**
'''

DEMO_BAD_MD = '''## Broken Document

This document has several issues.

#### Heading skips levels (MD001)

Some content here.

![Missing alt text](image.png)

TODO: Complete this section

Visit https://example.com for more info.

*Unclosed emphasis

   
Check this out:

| Column 1 | Column 2 |
| Missing separator row

```python
# This code block is not closed

More content after unclosed block.
'''


def run_demo() -> None:
    """Run MarkdownLint on built-in demo documents."""
    import tempfile
    import os

    print(f"{TOOL_NAME} v{VERSION} - Demo Mode")
    print("=" * 60)

    linter = MarkdownLinter()

    with tempfile.TemporaryDirectory() as tmpdir:
        good_path = Path(tmpdir) / "good_readme.md"
        bad_path = Path(tmpdir) / "bad_readme.md"

        good_path.write_text(DEMO_GOOD_MD, encoding="utf-8")
        bad_path.write_text(DEMO_BAD_MD, encoding="utf-8")

        print("\n[DEMO 1] Well-structured document:")
        print("-" * 40)
        result_good = linter.lint_file(good_path)
        report_good = linter.build_report([result_good])
        print(linter.reporter.format_text(report_good))

        print("\n[DEMO 2] Document with issues:")
        print("-" * 40)
        result_bad = linter.lint_file(bad_path)
        report_bad = linter.build_report([result_bad])
        print(linter.reporter.format_text(report_bad))

        print("\n[DEMO 3] Build Protocol mode on good document:")
        print("-" * 40)
        bp_linter = MarkdownLinter(build_protocol=True)
        good_path2 = Path(tmpdir) / "README.md"
        good_path2.write_text(DEMO_GOOD_MD, encoding="utf-8")
        result_bp = bp_linter.lint_file(good_path2)
        report_bp = bp_linter.build_report([result_bp], build_protocol=True)
        print(bp_linter.reporter.format_text(report_bp))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def list_rules() -> None:
    """Print all lint rules."""
    rules = [
        ("MD001", SEVERITY_ERROR,   "Heading levels must increment by one (no skips)"),
        ("MD002", SEVERITY_ERROR,   "First heading must be H1"),
        ("MD003", SEVERITY_ERROR,   "No duplicate H1 headings"),
        ("MD004", SEVERITY_ERROR,   "Code blocks must be properly closed"),
        ("MD005", SEVERITY_ERROR,   "Tables must have header separator row"),
        ("MD006", SEVERITY_WARNING, "No empty sections (heading with no content)"),
        ("MD007", SEVERITY_WARNING, "No placeholder text (TODO/FIXME/TBD)"),
        ("MD008", SEVERITY_WARNING, "Images must have alt text"),
        ("MD009", SEVERITY_WARNING, "No trailing whitespace"),
        ("MD010", SEVERITY_INFO,    "Line length <= 120 characters"),
        ("MD011", SEVERITY_WARNING, "Internal links must resolve to existing headings"),
        ("MD012", SEVERITY_WARNING, "No more than 2 consecutive blank lines"),
        ("MD013", SEVERITY_INFO,    "List items should use consistent markers (- or *)"),
        ("MD014", SEVERITY_INFO,    "Bare URLs should use [text](url) format"),
        ("MD015", SEVERITY_ERROR,   "Emphasis markers must close properly"),
        ("MD016", SEVERITY_WARNING, "No tab characters (use spaces)"),
        ("MD017", SEVERITY_INFO,    "Avoid raw HTML tags in Markdown"),
        ("MD018", SEVERITY_INFO,    "Fenced code blocks should specify language"),
        ("MD019", SEVERITY_WARNING, "Required sections must be present (configurable)"),
    ]
    bp_rules = [
        ("BP001", SEVERITY_ERROR,   f"README must be >= {BP_MIN_README_LINES} lines"),
        ("BP002", SEVERITY_ERROR,   f"EXAMPLES.md must have >= {BP_MIN_EXAMPLES_COUNT} code blocks"),
        ("BP003", SEVERITY_WARNING, "Credits section must mention Logan Smith / Metaphy LLC"),
        ("BP004", SEVERITY_ERROR,   "README must have Installation section"),
        ("BP005", SEVERITY_ERROR,   "README must have Usage section"),
        ("BP006", SEVERITY_ERROR,   "README must have Examples section"),
        ("BP007", SEVERITY_ERROR,   "No TODO/FIXME/TBD placeholders in any documentation file"),
    ]

    print(f"{TOOL_NAME} v{VERSION} - Rule Reference")
    print("=" * 70)
    print(f"\n{'Standard Rules (19)':}")
    print(f"{'ID':<8} {'Severity':<10} {'Description'}")
    print("-" * 70)
    for rule_id, severity, desc in rules:
        print(f"{rule_id:<8} {severity:<10} {desc}")

    print(f"\n{'Build Protocol Rules (7) [--build-protocol flag]':}")
    print(f"{'ID':<8} {'Severity':<10} {'Description'}")
    print("-" * 70)
    for rule_id, severity, desc in bp_rules:
        print(f"{rule_id:<8} {severity:<10} {desc}")


def cmd_check(args) -> int:
    """Check command: lint file or directory."""
    path = Path(args.path)

    if not path.exists():
        print(f"Error: Path not found: {path}", file=sys.stderr)
        return 2

    linter = MarkdownLinter(
        build_protocol=args.build_protocol,
        disabled_rules=args.disable or [],
    )

    if path.is_file():
        results = [linter.lint_file(path)]
    elif path.is_dir():
        results = linter.lint_directory(path)
        if not results:
            print(f"No Markdown files found in: {path}")
            return 0
    else:
        print(f"Error: Not a file or directory: {path}", file=sys.stderr)
        return 2

    report = linter.build_report(results, build_protocol=args.build_protocol)

    # Format output
    fmt = getattr(args, "format", "text")
    if fmt == "json":
        print(linter.reporter.format_json(report))
    elif fmt == "markdown":
        print(linter.reporter.format_markdown(report))
    elif fmt == "summary":
        print(linter.reporter.format_summary(report))
    else:
        print(linter.reporter.format_text(report))

    # Save report to file if requested
    if hasattr(args, "output") and args.output:
        out_path = Path(args.output)
        out_path.write_text(
            linter.reporter.format_json(report) if fmt == "json"
            else linter.reporter.format_markdown(report) if fmt == "markdown"
            else linter.reporter.format_text(report),
            encoding="utf-8"
        )
        print(f"\nReport saved to: {out_path}")

    # Exit code logic
    if hasattr(args, "exit_on_error") and args.exit_on_error and report.total_errors > 0:
        return 1
    if hasattr(args, "threshold") and args.threshold is not None:
        if report.overall_score < args.threshold:
            if fmt not in ("json", "markdown", "summary"):
                print(f"\nFAIL: Score {report.overall_score:.1f} < threshold {args.threshold}")
            return 1

    return 0


def cmd_fix(args) -> int:
    """Fix command: auto-fix safe issues."""
    path = Path(args.path)

    if not path.exists():
        print(f"Error: Path not found: {path}", file=sys.stderr)
        return 2

    linter = MarkdownLinter()

    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = sorted(path.rglob("*.md"))
    else:
        print(f"Error: Not a file or directory: {path}", file=sys.stderr)
        return 2

    total_fixes = 0
    for f in files:
        result = linter.lint_file(f)
        count, descriptions = linter.fixer.fix(f, result.issues)
        if count > 0:
            print(f"{f}: Applied {count} fix(es)")
            for desc in descriptions:
                print(f"  - {desc}")
            total_fixes += count

    if total_fixes == 0:
        print("No auto-fixable issues found.")
    else:
        print(f"\nTotal: {total_fixes} fix(es) applied")
    return 0


def cmd_summary(args) -> int:
    """Summary command: one-line output per file."""
    path = Path(args.path)
    if not path.exists():
        print(f"Error: Path not found: {path}", file=sys.stderr)
        return 2

    linter = MarkdownLinter(build_protocol=getattr(args, "build_protocol", False))

    if path.is_file():
        results = [linter.lint_file(path)]
    elif path.is_dir():
        results = linter.lint_directory(path)
    else:
        return 2

    for r in results:
        print(f"{r.file_path}: {r.score:.1f}/100 [{r.grade}] "
              f"({r.error_count} errors, {r.warning_count} warnings, {r.info_count} infos)")

    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="markdownlint",
        description=f"{TOOL_NAME} v{VERSION} - Markdown Quality Analyzer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  markdownlint check README.md
  markdownlint check . --build-protocol
  markdownlint check README.md --format json --threshold 80
  markdownlint fix README.md
  markdownlint summary .
  markdownlint list-rules
  markdownlint demo
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # check command
    check_p = subparsers.add_parser("check", help="Lint Markdown file(s)")
    check_p.add_argument("path", help="File or directory to check")
    check_p.add_argument("--build-protocol", action="store_true",
                         help="Enable Build Protocol compliance checks")
    check_p.add_argument("--format", choices=["text", "json", "markdown", "summary"],
                         default="text", help="Output format (default: text)")
    check_p.add_argument("--threshold", type=float, default=None,
                         help="Exit 1 if score < threshold (0-100)")
    check_p.add_argument("--exit-on-error", action="store_true",
                         help="Exit 1 if any ERRORs found")
    check_p.add_argument("--disable", nargs="+", metavar="RULE",
                         help="Disable specific rules (e.g., --disable MD010 MD014)")
    check_p.add_argument("--output", "-o", help="Save report to file")

    # fix command
    fix_p = subparsers.add_parser("fix", help="Auto-fix safe issues (trailing whitespace, blank lines)")
    fix_p.add_argument("path", help="File or directory to fix")

    # summary command
    sum_p = subparsers.add_parser("summary", help="One-line summary per file")
    sum_p.add_argument("path", help="File or directory to summarize")
    sum_p.add_argument("--build-protocol", action="store_true")

    # list-rules command
    subparsers.add_parser("list-rules", help="Show all lint rules")

    # demo command
    subparsers.add_parser("demo", help="Run demo on built-in sample documents")

    # version command
    subparsers.add_parser("version", help="Show version")

    return parser


def main() -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 2

    if args.command == "check":
        return cmd_check(args)
    elif args.command == "fix":
        return cmd_fix(args)
    elif args.command == "summary":
        return cmd_summary(args)
    elif args.command == "list-rules":
        list_rules()
        return 0
    elif args.command == "demo":
        run_demo()
        return 0
    elif args.command == "version":
        print(f"{TOOL_NAME} v{VERSION}")
        print(f"Built by: {BUILDER}")
        print(f"For: {OWNER}")
        print(f"Build date: {BUILD_DATE}")
        return 0
    else:
        parser.print_help()
        return 2


if __name__ == "__main__":
    sys.exit(main())
