# agent-skills

Small tools and skills that I use to make AI coding agents work better. Each one fixes a problem I hit running agents on my own machine, cleaned up so you can use it.

For the 12 days of Christmas (Dec 25, 2026 to Jan 5, 2027) I am adding one a day.

## The calendar

| Day | Date | Skill | What it does |
| --- | --- | --- | --- |
| 1 | Dec 25 | [reread-gate](skills/reread-gate/) | After Claude Code compacts a chat, blocks other tool calls until it has reread the real one. |
| 2 to 12 | Dec 26 to Jan 5 | Coming | One a day. |

## Install one

Each folder in [`skills/`](skills/) stands alone and its README says how to install and remove it. For day 1:

```sh
claude plugin marketplace add ReeceHarding/agent-skills
claude plugin install reread-gate@reread-gate
```

## Make your first contribution

1. Pick a [good first issue](https://github.com/ReeceHarding/agent-skills/contribute), or fix something that broke or confused you when you tried a skill.
2. Fork, clone, change it, and run `sh scripts/test.sh`. There is nothing to install.
3. Open a pull request.

[CONTRIBUTING.md](CONTRIBUTING.md) has the exact commands.

## Old links

This repo was called `reread-gate`. The tool now lives in [`skills/reread-gate/`](skills/reread-gate/).

## AI help

The code, tests and docs were written with AI coding agents, directed by Reece Harding.

## License

MIT
