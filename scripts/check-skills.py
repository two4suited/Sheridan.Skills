#!/usr/bin/env python3
"""Fails unless every SKILL.md under skills/ and plugins/*/skills/ has YAML frontmatter with a description and a name that
matches its folder, both within the Agent Skills limits, and the plugin manifests are sound."""
import json
import pathlib
import re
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
    elif len(description) > 1024:
        errors.append(f"{name}: description has {len(description)} characters, the limit is 1024")
    if len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        errors.append(f"{name}: a name is at most 64 lowercase letters, digits and single hyphens")

names = [path.parent.name for path in skills]
for name in sorted({n for n in names if names.count(n) > 1}):
    errors.append(f"{name}: two skills have this name")



def load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        errors.append(f"{path.relative_to(root)}: {error}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{path.relative_to(root)}: not a JSON object")
        return None
    return data


def text(value):
    return isinstance(value, str) and bool(value.strip())


marketplace = load(root / ".claude-plugin" / "marketplace.json")
if marketplace is not None:
    owner = marketplace.get("owner")
    if not text(marketplace.get("name")) or not isinstance(owner, dict) or not text(owner.get("name")):
        errors.append("marketplace.json: needs a name and an owner with a name")
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list) or not plugins or not all(isinstance(p, dict) for p in plugins):
        errors.append("marketplace.json: plugins has to be a list of objects")
        plugins = []
    for plugin in plugins:
        name, source = plugin.get("name"), plugin.get("source")
        if not text(name) or not text(source):
            errors.append(f"marketplace.json: a plugin needs a name and a source: {plugin}")
            continue
        folder = (root / source).resolve()
        if not source.startswith("./") or not folder.is_relative_to(root) or not any(folder.glob("skills/*/SKILL.md")):
            errors.append(f"marketplace.json: {name}: source {source!r} is not a ./ path to a folder with skills")
        elif (folder / ".claude-plugin" / "plugin.json").exists():
            manifest = load(folder / ".claude-plugin" / "plugin.json")
            if manifest is not None and "version" in manifest:
                errors.append(f"{name}: leave out version in plugin.json too")
        if "version" in plugin:
            errors.append(f"marketplace.json: {name}: leave out version, or merges stop reaching users (see README.md)")
    listed = [p.get("name") for p in plugins]
    if len(listed) != len(set(map(str, listed))):
        errors.append("marketplace.json: two plugins have the same name")
    renames = marketplace.get("renames", {})
    for old, new in renames.items() if isinstance(renames, dict) else []:
        if new is not None and new not in listed:
            errors.append(f"marketplace.json: {old} is renamed to {new!r}, which is not a plugin")

if not skills:
    errors.append("no skills found")
for error in errors:
    print(error, file=sys.stderr)
print(f"Checked {len(skills)} skills, {len(errors)} problems.")
sys.exit(1 if errors else 0)
