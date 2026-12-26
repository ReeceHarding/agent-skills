# How it fits together

`hooks/hooks.json` sends four Claude Code hook events to one script, `reread.py`, which reads the event as JSON on stdin.

| Event | What happens |
| --- | --- |
| `SessionStart` with source `compact` | `arm.py` writes the reread file and a marker, and prints what to read. |
| `PreToolUse` | With no marker, nothing. With a marker, `gate.py` lets reads of the required files through and blocks the rest (exit 2). |
| `PostToolUse` (`Read`, `Bash`) | A read that succeeded is counted. When every file is read, the marker is closed. |
| `Stop` | While the marker is open, the end of a turn is refused once. |

| File | Job |
| --- | --- |
| `reread_gate/hook.py` | Routes events; catches every error and lets Claude Code carry on. |
| `reread_gate/state.py` | Markers, reread files and `gate.log`. |
| `reread_gate/arm.py` | Closes the gate after a compaction. |
| `reread_gate/gate.py` | Decides block or allow. |
| `reread_gate/shell.py` | Tells whether a Bash command only reads files. |
| `reread_gate/transcript.py` | Parses the Claude Code transcript. |
| `reread_gate/report.py` | Lays out the reread file and its size limits. |

## Choices

- **The hook writes the reread file.** The agent only has to read it. An agent without Bash can do that, and there is no extra script for it to run.
- **Count after success.** Claude Code can deny a read after `PreToolUse` has run. Counting there opened the gate without a read.
- **One lock per marker.** Claude Code can run several reads at once. Each hook takes `<marker>.lock` before it loads, changes and saves the marker, so no read is lost.
- **Markers per subagent.** Hook events from a subagent carry `agent_id`, and share the parent's `session_id`.
  Marker, report and lock filenames in the `sessions-v2` state subfolder use the SHA-256 digest of the two IDs
  separated by a NUL byte (which neither ID may contain), so dotted IDs do not alias and the names fit on disk
  even for two 128-character IDs. Hexadecimal digests also distinguish IDs on case-insensitive filesystems.
  On upgrade, the old flat markers and reports are left untouched and ignored because their names may belong
  to more than one session. Any gate already open in that format stays out of the way; the next compaction
  creates a new, independent marker and report.
- **The hook command starts with `test -f`.** Python exits 2 when it cannot open a script, and 2 is the code that blocks a tool call.
- **State folder.** `REREAD_GATE_STATE`, else the plugin data folder, else `~/.cache/reread-gate`.

## Hook docs

<https://code.claude.com/docs/en/hooks> and <https://code.claude.com/docs/en/plugins-reference>.
