# SkillCheck

A quick way to catch common problems in an Agent Skill before you share it.

A skill can look fine in an editor and still fail for a small reason: the file is named `skill.md` instead of `SKILL.md`, the frontmatter is malformed, or a linked reference file was never included. SkillCheck checks those details without trying to judge the quality of the instructions themselves.

## Install

Requires Python 3.10 or newer.

SkillCheck is not published on PyPI yet. Install it from the source repository:

```bash
git clone https://github.com/DAONLYGREATMAN/skillcheck.git
cd skillcheck
python -m pip install .
```

## Run it

Check one skill folder:

```bash
skillcheck ./my-skill
```

Check every skill nested under a directory:

```bash
skillcheck ./skills --recursive
```

Get JSON output for scripts or other tooling:

```bash
skillcheck ./skills --recursive --format json
```

The command exits with `0` when no errors are found and `1` when at least one error is found. Warnings do not change the exit status.

## What it checks

- The exact `SKILL.md` filename is present.
- YAML frontmatter starts the file and parses into a mapping.
- The required `name` and `description` fields are non-empty strings.
- Skill names follow the documented character and length rules, including reserved names.
- Descriptions stay within the documented length limit.
- Metadata does not contain angle brackets.
- The skill folder name matches the frontmatter name (warning).
- Relative Markdown links point to files that exist (warning).

SkillCheck leaves unknown frontmatter fields alone. Different hosts may add fields of their own, and a validator should not reject a skill just because it encounters metadata it does not know.

## What it does not do

This is a format check, not a security audit or a quality score. SkillCheck does not execute scripts, follow external links, inspect the behaviour of a skill, or decide whether its instructions are useful. Review skills from untrusted sources before installing or running them.

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

Pull requests with a clear problem, a focused change, and a test are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
