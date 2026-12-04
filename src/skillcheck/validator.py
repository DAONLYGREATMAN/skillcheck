"""Validation logic for Agent Skills directories."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import re
from typing import Any

import yaml

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED_NAMES = {"anthropic", "claude"}
FRONTMATTER_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)


@dataclass(frozen=True)
class Issue:
    level: str
    code: str
    message: str
    path: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _issue(level: str, code: str, message: str, path: Path) -> Issue:
    return Issue(level, code, message, str(path))


def validate_skill(skill_dir: str | Path, *, check_folder_name: bool = True) -> list[Issue]:
    """Return validation issues for one skill directory."""
    directory = Path(skill_dir)
    issues: list[Issue] = []
    if not directory.exists():
        return [_issue("error", "directory-missing", "Skill directory does not exist.", directory)]
    if not directory.is_dir():
        return [_issue("error", "not-a-directory", "Expected a skill directory.", directory)]

    skill_file = directory / "SKILL.md"
    if not skill_file.is_file():
        alternatives = [p.name for p in directory.iterdir() if p.is_file() and p.name.lower() == "skill.md"]
        hint = f" Found {alternatives[0]!r}; filename is case-sensitive." if alternatives else ""
        return [_issue("error", "skill-file-missing", "Required file SKILL.md was not found." + hint, skill_file)]

    try:
        content = skill_file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return [_issue("error", "invalid-encoding", "SKILL.md must be UTF-8 encoded.", skill_file)]
    except OSError as exc:
        return [_issue("error", "file-read-error", f"Could not read SKILL.md: {exc}", skill_file)]

    match = FRONTMATTER_RE.match(content)
    if not match:
        return [_issue("error", "frontmatter-missing", "Expected YAML frontmatter at the start, enclosed by --- lines.", skill_file)]

    try:
        metadata: Any = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        return [_issue("error", "frontmatter-invalid-yaml", f"Frontmatter is not valid YAML: {exc}", skill_file)]

    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        return [_issue("error", "frontmatter-not-mapping", "Frontmatter must be a YAML mapping of fields.", skill_file)]

    name = metadata.get("name")
    description = metadata.get("description")

    if not isinstance(name, str) or not name.strip():
        issues.append(_issue("error", "name-required", "Frontmatter field 'name' must be a non-empty string.", skill_file))
    else:
        if len(name) > 64:
            issues.append(_issue("error", "name-too-long", "Skill name must be 64 characters or fewer.", skill_file))
        if not NAME_RE.fullmatch(name):
            issues.append(_issue("error", "name-format", "Skill name must use lowercase letters, digits, and single hyphens only.", skill_file))
        if name in RESERVED_NAMES:
            issues.append(_issue("error", "name-reserved", f"Skill name {name!r} is reserved and cannot be used.", skill_file))
        if "<" in name or ">" in name:
            issues.append(_issue("error", "name-xml-tags", "Skill name must not contain XML-like angle brackets.", skill_file))
        if check_folder_name and NAME_RE.fullmatch(name) and directory.name != name:
            issues.append(_issue("warning", "folder-name-mismatch", f"Folder is named {directory.name!r}, while frontmatter name is {name!r}.", skill_file))

    if not isinstance(description, str) or not description.strip():
        issues.append(_issue("error", "description-required", "Frontmatter field 'description' must be a non-empty string.", skill_file))
    else:
        if len(description) > 1024:
            issues.append(_issue("error", "description-too-long", "Description must be 1,024 characters or fewer.", skill_file))
        if "<" in description or ">" in description:
            issues.append(_issue("error", "description-xml-tags", "Description must not contain XML-like angle brackets.", skill_file))

    # Warn about links that point to missing local files. Ignore URLs and anchors.
    for line_number, line in enumerate(content.splitlines(), start=1):
        if "](" not in line:
            continue
        for target in re.findall(r"\]\(([^)]+)\)", line):
            target = target.strip().split("#", 1)[0]
            if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            resolved = (directory / target).resolve()
            if not resolved.exists():
                issues.append(_issue("warning", "broken-relative-link", f"Line {line_number}: linked file {target!r} does not exist.", skill_file))

    return issues


def validate_tree(root: str | Path) -> dict[str, list[Issue]]:
    """Validate every directory below root that contains a SKILL.md file."""
    base = Path(root)
    if not base.exists() or not base.is_dir():
        return {str(base): [_issue("error", "root-not-directory", "Root path must be an existing directory.", base)]}
    candidates = sorted({p.parent for p in base.rglob("SKILL.md")})
    if (base / "SKILL.md").is_file():
        candidates.insert(0, base)
    if not candidates:
        return {str(base): [_issue("error", "no-skills-found", "No SKILL.md files were found under this directory.", base)]}
    return {str(path): validate_skill(path) for path in candidates}
