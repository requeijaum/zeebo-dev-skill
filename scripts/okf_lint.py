#!/usr/bin/env python3
"""Bundle profile lint: stricter house checks on top of OKF v0.3 (not the official validator).

Requires PyYAML (`python3 -m pip install pyyaml`). No network, no third-party deps beyond YAML.
This checks frontmatter fields, actor syntax, relative links, indexes, log and SKILL.md shape;
it does not replace the official validator, semantic review or `verified` human sign-off.
Exit code 0 = no errors (warnings may still be reported).
"""
from __future__ import annotations

import datetime as _dt
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - environment guard
    sys.exit("PyYAML is required: python3 -m pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
RESERVED = {"index.md", "log.md"}
NON_CONCEPTS = {"SKILL.md", "README.md", "AGENTS.md", "CLAUDE.md", "NOTICE.md", "CONTRIBUTING.md"}
ALLOWED_LICENSES = {"MIT", "CC-BY-4.0", "CC-BY-SA-4.0", "GPL-2.0-or-later", "GPL-3.0-or-later", "Apache-2.0"}
TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2}))?$"
)
WIKILINK_RE = re.compile(r"\[\[[^\]]+\]\]")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
DATE_HEADING_RE = re.compile(r"^## (\d{4}-\d{2}-\d{2})$")
ACTOR_RE = re.compile(r"^[A-Za-z0-9_.-]+(?::|/)[A-Za-z0-9_.-]+$")
URL_RE = re.compile(r"^https?://\S+$")

errors: list[str] = []
warnings: list[str] = []
concepts: list[tuple[Path, dict]] = []
link_count = 0


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def err(where: str, message: str) -> None:
    errors.append(f"{where}: {message}")


def warn(where: str, message: str) -> None:
    warnings.append(f"{where}: {message}")


