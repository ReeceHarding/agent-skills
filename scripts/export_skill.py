#!/usr/bin/env python3
"""Export a portable copy of a skill folder, moving custom top-level keys under metadata:.

Usage: python3 scripts/export_skill.py <source-skill-dir> <destination-dir>

Leaves the source folder untouched. Moves top-level `why:` (and `source:` if present)
into the `metadata:` mapping in the exported SKILL.md while preserving all licenses,
examples, and referenced files. Refuses conflicting metadata keys or an existing destination.
"""
import os
import shutil
import sys

MOVE_KEYS = ("why", "source")


def rewrite_frontmatter(text):
    """Move MOVE_KEYS under metadata: in a leading YAML frontmatter block."""
    bom = "\ufeff" if text.startswith("\ufeff") else ""
    body_text = text[len(bom):]
    lines = body_text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a --- frontmatter block")

    end_index = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_index = idx
            break
    if end_index is None:
        raise ValueError("SKILL.md frontmatter is missing closing ---")

    newline = "\r\n" if lines[0].endswith("\r\n") else "\n"
    header = lines[1:end_index]
    rest = lines[end_index:]

    kept = []
    moved = {}
    metadata_lines = []
    metadata_keys = set()
    i = 0
    while i < len(header):
        line = header[i]
        if line[:1].isspace() or ":" not in line:
            kept.append(line)
            i += 1
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        if key == "metadata":
            i += 1
            while i < len(header) and (header[i][:1].isspace() or not header[i].strip()):
                sub = header[i]
                metadata_lines.append(sub)
                if ":" in sub:
                    metadata_keys.add(sub.split(":", 1)[0].strip())
                i += 1
            continue
        if key in MOVE_KEYS:
            val = raw_val.strip()
            i += 1
            cont = []
            while i < len(header) and header[i][:1].isspace():
                cont.append(header[i].strip())
                i += 1
            if cont:
                val = " ".join([val, *cont]).strip() if val not in ("", ">", ">-", "|", "|-") else " ".join(cont)
            if key in moved:
                raise ValueError(f"duplicate frontmatter key '{key}'")
            moved[key] = val
            continue
        kept.append(line)
        i += 1
        while i < len(header) and header[i][:1].isspace():
            kept.append(header[i])
            i += 1

    conflicts = sorted(set(moved) & metadata_keys)
    if conflicts:
        joined = ", ".join(conflicts)
        raise ValueError(f"conflicting metadata key(s): {joined}")

    if moved or metadata_lines:
        kept.append(f"metadata:{newline}")
        kept.extend(metadata_lines)
        for key in MOVE_KEYS:
            if key in moved:
                kept.append(f"  {key}: {moved[key]}{newline}")

    return bom + lines[0] + "".join(kept) + "".join(rest)


def export_skill(source, destination):
    """Copy `source` to `destination` and rewrite only the exported SKILL.md."""
    if not os.path.isdir(source):
        raise FileNotFoundError(f"source skill directory does not exist: {source}")
    skill_md = os.path.join(source, "SKILL.md")
    if not os.path.isfile(skill_md):
        raise FileNotFoundError(f"missing SKILL.md in source directory: {source}")
    if os.path.exists(destination):
        raise FileExistsError(f"destination already exists: {destination}")

    with open(skill_md, encoding="utf-8") as handle:
        original = handle.read()
    rewritten = rewrite_frontmatter(original)

    shutil.copytree(source, destination)
    with open(os.path.join(destination, "SKILL.md"), "w", encoding="utf-8") as handle:
        handle.write(rewritten)


def main(argv):
    if len(argv) != 2:
        print("Usage: python3 scripts/export_skill.py <source-skill-dir> <destination-dir>", file=sys.stderr)
        return 2
    try:
        export_skill(argv[0], argv[1])
    except (OSError, ValueError) as error:
        print(f"export_skill: {error}", file=sys.stderr)
        return 1
    print(f"exported: {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
