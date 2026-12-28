"""Read a Claude Code transcript (.jsonl). The format is not a public interface, so unknown records are skipped."""
import json
import re

from reread_gate import shell

USER, OTHER, AGENT = "USER", "FROM ANOTHER AGENT OR THE TASK BRIEF", "YOU"
FILE_TOOLS = {"Read": "read", "Edit": "changed", "Write": "changed", "NotebookEdit": "changed"}
# Text Claude Code writes into the user's turn by itself. None of it is something the user said.
NOTICES = ("<task-notification", "<local-command", "<bash-", "[Request interrupted", "Caveat: The messages below were generated",
           "This session is being continued", "Stop hook feedback", "Base directory for this skill",
           "Continue from where you left off")
INJECTED = re.compile(r"<(system-reminder|ide_\w+)>.*?</\1>", re.S)
COMMAND_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)


def records(path):
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _text(content, keep_indent=False):
    if not isinstance(content, str):
        blocks = content if isinstance(content, list) else []
        content = "\n".join(str(block.get("text", "")) for block in blocks
                            if isinstance(block, dict) and block.get("type") == "text")
    cleaned = INJECTED.sub("", content)
    if keep_indent:
        return cleaned.lstrip("\r\n").rstrip() if cleaned.strip() else ""
    return cleaned.strip()


def _typed(body, origin_kind=None):
    """What the user typed: a slash command keeps its arguments, a notice is dropped."""
    head = body.lstrip()
    if head.startswith("<command-"):
        match = COMMAND_ARGS.search(head)
        return match.group(1).strip() if match else ""
    if origin_kind == "human":
        return body
    return "" if head.startswith(NOTICES) else body


def message(record):
    """(who, text, timestamp) for a chat message, else None."""
    queued = _as_dict(record.get("attachment"))
    if queued.get("type") == "queued_command":
        kind, content = _as_dict(queued.get("origin")).get("kind"), queued.get("prompt")
    elif record.get("type") in ("user", "assistant") and not (record.get("isMeta") or record.get("isCompactSummary")):
        kind, content = _as_dict(record.get("origin")).get("kind"), _as_dict(record.get("message")).get("content")
    else:
        return None
    if record.get("type") == "assistant":
        who, body = AGENT, _text(content)
    elif kind == "task-notification" and _text(content).startswith("<scheduled-task"):
        who, body = OTHER, _text(content)   # a scheduled run's only brief
    elif kind in (None, "human"):
        who, body = OTHER if record.get("isSidechain") else USER, _typed(_text(content, keep_indent=not record.get("isSidechain")), origin_kind=kind)
    elif kind in ("peer", "coordinator"):
        who, body = OTHER, _text(content)
    else:
        return None
    return (who, body, record.get("timestamp")) if body else None


def file_calls(record):
    """(tool_use_id or None, path, "read" or "changed") for each file tool call or Bash write in one record."""
    content = _as_dict(record.get("message")).get("content")
    for block in content if isinstance(content, list) else []:
        if not (isinstance(block, dict) and block.get("type") == "tool_use"):
            continue
        tool_name = block.get("name")
        if not isinstance(tool_name, str):
            continue
        call_id = block.get("id") if isinstance(block.get("id"), str) else None
        args = _as_dict(block.get("input"))
        if tool_name in FILE_TOOLS:
            path = args.get("file_path") or args.get("notebook_path")
            if path:
                yield call_id, str(path), FILE_TOOLS[tool_name]
        elif tool_name == "Bash":
            for path in shell.files_written(str(args.get("command") or ""), str(record.get("cwd") or "")):
                yield None, path, "changed"  # a command can write a file and still exit nonzero


def tool_results(record):
    """(tool_use_id, is_error) for each tool_result block in one record."""
    content = _as_dict(record.get("message")).get("content")
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            call_id = block.get("tool_use_id")
            if isinstance(call_id, str):
                yield call_id, bool(block.get("is_error"))


def files_touched(record):
    """(path, "read" or "changed") for each file tool call in one record, and each file a Bash command wrote."""
    for _, path, verb in file_calls(record):
        yield path, verb
