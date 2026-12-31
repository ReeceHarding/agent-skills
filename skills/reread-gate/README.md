# reread-gate

After Claude Code compacts a long chat (you ran `/compact`, or it ran out of room), it works from a summary and no longer has your exact words.
reread-gate blocks its other tool calls until it has reread the real chat.

It is a Claude Code plugin in plain Python. No packages, no network calls. It runs as four hooks: SessionStart, PreToolUse, PostToolUse and Stop.

## What happens

1. Claude Code compacts the chat.
2. A hook builds a short "reread file" from the chat's transcript file on your disk: your last 10 messages first and in full, then Claude's newest replies, the files it worked on and older messages.
3. Until Claude has read that file, every other tool call is blocked: edits, commands, searches, subagents. The block message names the file to read.
4. In the main session, a reply written without the reread is stopped once, so Claude reads first and can correct it.

Each subagent is handled on its own (tested with simulated events, not yet in a real subagent compaction). A session that never compacted is never blocked.

## Install

Needs Claude Code and `python3` 3.9 or newer. Used on macOS. The unit tests also pass on Linux, but nobody has tried it in a real Linux session yet.

```sh
claude plugin marketplace add ReeceHarding/agent-skills
claude plugin install reread-gate@reread-gate
```

Start a new session afterwards. The marketplace and the plugin are both named `reread-gate`. The older `claude plugin marketplace add ReeceHarding/reread-gate` still works, because GitHub redirects the old repo name.

To install from a local copy instead, run `claude plugin marketplace add ./agent-skills` from the folder that holds the clone.

## Turn it off

For one project or everywhere, add this to `.claude/settings.json` or `~/.claude/settings.json`, then start a new session:

```json
{ "env": { "REREAD_GATE": "off" } }
```

Or run `claude plugin disable reread-gate@reread-gate`.

## Remove it

```sh
claude plugin uninstall reread-gate@reread-gate
claude plugin marketplace remove reread-gate
rm -rf ~/.claude/plugins/cache/reread-gate
```

The first command also deletes the plugin's data folder, which holds the reread files. The last removes the copy of the code Claude Code keeps in its cache. If you use `CLAUDE_CONFIG_DIR`, use that folder in place of `~/.claude`.

## Options

To make Claude reread your own files too, list them in `REREAD_GATE_FILES`, separated by `:`. Names are relative to the project folder. Files that do not exist are skipped. Default: none.

```json
{ "env": { "REREAD_GATE_FILES": "TODO.md:docs/decisions.md" } }
```

Keep these inside the project, or Claude Code may refuse the read.

When a compaction arms the gate, old reread reports and closed markers are deleted and `gate.log` is trimmed to the newest 500 lines. Open markers are never deleted. Set `REREAD_GATE_MAX_AGE_DAYS` to change the retention window (default: `7` days).

## What it costs

It costs tokens. After each compaction the reread file enters the context and stays there.

| Chat | Reread file | About |
| --- | --- | --- |
| Made up sample chat of 60 requests and 60 replies (`python3 scripts/demo_cost.py` in this folder) | 13,185 characters | 3,300 tokens |
| Median of 461 compacted chats on one machine | 8,300 characters | 2,100 tokens |
| 90th percentile of those | 20,800 characters | 5,200 tokens |
| Largest of those | 158,500 characters | 40,000 tokens |

Tokens are estimated at 4 characters each. The 461 are the main-session transcripts with a compaction on that machine, each measured once over the whole transcript. Your last 10 messages are never cut, so very long messages make a large file. Extra files, hook messages and extra turns add more; we have not measured how much.

## What it does not do

