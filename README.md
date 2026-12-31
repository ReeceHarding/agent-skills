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

Add [a skill you use](CONTRIBUTING.md#add-your-favorite-skill), or [fix something](CONTRIBUTING.md#fix-or-improve-something) that broke or confused you. Or pick a [good first issue](https://github.com/ReeceHarding/agent-skills/contribute). New here? Issues labeled [first PR here](https://github.com/ReeceHarding/agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22first+PR+here%22) are saved for you.

## Contributors

Thank you to everyone who has had a pull request merged here, in the order they joined:

- [Siddardha-CH](https://github.com/Siddardha-CH) listed the files that shell commands change and kept parallel reads from overwriting each other ([#10](https://github.com/ReeceHarding/agent-skills/pull/10), [#11](https://github.com/ReeceHarding/agent-skills/pull/11))
- [robglnn](https://github.com/robglnn) added the [encode-agent-lessons](skills/encode-agent-lessons/) skill ([#17](https://github.com/ReeceHarding/agent-skills/pull/17))
- [DeepNeuron](https://github.com/DeepNeuron) added the [independent-review](skills/independent-review/) skill ([#18](https://github.com/ReeceHarding/agent-skills/pull/18))
- [jeremyjpj0916](https://github.com/jeremyjpj0916) added a check of both plugin manifests to CI ([#19](https://github.com/ReeceHarding/agent-skills/pull/19))
- [zaiduuxd](https://github.com/zaiduuxd) fixed the manual hook setup for folders with spaces and added a testing step to the contribution guide ([#29](https://github.com/ReeceHarding/agent-skills/pull/29), [#71](https://github.com/ReeceHarding/agent-skills/pull/71))
- [adarshdesigner-in](https://github.com/adarshdesigner-in) made the skill checker catch long and repeated fields, kept pasted code indented and showed how to run one test ([#30](https://github.com/ReeceHarding/agent-skills/pull/30), [#55](https://github.com/ReeceHarding/agent-skills/pull/55), [#61](https://github.com/ReeceHarding/agent-skills/pull/61), [#62](https://github.com/ReeceHarding/agent-skills/pull/62))
- [gravion-ux](https://github.com/gravion-ux) made independent-review reject invalid JSON numbers ([#28](https://github.com/ReeceHarding/agent-skills/pull/28))
- [SARTH-SINGH](https://github.com/SARTH-SINGH) fixed bugs in reread-gate, the skill checker and the test runner, and added tests and a worked example ([#51](https://github.com/ReeceHarding/agent-skills/pull/51), [#52](https://github.com/ReeceHarding/agent-skills/pull/52), [#53](https://github.com/ReeceHarding/agent-skills/pull/53), [#54](https://github.com/ReeceHarding/agent-skills/pull/54), [#78](https://github.com/ReeceHarding/agent-skills/pull/78), [#80](https://github.com/ReeceHarding/agent-skills/pull/80), [#83](https://github.com/ReeceHarding/agent-skills/pull/83), [#84](https://github.com/ReeceHarding/agent-skills/pull/84), [#87](https://github.com/ReeceHarding/agent-skills/pull/87))
- [surya57596](https://github.com/surya57596) kept your message in the reread file when another agent repeats it ([#66](https://github.com/ReeceHarding/agent-skills/pull/66))
- [gavloz-dev](https://github.com/gavloz-dev) stopped sessions from sharing one marker file ([#68](https://github.com/ReeceHarding/agent-skills/pull/68))
- [maxlongartist](https://github.com/maxlongartist) tested long skill names in short folders ([#31](https://github.com/ReeceHarding/agent-skills/pull/31))
- [THEclaudi1](https://github.com/THEclaudi1) made the test runner find nested tests and the shell examples safe to paste ([#72](https://github.com/ReeceHarding/agent-skills/pull/72), [#74](https://github.com/ReeceHarding/agent-skills/pull/74))
- [abdullasheikdev-code](https://github.com/abdullasheikdev-code) tested duplicate evidence in independent-review ([#100](https://github.com/ReeceHarding/agent-skills/pull/100))

Newer than this list? See [every merged pull request](https://github.com/ReeceHarding/agent-skills/pulls?q=is%3Apr+is%3Amerged+-author%3AReeceHarding).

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
