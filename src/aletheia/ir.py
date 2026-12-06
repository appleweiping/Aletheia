"""Stage 1A: Provenance-Bound Epistemic Intermediate Representation (IR).

Parses Markdown wiki pages into content-addressed `PageIR` objects containing:
  - Heading-scoped `SectionSpan` blocks with line ranges and SHA-256 digests
  - Structured `ClaimRecord` statements with epistemic confidence markers
    (`EXTRACTED`, `INFERRED`, `AMBIGUOUS`, `UNVERIFIED`), linked subject targets,
    polarity (`+1` affirmative / `-1` negative / `0` neutral), and numeric values
  - Explicit `TypedEdge` semantic relations (`supports`, `contradicts`,
    `supersedes`, `superseded-by`, `extends`, `compares`, `depends-on`,
    `derived-from`) alongside standard `[[wikilink]]` mentions
  - Strict physical confinement inside public `wiki/` (never traversing symlinks,
    NTFS junctions, or `..` escapes).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

from .config import CONFIDENCE_TAXONOMY_SCORES, parse_confidence_value

WIKI_EXCLUDE_DIRS: frozenset[str] = frozenset({"_templates"})
WIKI_EXCLUDE_STEMS: frozenset[str] = frozenset({"knowledge-graph"})

LINK_RE = re.compile(r"\[\[(.+?)\]\]")
RELATION_WORDS = (
    "supersedes",
    "superseded-by",
    "supports",
    "contradicts",
    "compares",
    "extends",
    "depends-on",
    "derived-from",
)
RELATION_RE = re.compile(
    r"(?i)\b("
    + "|".join(w.replace("-", "[ -]?") for w in RELATION_WORDS)
    + r")\b[\s:>\-]*\[\[(.+?)\]\]"
)
FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
TOKEN_RE = re.compile(r"[\w+\-/]+", re.UNICODE)
CJK_SEQ_RE = re.compile(r"[\u3400-\u9fff]+")

CLAIM_LINE_RE = re.compile(
    r"^\s*(?:[-*+]\s+|\d+\.\s+)?\*{0,2}(EXTRACTED|INFERRED|AMBIGUOUS|UNVERIFIED)\*{0,2}\s*[:：\-—]\s*(.+)$",
    re.IGNORECASE,
)
INLINE_CLAIM_TAG_RE = re.compile(
    r"\[(EXTRACTED|INFERRED|AMBIGUOUS|UNVERIFIED)\]",
    re.IGNORECASE,
)
NEGATION_RE = re.compile(
    r"(?i)\b(not|never|no|none|cannot|can't|fails?|failed|broken|invalid|false|degrades?|worse|harmful|unsafe|forbid\w*|prohibit\w*|reject\w*)\b"
    r"|(?:不能|不可|禁止|失败|无效|错误|并非|未)"
)
NUMERIC_METRIC_RE = re.compile(
    r"(?<![A-Za-z0-9_])([+-]?\d+(?:\.\d+)?)\s*(%|ms|s|kb|mb|gb|x|×|tokens?|chars?|days?|k)?\b",
    re.IGNORECASE,
)
STOPWORDS: frozenset[str] = frozenset(
    {
        "an", "as", "at", "be", "by", "do", "if", "in", "is", "it", "no", "of",
        "on", "or", "so", "to", "up", "we", "he", "me", "my", "us", "am",
        "the", "and", "for", "with", "that", "this", "from", "into", "are",
        "was", "were", "have", "has", "had", "not", "but", "you", "your",
        "can", "will", "should", "may", "when", "where", "what", "which",
        "who", "how", "why", "its", "their", "our", "than", "then", "also",
        "only", "more", "most", "some", "such", "each", "other", "over",
        "under", "between", "through", "about", "after", "before", "while",
        "use", "used", "using", "page", "pages", "wiki", "all", "any", "out",
        "one", "two", "new", "via", "per", "set", "non",
    }
)


@dataclass
class SectionSpan:
    heading: str
    level: int
    start_line: int
    end_line: int
    char_count: int
    sha256: str


@dataclass
class ClaimRecord:
    claim_id: str
    epistemic_status: str
    confidence: float
    statement: str
    section: str
    line: int
    subjects: list[str]
    polarity: int  # +1 affirmative, -1 negative/refuting, 0 neutral
    numerics: list[str]
    span_sha256: str


@dataclass
class TypedEdge:
    relation: str
    target: str
    resolved_target: str | None = None
    line: int = 0


@dataclass
class PageIR:
    id: str
    legacy_id: str
    title: str
    type: str
    path: str
    status: str
    created: str | None
    updated: str | None
    last_confirmed: str | None
    confidence: float | None
    confidence_label: str | None
    superseded_by: str | None
    tags: list[str]
    aliases: list[str]
    headings: list[str]
    links: list[str]
    resolved_links: list[str]
    backlinks: list[str]
    typed_links: list[dict]
    sections: list[SectionSpan]
    claims: list[ClaimRecord]
    has_counterpoints: bool
    word_count: int
    source_pages: list[str]
    source_files: list[str]
    content_sha256: str
    merkle_sha256: str
    body_preview: str
    field_terms: dict[str, dict[str, int]] = field(default_factory=dict)

    def to_catalog_dict(self) -> dict:
        data: dict[str, object] = {
            "id": self.id,
            "legacy_id": self.legacy_id,
            "title": self.title,
            "type": self.type,
            "path": self.path,
            "status": self.status,
            "has_counterpoints": self.has_counterpoints,
            "word_count": self.word_count,
            "content_sha256": self.content_sha256,
            "merkle_sha256": self.merkle_sha256,
            "body_preview": self.body_preview,
            "tags": self.tags,
            "aliases": self.aliases,
            "headings": self.headings[:24],
            "links": self.links,
            "resolved_links": self.resolved_links,
            "backlinks": self.backlinks,
            "source_pages": self.source_pages,
            "source_files": self.source_files,
        }
        if self.created:
            data["created"] = self.created
        if self.updated:
            data["updated"] = self.updated
        if self.last_confirmed:
            data["last_confirmed"] = self.last_confirmed
        if self.confidence is not None:
            data["confidence"] = self.confidence
            data["confidence_label"] = self.confidence_label
        if self.superseded_by:
            data["superseded_by"] = self.superseded_by
        if self.sections:
            data["sections"] = [
                {
                    "h": s.heading[:80],
                    "l": [s.start_line, s.end_line],
                    "sha": s.sha256[:16],
                }
                for s in self.sections[:32]
            ]
        if self.typed_links:
            data["typed_links"] = self.typed_links
        if self.claims:
            data["claims"] = [asdict(c) for c in self.claims[:24]]
        if self.field_terms:
            data["field_terms"] = self.field_terms
        return data


def resolve_root(root: str | Path = ".") -> Path:
    return Path(root).resolve()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""


def read_text_with_digest(path: Path) -> tuple[str, str]:
    decoded = path.read_bytes().decode("utf-8", errors="ignore")
    normalized = decoded.replace("\r\n", "\n").replace("\r", "\n")
    return normalized, hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_iso_date(value: object) -> dt.date | None:
    if not value:
        return None
    text = str(value).strip()[:10]
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def resolve_public_wiki_path(root: Path, relative_path: object) -> Path | None:
    """Resolve a relative path strictly inside public `wiki/` (no escapes or symlinks)."""
    if not isinstance(relative_path, str) or not relative_path.strip():
        return None
    try:
        root_resolved = Path(root).resolve()
        wiki_root = (root_resolved / "wiki").resolve(strict=True)
        raw_candidate = root_resolved / relative_path
        # Reject any symlink component along the path inside wiki/
        check = raw_candidate
        while check != root_resolved and len(check.parts) > len(root_resolved.parts):
            if check.is_symlink() or getattr(os.path, "isjunction", lambda _p: False)(str(check)):
                return None
            check = check.parent
        candidate = raw_candidate.resolve(strict=True)
        candidate.relative_to(wiki_root)
    except (OSError, RuntimeError, ValueError):
        return None
    if candidate.suffix.casefold() != ".md" or not candidate.is_file():
        return None
    return candidate


def iter_public_wiki_pages(root: Path) -> Iterable[Path]:
    """Yield canonical public `.md` pages without following symlinks or junctions."""
    root = Path(root).resolve()
    wiki_dir = root / "wiki"
    try:
        wiki_root = wiki_dir.resolve(strict=True)
    except (OSError, RuntimeError):
        return

    is_junction = getattr(os.path, "isjunction", lambda _path: False)
    stack = [wiki_root]
    seen: set[Path] = set()
    while stack:
        current = stack.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name.casefold())
        except OSError:
            continue
        subdirs: list[Path] = []
        for entry in entries:
            physical = Path(entry.path)
            try:
                if entry.is_symlink() or is_junction(entry.path):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in WIKI_EXCLUDE_DIRS and not entry.name.startswith("."):
                        physical.relative_to(wiki_root)
                        subdirs.append(physical)
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
                if physical.suffix.casefold() != ".md" or physical.stem in WIKI_EXCLUDE_STEMS:
                    continue
                relative = physical.relative_to(wiki_root)
            except (OSError, RuntimeError, ValueError):
                continue
            if physical in seen or any(part in WIKI_EXCLUDE_DIRS for part in relative.parts):
                continue
            seen.add(physical)
            yield wiki_dir / relative
        stack.extend(reversed(subdirs))


def parse_frontmatter(text: str) -> dict[str, object]:
    match = FRONTMATTER_RE.match(text.lstrip("\ufeff"))
    if not match:
        return {}
    raw = match.group(1)
    data: dict[str, object] = {}
    current_key: str | None = None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z0-9_-]+:\s*$", line):
            current_key = line.split(":", 1)[0].strip()
            data[current_key] = []
            continue
        if (
            line.lstrip().startswith("- ")
            and current_key
            and isinstance(data.get(current_key), list)
        ):
            item_val = line.lstrip()[2:].strip().strip('"').strip("'")
            data[current_key].append(item_val)  # type: ignore[union-attr]
            continue
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            current_key = key.strip()
            val = value.strip()
            if val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                data[current_key] = (
                    [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
                    if inner
                    else []
                )
            else:
                data[current_key] = val.strip('"').strip("'")
    return data


def body_without_frontmatter(text: str) -> tuple[str, int]:
    """Return `(body_text, body_start_line_1_indexed)`."""
    clean = text.lstrip("\ufeff")
    match = FRONTMATTER_RE.match(clean)
    if not match:
        return clean, 1
    prefix = clean[: match.end()]
    return clean[match.end() :], prefix.count("\n") + 1


def infer_type_from_path(path: Path) -> str:
    parent = path.parent.name
    mapping = {
        "entities": "entity",
        "concepts": "concept",
        "topics": "topic",
        "sources": "source",
        "analyses": "analysis",
        "comparisons": "comparison",
        "queries": "query",
        "sessions": "synthesis",
        "synthesis": "synthesis",
        "timelines": "timeline",
    }
    if path.parent.parent.name == "entities":
        return "entity"
    if path.parent.parent.name == "sources":
        return "source"
    return mapping.get(parent, "overview")


def canonical_page_id(root: Path, path: Path) -> str:
    return path.relative_to(root / "wiki").with_suffix("").as_posix()


def tokenize(text: str, *, drop_stopwords: bool = False) -> list[str]:
    """Hybrid Unicode word + CJK character/bigram tokenizer for deterministic BM25F."""
    lowered = text.casefold()
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(lowered):
        cleaned = raw.strip("-_+/")
        if not cleaned:
            continue
        if CJK_SEQ_RE.search(cleaned):
            for seq in CJK_SEQ_RE.findall(cleaned):
                if len(seq) == 1:
                    tokens.append(seq)
                else:
                    tokens.extend(seq[i : i + 2] for i in range(len(seq) - 1))
                    tokens.extend(list(seq))
            non_cjk = CJK_SEQ_RE.sub(" ", cleaned).split()
            for part in non_cjk:
                if len(part) >= 2 and (not drop_stopwords or part not in STOPWORDS):
                    tokens.append(part)
        else:
            if len(cleaned) >= 2 and (not drop_stopwords or cleaned not in STOPWORDS):
                tokens.append(cleaned)
            if "/" in cleaned or "-" in cleaned:
                for sub in re.split(r"[-/]+", cleaned):
                    if len(sub) >= 2 and (not drop_stopwords or sub not in STOPWORDS):
                        tokens.append(sub)
    return tokens


def _as_str_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def extract_sections(body: str, start_line_offset: int = 1) -> list[SectionSpan]:
    lines = body.splitlines()
    if not lines:
        return []
    spans: list[SectionSpan] = []
    cur_heading = "Introduction"
    cur_level = 1
    cur_start = start_line_offset
    buf: list[str] = []

    def _flush(end_line: int) -> None:
        joined = "\n".join(buf).strip()
        if not joined:
            return
        digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()
        spans.append(
            SectionSpan(
                heading=cur_heading,
                level=cur_level,
                start_line=cur_start,
                end_line=max(cur_start, end_line),
                char_count=len(joined),
                sha256=digest,
            )
        )

    for idx, line in enumerate(lines):
        lineno = start_line_offset + idx
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m:
            _flush(lineno - 1)
            cur_level = len(m.group(1))
            cur_heading = m.group(2).strip()
            cur_start = lineno
            buf = []
        else:
            buf.append(line)
    _flush(start_line_offset + len(lines) - 1)
    return spans


def extract_claims(
    page_id: str,
    body: str,
    start_line_offset: int = 1,
    default_subjects: list[str] | None = None,
) -> list[ClaimRecord]:
    claims: list[ClaimRecord] = []
    current_section = "Introduction"
    fallback_subjects = list(default_subjects or [])[:3]

    for idx, line in enumerate(body.splitlines()):
        lineno = start_line_offset + idx
        hm = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if hm:
            current_section = hm.group(1).strip()
            continue

        status_label: str | None = None
        statement: str | None = None
        m = CLAIM_LINE_RE.match(line)
        if m:
            status_label = m.group(1).upper()
            statement = m.group(2).strip()
        else:
            im = INLINE_CLAIM_TAG_RE.search(line)
            if im:
                status_label = im.group(1).upper()
                statement = INLINE_CLAIM_TAG_RE.sub("", line).lstrip("-*+0123456789. ").strip()

        if not status_label or not statement or len(statement) < 8:
            continue

        linked = [
            target.split("|", 1)[0].strip()
            for target in LINK_RE.findall(statement)
            if target.split("|", 1)[0].strip()
        ]
        subjects = linked if linked else fallback_subjects
        polarity = -1 if NEGATION_RE.search(statement) else 1
        numerics = [
            f"{val}{unit.lower()}" if unit else val
            for val, unit in NUMERIC_METRIC_RE.findall(statement)
            if not (len(val) == 4 and val.startswith("20") and not unit)  # skip bare years
        ][:6]
        span_hash = hashlib.sha256(
            f"{page_id}:{lineno}:{statement}".encode("utf-8")
        ).hexdigest()[:16]
        claims.append(
            ClaimRecord(
                claim_id=f"{page_id}#C{len(claims) + 1}",
                epistemic_status=status_label,
                confidence=CONFIDENCE_TAXONOMY_SCORES.get(status_label, 0.5),
                statement=statement[:400],
                section=current_section,
                line=lineno,
                subjects=subjects,
                polarity=polarity,
                numerics=numerics,
                span_sha256=span_hash,
            )
        )
    return claims


def sanitize_public_provenance(values: object) -> tuple[list[str], int]:
    """Filter provenance entries so workstation/private paths & URL secrets never leak."""
    safe: list[str] = []
    redacted = 0
    for raw in values if isinstance(values, list) else []:
        if not isinstance(raw, str) or not raw.strip():
            redacted += 1
            continue
        value = raw.strip()
        parsed = urlsplit(value)
        if parsed.scheme.casefold() in {"http", "https"}:
            if parsed.hostname and parsed.username is None and parsed.password is None:
                clean_url = urlunsplit(
                    (parsed.scheme.casefold(), parsed.netloc, parsed.path, "", "")
                )
                if clean_url not in safe:
                    safe.append(clean_url)
                continue
            redacted += 1
            continue

        normalized = value.replace("\\", "/")
        folded = normalized.casefold()
        path = PurePosixPath(normalized)
        unsafe = (
            normalized.startswith(("/", "//", "~"))
            or bool(re.match(r"(?i)^[a-z]:", normalized))
            or (path.parts and ":" in path.parts[0])
            or ".." in path.parts
            or any(p.casefold() == "wiki-private" for p in path.parts)
            or any(p.casefold().startswith("private-") for p in path.parts)
            or "raw/private-" in folded
        )
        if unsafe:
            redacted += 1
            continue
        clean = path.as_posix()
        if clean not in safe:
            safe.append(clean)
    return safe, redacted


def _term_counts(tokens: Iterable[str], cap_unique: int = 220) -> dict[str, int]:
    counts: dict[str, int] = {}
    for tok in tokens:
        counts[tok] = counts.get(tok, 0) + 1
    if len(counts) <= cap_unique:
        return counts
    top_items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:cap_unique]
    return dict(top_items)


def parse_page_ir(
    root: Path,
    path: Path,
    *,
    text: str | None = None,
    content_sha256: str | None = None,
    include_field_terms: bool = True,
) -> PageIR:
    """Compile a single Markdown page into a `PageIR` node."""
    root = Path(root).resolve()
    if text is None:
        text, content_sha256 = read_text_with_digest(path)
    elif content_sha256 is None:
        content_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()

    clean_text = text.lstrip("\ufeff")
    fm = parse_frontmatter(clean_text)
    body, body_start_line = body_without_frontmatter(clean_text)
    compact_body = re.sub(r"\s+", " ", body).strip()

    page_id = canonical_page_id(root, path)
    legacy_id = path.stem
    headings = [
        re.sub(r"^#+\s*", "", line).strip()
        for line in body.splitlines()
        if re.match(r"^#{1,6}\s+", line)
    ]
    title = str(fm.get("title") or (headings[0] if headings else legacy_id)).strip()
    page_type = str(fm.get("type") or infer_type_from_path(path)).strip()
    status = str(fm.get("status") or "active").strip()

    created = str(fm["created"]).strip()[:10] if fm.get("created") else None
    updated = str(fm["updated"]).strip()[:10] if fm.get("updated") else None
    last_confirmed = (
        str(fm["last_confirmed"]).strip()[:10] if fm.get("last_confirmed") else None
    )
    conf_score, conf_label = parse_confidence_value(fm.get("confidence"))
    superseded_by = (
        str(fm["superseded_by"]).strip() if fm.get("superseded_by") else None
    )

    tags = _as_str_list(fm.get("tags"))
    aliases = _as_str_list(fm.get("aliases"))
    source_pages = _as_str_list(fm.get("source_pages"))
    source_files = _as_str_list(fm.get("source_files"))

    # Strip fenced code blocks and inline code spans before parsing wikilinks
    prose_body = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    prose_body = re.sub(r"`[^`\n]+`", "", prose_body)

    links: list[str] = []
    for raw_target in LINK_RE.findall(prose_body):
        target = raw_target.split("|", 1)[0].split("#", 1)[0].strip()
        if not target:
            continue
        if target.endswith((".base", ".canvas")) and (root / "wiki" / target).is_file():
            continue
        links.append(target)

    typed_links: list[dict] = []
    for rel_match in RELATION_RE.finditer(prose_body):
        relation = re.sub(r"\s+", "-", rel_match.group(1).lower())
        rel_target = rel_match.group(2).split("|", 1)[0].split("#", 1)[0].strip()
        if rel_target:
            typed_links.append({"relation": relation, "target": rel_target})
    if superseded_by:
        typed_links.append({"relation": "superseded-by", "target": superseded_by})

    sections = extract_sections(body, start_line_offset=body_start_line)
    claims = extract_claims(
        page_id,
        body,
        start_line_offset=body_start_line,
        default_subjects=[page_id],
    )
    has_counterpoints = any(
        "counterpoint" in h.casefold()
        or "gap" in h.casefold()
        or "limitation" in h.casefold()
        or "反方" in h
        or "局限" in h
        for h in headings
    )
    words = len(re.findall(r"\S+", body))

    field_terms: dict[str, dict[str, int]] = {}
    if include_field_terms:
        title_toks = tokenize(f"{title} {legacy_id} {' '.join(aliases)}")
        tag_toks = tokenize(" ".join(tags))
        heading_toks = tokenize(" ".join(headings))
        claim_toks = tokenize(" ".join(c.statement for c in claims))
        body_toks = tokenize(body, drop_stopwords=True)
        field_terms = {
            "t": _term_counts(title_toks, cap_unique=48),
            "g": _term_counts(tag_toks, cap_unique=32),
            "h": _term_counts(heading_toks, cap_unique=64),
            "c": _term_counts(claim_toks, cap_unique=80),
            "b": _term_counts(body_toks, cap_unique=120),
        }
        field_terms = {k: v for k, v in field_terms.items() if v}

    rel_path = path.relative_to(root).as_posix()
    return PageIR(
        id=page_id,
        legacy_id=legacy_id,
        title=title,
        type=page_type,
        path=rel_path,
        status=status,
        created=created,
        updated=updated,
        last_confirmed=last_confirmed,
        confidence=conf_score,
        confidence_label=conf_label,
        superseded_by=superseded_by,
        tags=tags,
        aliases=aliases,
        headings=headings,
        links=links,
        resolved_links=[],
        backlinks=[],
        typed_links=typed_links,
        sections=sections,
        claims=claims,
        has_counterpoints=has_counterpoints,
        word_count=words,
        source_pages=source_pages,
        source_files=source_files,
        content_sha256=content_sha256,
        merkle_sha256=content_sha256,
        body_preview=compact_body[:280],
        field_terms=field_terms,
    )