- It does not make answers better by itself, and we have not measured that it does. It gets the chat read.
- It checks that the reads of each file succeeded and, together, covered every line (by the Read tool's offset and limit, or the lines `head`, `tail` and `sed -n` print). It does not check that they were understood.
- The reread file is not the whole chat. It gives Claude the transcript path to search.
- It does not stop compaction or change the summary.
- It is not a security control. If anything goes wrong it lets the call through: bad input, no transcript, a state folder it cannot write. After 20 blocked calls with no file read, it gives up, so an agent that cannot read is never stuck. The first try at reading restarts that count once, so calls sent beside a read that is still running do not use it up.
- Claude Code only. Windows is not supported; the gate stays off there.
- The transcript format is not a public interface. A Claude Code update could break the reread file.

## What we measured, with an earlier private version

A script read one heavy user's real Claude Code transcripts and checked, after each compaction, whether all the reread steps were done before the next edit, send, commit or reply.

| Setup | Compactions with all steps done |
| --- | --- |
| Written instructions only (Dec 15 to 17, 2026) | 3 of 75 |
| With the gate (Dec 23 to 24, 2026, about 24 hours) | 839 of 850 |

Read this with care:

- One machine, one person, an earlier private version of the gate. This public version has not run at that scale.
- Claude Code main sessions and subagents only.
- The steps then were: run a reread script, open its output, and read one extra instruction file. This version writes the file itself, so its steps are fewer.
- The private version counted a read before it finished, so a failed read could count. This version fixes that.
- The counting script reads private chats and is not in this repo.
- In the first row the instructions were split across several hooks and no single one listed every step, so it overstates what a single clear instruction would score.
- It counts that the steps were done. It does not measure whether the answers were better.

## Without the plugin system

Clone the repo, then add this to `~/.claude/settings.json`, with your own path. If you already have `hooks`, add these entries to them.

```json
{
  "hooks": {
    "SessionStart": [
      {"matcher": "compact", "hooks": [{"type": "command", "command": "test -f \"/path/to/agent-skills/skills/reread-gate/reread.py\" && exec python3 \"/path/to/agent-skills/skills/reread-gate/reread.py\" || exit 0"}]}
    ],
    "PreToolUse": [
      {"hooks": [{"type": "command", "command": "test -f \"/path/to/agent-skills/skills/reread-gate/reread.py\" && exec python3 \"/path/to/agent-skills/skills/reread-gate/reread.py\" || exit 0", "timeout": 10}]}
    ],
    "PostToolUse": [
      {"matcher": "Read|Bash", "hooks": [{"type": "command", "command": "test -f \"/path/to/agent-skills/skills/reread-gate/reread.py\" && exec python3 \"/path/to/agent-skills/skills/reread-gate/reread.py\" || exit 0", "timeout": 10}]}
    ],
    "Stop": [
      {"hooks": [{"type": "command", "command": "test -f \"/path/to/agent-skills/skills/reread-gate/reread.py\" && exec python3 \"/path/to/agent-skills/skills/reread-gate/reread.py\" || exit 0", "timeout": 10}]}
    ]
  }
}
```

If you set this up before the code moved into `skills/reread-gate/`, the old path `reread.py` at the top of the clone still works.

Keep the `test -f` part: without it, a moved or deleted folder could block your tool calls. State goes to `~/.cache/reread-gate`. To remove it, delete those entries, that folder and the clone.

## Permissions

The reread file sits outside your project, so the gate pre-approves the Read tool for that one file. It approves nothing else.

## Similar tools

These solve neighbouring problems.

- [pinback](https://github.com/VW602/pinback): you pin decisions, and it adds them back after compaction.
- [compactdiff](https://github.com/rnOverflow/compactdiff): reports what a compaction dropped.
- [memory-house](https://github.com/Sweetrage731/memory-house): saves your last messages to a note and tells Claude to read it.
- [jev-compaction-plus](https://github.com/cth9191/jev-compaction-plus): replaces the compaction step so more is kept word for word.

## Contributing

See [CONTRIBUTING.md](../../CONTRIBUTING.md) and [ARCHITECTURE.md](ARCHITECTURE.md). Run its tests from this folder with `python3 -m unittest discover`.

## AI help

The code, tests and docs were written with Claude Code, directed by Reece Harding.

## License

MIT
