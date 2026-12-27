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

[Try eight agent workflows](WORKFLOWS.md) for choosing an approach, testing it and checking what actually shipped. Each comes with a sample task.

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

After installing a skill, start a fresh agent session and confirm that the skill is listed or can be invoked before relying on it in a project. If it is not found, check that the whole skill folder was copied and that it sits in the skills folder for the agent you are using.
