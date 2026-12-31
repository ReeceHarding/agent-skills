#!/usr/bin/env python3
"""Check the shape of every folder in skills/. Usage: python3 scripts/check_skills.py [skills folder]

A skill needs SKILL.md starting with a block between two --- lines that sets name (the folder's name), description and why.
A Claude Code plugin folder (.claude-plugin/plugin.json) is checked by its own tests instead.
"""
import json
import os
import re
import sys

REQUIRED = ("name", "description", "why")
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
BLOCK_MARKERS = ("", ">", ">-", "|", "|-")
HOME_PATH = re.compile(r"(?<![\w.-])/(?:Users|home)/(?!<[^/\s>]+>)[A-Za-z0-9._-]+/")


def home_path_problems(folder):
    """Report private /Users/<real>/ or /home/<real>/ paths with file and line."""
    found = []
    for dirpath, _, filenames in os.walk(folder):
        for filename in sorted(filenames):
            full = os.path.join(dirpath, filename)
            rel = os.path.relpath(full, folder).replace(os.sep, "/")
            try:
                with open(full, encoding="utf-8") as handle:
                    for lineno, line in enumerate(handle, 1):
                        if HOME_PATH.search(line):
                            found.append(f"{rel}:{lineno}: contains a private home folder path")
            except (OSError, UnicodeDecodeError):
                continue
    return found


def frontmatter(text, duplicates=None):
    """The top-level keys of the leading --- block, or None without one. Indented lines continue the key above."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields, key = {}, None
    for lineno, line in enumerate(lines[1:], 2):
        if line.strip() == "---":
            return fields
        if line[:1].isspace() and key:
            fields[key] = f"{fields[key]} {line.strip()}".strip()
        elif ":" in line:
            key, value = line.split(":", 1)
            if duplicates is not None and key in REQUIRED and key in fields:
                duplicates.append((key, lineno))
            value = value.strip()
            fields[key] = "" if value in BLOCK_MARKERS else value.strip("\"'")
    return None


def has_body(text):
    """True when nonblank instruction text follows the closing --- line."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return False
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return any(rest.strip() for rest in lines[index + 1:])
    return False


def plugin_problems(manifest_path, folder_name):
    """Validate a plugin folder's .claude-plugin/plugin.json offline."""
    rel = ".claude-plugin/plugin.json"
    try:
        with open(manifest_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return [f"{rel}: invalid plugin manifest ({error})"]
    if not isinstance(data, dict):
        return [f"{rel}: plugin manifest must be a JSON object"]
    found = []
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        found.append(f"{rel}: missing non-empty string 'name'")
    elif name != folder_name:
        found.append(f"{rel}: 'name' ({name!r}) must match folder name {folder_name!r}")
    desc = data.get("description")
    if not isinstance(desc, str) or not desc.strip():
        found.append(f"{rel}: missing non-empty string 'description'")
    return found


def problems(folder):
    name = os.path.basename(folder)
    manifest = os.path.join(folder, ".claude-plugin", "plugin.json")
    if os.path.isfile(manifest):
        return plugin_problems(manifest, name)
    duplicates = []
    try:
        with open(os.path.join(folder, "SKILL.md"), encoding="utf-8") as handle:
            text = handle.read()
            fields = frontmatter(text, duplicates)
    except (OSError, UnicodeDecodeError):
        return ["needs a readable UTF-8 file named SKILL.md"]
    if fields is None:
        return ["SKILL.md must start with a --- block that is closed by a second ---"]
    found = [f"duplicate '{key}:' on line {lineno}" for key, lineno in duplicates]
    found += [f"SKILL.md is missing '{key}:'" for key in REQUIRED if not fields.get(key, "").strip()]
    if not has_body(text):
        found.append("SKILL.md must include instructions below the closing ---")
    for field, limit in (("name", 64), ("description", 1024), ("compatibility", 500)):
        if len(fields.get(field, "")) > limit:
            found.append(f"{field} must be at most {limit} characters")
    if not NAME.fullmatch(name):
        found.append("folder name must be lowercase words joined by hyphens")
    if fields.get("name") not in (None, "", name):
        found.append(f"'name: {fields['name']}' must match the folder name '{name}'")
    found += home_path_problems(folder)
    return found


def main(argv):
    root = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
    try:
        entries = sorted(os.listdir(root))
    except OSError as error:
        print(f"{root}: {error.strerror or error}", file=sys.stderr)
        return 1
    failures = []
    for entry in entries:
        path = os.path.join(root, entry)
        if not os.path.isdir(path):
            failures.append(f"{entry}: put each skill in its own folder, skills/<name>/SKILL.md")
            continue
        failures += [f"{entry}: {problem}" for problem in problems(path)]
    for failure in failures:
        print(failure, file=sys.stderr)
    if not failures:
        print("skills: shape ok")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