def split_frontmatter(text: str) -> tuple[dict | None, str]:
    """Return (frontmatter mapping or None, body). Raises ValueError on malformed block."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("frontmatter starts with --- but has no closing ---")
    raw = text[4:end]
    body = text[end + 5 :]
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a YAML mapping")
    return data, body


def is_timestamp(value: object) -> bool:
    if isinstance(value, (_dt.date, _dt.datetime)):
        return True
    return isinstance(value, str) and bool(TIMESTAMP_RE.match(value))


def strip_code(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return re.sub(r"`[^`]*`", "", text)


def iter_links(text: str):
    for match in LINK_RE.finditer(strip_code(text)):
        target = match.group(1).strip().strip("<>")
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target = target.split("#", 1)[0].split("?", 1)[0].strip()
        if target:
            yield target


def resolve_link(source_file: Path, target: str) -> Path:
    if target.startswith("/"):
        return ROOT / target.lstrip("/")
    return source_file.parent / target


def check_bundle_root() -> None:
    index = ROOT / "index.md"
    if not index.exists():
        err("index.md", "missing bundle root index.md")
        return
    try:
        fm, _ = split_frontmatter(index.read_text(encoding="utf-8"))
    except ValueError as exc:
        err("index.md", str(exc))
        return
    if not fm:
        err("index.md", "bundle root index.md has no metadata frontmatter")
        return
    if str(fm.get("okf_version")) != "0.3":
        err("index.md", f"okf_version must be \"0.3\" (got {fm.get('okf_version')!r})")
    for key in ("title", "description", "license"):
        if not fm.get(key):
            warn("index.md", f"bundle metadata lacks {key}")
    if fm.get("license") and fm["license"] not in ALLOWED_LICENSES:
        warn("index.md", f"unexpected license value: {fm['license']!r}")


def check_log() -> None:
    log = ROOT / "log.md"
    if not log.exists():
        err("log.md", "missing log.md")
        return
    text = log.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        err("log.md", "log.md must not have frontmatter (OKF v0.3 §9)")
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    if not headings:
        warn("log.md", "no date headings")
    for heading in headings:
        if not DATE_HEADING_RE.match(heading):
            err("log.md", f"date heading is not ## YYYY-MM-DD: {heading!r}")
    dates = [m.group(1) for h in headings if (m := DATE_HEADING_RE.match(h))]
    if dates != sorted(dates, reverse=True):
        err("log.md", "date headings must be newest first")


def check_skill(path: Path, fm: dict | None, body: str) -> None:
    where = rel(path)
    if not fm:
        err(where, "SKILL.md has no frontmatter")
        return
    for key in ("name", "description", "version", "author", "license", "platforms"):
        if not fm.get(key):
            err(where, f"missing required skill field {key}")
    if fm.get("name") != "zeebo-dev":
        err(where, f"name must be 'zeebo-dev' (got {fm.get('name')!r})")
    desc = fm.get("description", "")
    if not isinstance(desc, str):
        err(where, "description must be a string")
    else:
        if len(desc) > 60:
            err(where, f"description has {len(desc)} chars (Hermes limit 60): {desc!r}")
        if not desc.endswith("."):
            err(where, "description must be one sentence ending with a period")
        if ":" in desc:
            warn(where, "description contains ':' — quote it in YAML")
    meta = fm.get("metadata") or {}
    hermes = meta.get("hermes") if isinstance(meta, dict) else None
    if not isinstance(hermes, dict):
        err(where, "missing metadata.hermes")
    else:
        if not hermes.get("tags"):
            warn(where, "metadata.hermes.tags is empty")
        if not hermes.get("related_skills"):
            warn(where, "metadata.hermes.related_skills is empty")
    headings = re.findall(r"^## (.+)$", body, flags=re.M)
    required = ["When to Use", "Prerequisites", "How to Run", "Quick Reference",
                "Procedure", "Pitfalls", "Verification"]
    positions = []
    for name in required:
        if name not in headings:
            err(where, f"missing standard section ## {name}")
        else:
            positions.append(headings.index(name))
    if positions and positions != sorted(positions):
        err(where, "standard sections are out of order")
    if len(body.splitlines()) > 500:
        warn(where, f"body has {len(body.splitlines())} lines (>500; prefer references/)")
    if WIKILINK_RE.search(body):
        err(where, "Obsidian wikilinks are not OKF; use Markdown links")


def check_concept_fm(path: Path, fm: dict) -> None:
    where = rel(path)
    if not isinstance(fm.get("type"), str) or not fm["type"].strip():
        err(where, "concept has no non-empty frontmatter type")
    for key in ("title", "description", "tags", "status", "generated", "sources"):
        if key not in fm or fm[key] in (None, "", []):
            err(where, f"concept missing recommended/required field {key}")
    if fm.get("status") not in ("draft", "stable", "deprecated"):
        err(where, f"invalid status: {fm.get('status')!r}")
    tags = fm.get("tags")
    if not isinstance(tags, list) or not all(isinstance(t, str) and t for t in tags):
        err(where, "tags must be a non-empty list of strings")
    gen = fm.get("generated")
    if not isinstance(gen, dict) or not gen.get("by") or not is_timestamp(gen.get("at")):
        err(where, "generated must be { by, at } with valid RFC 3339 timestamp")
    elif not ACTOR_RE.match(str(gen["by"])):
        err(where, f"generated.by is not a valid actor (<scheme>:<id> or <tool>/<model>): {gen['by']!r}")
    if "verified" in fm:
        verified = fm["verified"]
        entries = verified if isinstance(verified, list) else [verified]
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("by") or not is_timestamp(entry.get("at")):
                err(where, "verified entries must be { by, at } with valid timestamps")
            elif not ACTOR_RE.match(str(entry["by"])):
                err(where, f"verified.by is not a valid actor: {entry['by']!r}")
            elif not str(entry["by"]).startswith("human:"):
                warn(where, "verified by a non-human actor gives machine-confirmed, not human-reviewed")
    if "stale_after" in fm and not is_timestamp(fm["stale_after"]):
        err(where, "stale_after must be a valid RFC 3339 timestamp")
    sources = fm.get("sources")
    if not isinstance(sources, list):
        err(where, "sources must be a list")
    else:
        ids: set[str] = set()
        for i, src in enumerate(sources):
            if not isinstance(src, dict):
                err(where, f"sources[{i}] is not a mapping")
                continue
            resource = src.get("resource")
            if not resource:
                err(where, f"sources[{i}] has no resource")
            elif isinstance(resource, str) and resource.startswith(("http://", "https://")) and not URL_RE.match(resource):
                err(where, f"sources[{i}].resource is not a clean URL: {resource!r}")
            if "author" in src and not ACTOR_RE.match(str(src["author"])):
                err(where, f"sources[{i}].author is not a valid actor: {src['author']!r}")
            sid = src.get("id")
            if sid:
                if sid in ids:
                    err(where, f"duplicate source id {sid!r}")
                ids.add(sid)
        body = path.read_text(encoding="utf-8")
        for label in re.findall(r"\[\^([^\]]+)\]", body):
            if label not in ids:
                warn(where, f"footnote [^{label}] has no matching sources[].id")


def check_indexes() -> None:
    listed: set[Path] = set()
    for index in (ROOT / "index.md", ROOT / "references" / "index.md"):
        if not index.exists():
            err(rel(index), "missing index.md")
            continue
        text = index.read_text(encoding="utf-8")
        if index.parent != ROOT:
            if text.startswith("---\n"):
                err(rel(index), "subdirectory index.md must not have frontmatter")
        if WIKILINK_RE.search(text):
            err(rel(index), "index uses Obsidian wikilinks; use Markdown links")
        for target in iter_links(text):
            path = (resolve_link(index, target)).resolve()
            listed.add(path)
    for path, _ in concepts:
        if path.resolve() not in listed:
            err(rel(path), "concept is not linked from root or references index.md")


def check_links(path: Path, text: str) -> None:
    global link_count
    where = rel(path)
    for target in iter_links(text):
        link_count += 1
        resolved = resolve_link(path, target)
        if not resolved.exists():
            err(where, f"broken relative link: {target!r} -> {resolved}")


def main() -> int:
    check_bundle_root()
    check_log()

    md_files = sorted(
        p for p in ROOT.rglob("*.md")
        if not any(part.startswith(".") for part in p.relative_to(ROOT).parts)
    )
    for path in md_files:
        where = rel(path)
        try:
            text = path.read_text(encoding="utf-8")
            fm, body = split_frontmatter(text)
        except ValueError as exc:
            err(where, str(exc))
            continue
        check_links(path, text)
        if path.name in RESERVED:
            if WIKILINK_RE.search(text):
                err(where, "uses Obsidian wikilinks; use Markdown links")
            continue
        if path.name == "SKILL.md":
            check_skill(path, fm, body)
            continue
        if path.name in NON_CONCEPTS:
            if path.name in ("README.md", "AGENTS.md", "CLAUDE.md"):
                # Allowed to be non-concepts; must not pretend to be a typed concept.
                if fm and fm.get("type"):
                    warn(where, "non-concept file has a type field; OKF would count it as a concept")
            continue
        if fm is None:
            warn(where, "markdown without frontmatter is skipped by OKF consumers")
        else:
            check_concept_fm(path, fm)
            if fm.get("type"):
                concepts.append((path, fm))

    check_indexes()

    print(f"OKF concepts: {len(concepts)}")
    print(f"relative links checked: {link_count}")
    if warnings:
        print(f"warnings: {len(warnings)}")
        for warning in warnings:
            print(f"  warning: {warning}")
    if errors:
        print(f"errors: {len(errors)}")
        for error in errors:
            print(f"  error: {error}")
        return 1
    print("errors: 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
