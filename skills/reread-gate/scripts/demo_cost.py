#!/usr/bin/env python3
"""Build a sample chat and print what one reread of it costs. Run from this skill's folder: python3 scripts/demo_cost.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reread_gate import report  # noqa: E402

TURNS = 60


def sample():
    for n in range(TURNS):
        yield {"type": "user", "timestamp": f"t{n}", "message": {"content": f"Request {n}: " + "please check the parser. " * 12}}
        yield {"type": "assistant", "timestamp": f"t{n}", "message": {"content": [
            {"type": "text", "text": f"Reply {n}: " + "I changed the parser and ran the tests. " * 20},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": f"/project/src/module_{n % 30}.py"}}]}}


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "sample.jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.writelines(json.dumps(record) + "\n" for record in sample())
        text = report.build(path)
        size = os.path.getsize(path)
    print(f"sample transcript: {TURNS} user messages and {TURNS} replies, {size} bytes")
    print(f"reread file: {len(text)} characters, about {len(text) // 4} tokens at 4 characters per token")


if __name__ == "__main__":
    main()
