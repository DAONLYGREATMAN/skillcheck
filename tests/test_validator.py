from pathlib import Path

from skillcheck.validator import validate_skill, validate_tree


def make_skill(tmp_path: Path, name: str = "demo-skill", description: str = "Does a useful task. Use when asked to do that task.") -> Path:
    folder = tmp_path / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description!r}\n---\n\n# Demo\n",
        encoding="utf-8",
    )
    return folder


def codes(issues):
    return {issue.code for issue in issues}


def test_valid_skill_has_no_issues(tmp_path):
    folder = make_skill(tmp_path)
    assert validate_skill(folder) == []


def test_missing_skill_file_is_error(tmp_path):
    folder = tmp_path / "empty-skill"
    folder.mkdir()
    assert "skill-file-missing" in codes(validate_skill(folder))


def test_case_mismatch_is_explained(tmp_path):
    folder = tmp_path / "demo-skill"
    folder.mkdir()
    (folder / "skill.md").write_text("---\nname: demo-skill\ndescription: Demo\n---\n")
    issues = validate_skill(folder)
    assert "skill-file-missing" in codes(issues)
    assert "case-sensitive" in issues[0].message


def test_invalid_name_is_error(tmp_path):
    folder = make_skill(tmp_path, name="Bad_Name")
    assert "name-format" in codes(validate_skill(folder))


def test_folder_mismatch_is_warning(tmp_path):
    folder = tmp_path / "different-folder"
    folder.mkdir()
    (folder / "SKILL.md").write_text("---\nname: demo-skill\ndescription: Demo skill\n---\n")
    issues = validate_skill(folder)
    assert "folder-name-mismatch" in codes(issues)
    assert all(issue.level != "error" for issue in issues)


def test_invalid_yaml_is_error(tmp_path):
    folder = tmp_path / "demo-skill"
    folder.mkdir()
    (folder / "SKILL.md").write_text('---\nname: "unterminated\ndescription: demo\n---\n')
    assert "frontmatter-invalid-yaml" in codes(validate_skill(folder))


def test_tree_finds_nested_skills(tmp_path):
    parent = tmp_path / "skills"
    parent.mkdir()
    make_skill(parent / "one")
    nested = parent / "two"
    nested.mkdir()
    make_skill(nested, name="second-skill")
    results = validate_tree(parent)
    assert len(results) == 2


def test_relative_link_warning(tmp_path):
    folder = make_skill(tmp_path)
    (folder / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: Demo skill\n---\n\nSee [guide](missing.md).\n"
    )
    assert "broken-relative-link" in codes(validate_skill(folder))


def test_reserved_name_is_error(tmp_path):
    folder = make_skill(tmp_path, name="claude")
    assert "name-reserved" in codes(validate_skill(folder))


def test_description_limit_is_enforced(tmp_path):
    folder = make_skill(tmp_path, description="x" * 1025)
    assert "description-too-long" in codes(validate_skill(folder))


def test_non_mapping_frontmatter_is_error(tmp_path):
    folder = tmp_path / "demo-skill"
    folder.mkdir()
    (folder / "SKILL.md").write_text("---\n- item\n---\n", encoding="utf-8")
    assert "frontmatter-not-mapping" in codes(validate_skill(folder))
