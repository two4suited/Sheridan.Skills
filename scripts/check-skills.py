#!/usr/bin/env python3
"""Fails unless every skills/*/SKILL.md has YAML frontmatter with a description and a name that matches its folder."""
import pathlib
import sys

import yaml

errors = []
skills = sorted(pathlib.Path(__file__).resolve().parent.parent.glob("skills/*/SKILL.md"))
for path in skills:
    name = path.parent.name
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) != 3 or parts[0]:
        errors.append(f"{name}: no frontmatter between --- lines")
        continue
    try:
        front = yaml.safe_load(parts[1])
    except yaml.YAMLError as error:
        errors.append(f"{name}: frontmatter is not valid YAML: {' '.join(str(error).split())}")
        continue
    if not isinstance(front, dict):
        errors.append(f"{name}: frontmatter is not a mapping")
        continue
    if front.get("name") != name:
        errors.append(f"{name}: name is {front.get('name')!r}, expected {name!r}")
    description = front.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append(f"{name}: description is missing")

if not skills:
    errors.append("no skills found")
for error in errors:
    print(error, file=sys.stderr)
print(f"Checked {len(skills)} skills, {len(errors)} problems.")
sys.exit(1 if errors else 0)
