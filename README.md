# agent-skills

**Were you asked to open a pull request here with a favorite skill? Follow [Add your favorite skill](CONTRIBUTING.md#add-your-favorite-skill). It has every step, for any agent.**

People: paste this to your agent: `open a pull request to ReeceHarding/agent-skills with my favorite skill`

Skills and small tools that make AI coding agents work better: mine, each fixing a problem I hit running agents on my own machine, and yours.

For the 12 days of Christmas (Dec 25, 2026 to Jan 5, 2027) I am adding one a day.

## The calendar

| Day | Date | Skill | What it does |
| --- | --- | --- | --- |
| 1 | Dec 25 | [reread-gate](skills/reread-gate/) | After Claude Code compacts a chat, blocks other tool calls until it has reread the real one. |
| 2 to 12 | Dec 26 to Jan 5 | Coming | One a day. |

## Install one

Each folder in [`skills/`](skills/) stands alone. For a `SKILL.md` skill, copy its folder into your agent's skills folder (Claude Code: `~/.claude/skills/`, Codex: `~/.agents/skills/`). Read it first; a skill is instructions your agent will follow. reread-gate is a plugin:

```sh
claude plugin marketplace add ReeceHarding/agent-skills
claude plugin install reread-gate@reread-gate
```

## Contribute

Add [a skill you use](CONTRIBUTING.md#add-your-favorite-skill), or [fix something](CONTRIBUTING.md#fix-or-improve-something) that broke or confused you. Or pick a [good first issue](https://github.com/ReeceHarding/agent-skills/contribute).

## Old links

This repo was called `reread-gate`. The tool now lives in [`skills/reread-gate/`](skills/reread-gate/).

## AI help

The code, tests and docs were written with AI coding agents, directed by Reece Harding.

## License

MIT


## Community skills

Two contributed skills have already landed:

- [encode-agent-lessons](skills/encode-agent-lessons/) turns a lesson you keep repeating into a durable check, such as a lint rule, a test or a hook, instead of a reminder the agent can forget. Reach for it after the same mistake has happened twice. Its terms are in [LICENSE-MIT](skills/encode-agent-lessons/LICENSE-MIT).
- [independent-review](skills/independent-review/) reviews a finished change without trusting the maker's own account of it, for example before merging a pull request that an agent wrote and also tested. It contains Apache 2.0 material and MIT additions, so check [LICENSE-APACHE](skills/independent-review/LICENSE-APACHE), [LICENSE-MIT](skills/independent-review/LICENSE-MIT) and [NOTICE-APACHE](skills/independent-review/NOTICE-APACHE) in its folder.

Run the bundled independent-review example from the repository root with Python 3.10 or newer:

```sh
python3 -I skills/independent-review/scripts/overlap.py skills/independent-review/examples/shared-run.json
```
