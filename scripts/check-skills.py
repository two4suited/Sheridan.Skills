#!/usr/bin/env python3
"""Fails unless every SKILL.md under skills/ and plugins/*/skills/ has YAML frontmatter with a description and a name that matches its folder."""
import pathlib
import sys

import yaml

errors = []
root = pathlib.Path(__file__).resolve().parent.parent
skills = sorted([*root.glob("skills/*/SKILL.md"), *root.glob("plugins/*/skills/*/SKILL.md")])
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

names = [path.parent.name for path in skills]
for name in sorted({n for n in names if names.count(n) > 1}):
    errors.append(f"{name}: two skills have this name")

if not skills:
    errors.append("no skills found")
for error in errors:
    print(error, file=sys.stderr)
print(f"Checked {len(skills)} skills, {len(errors)} problems.")
sys.exit(1 if errors else 0)
