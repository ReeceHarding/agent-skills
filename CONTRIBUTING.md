# Contributing

Bug reports and small pull requests are welcome. A first change should take under 30 minutes.

## Your first pull request

You need `git`, `python3` 3.9 or newer, and a GitHub account. There is nothing else to install.

1. Pick a [good first issue](https://github.com/ReeceHarding/agent-skills/contribute) and comment that you are taking it. A fix for something that broke or confused you needs no issue.
2. Fork the repo on GitHub, then:

   ```sh
   git clone https://github.com/<your-name>/agent-skills
   cd agent-skills
   git switch -c my-change
   sh scripts/test.sh                 # all skills, or: sh scripts/test.sh reread-gate
   ```

3. Change one thing, add or update a test if behaviour changed, and run the tests again.
4. Commit, push and open a pull request. Say what was wrong and how you checked the fix.

## What gets merged

A change that fixes a real problem or makes a skill clearer or more useful. A wrong or missing sentence in the docs counts if it would mislead someone. Pull requests made only to have a merged pull request (rewording, reformatting, adding your name) are closed.

Reece reviews every pull request. It is merged when the tests pass on macOS and Linux and the change does what it says. If it needs work, the review says what. If it will not be merged, the review says why.

## Rules

- One change per pull request.
- Standard tools only: Python 3.9 standard library, or `bash` and `git`. It must run on macOS and Linux.
- No network calls.
- Test data is made up. Never commit a real transcript, path, name or key.
- Say in the pull request if AI tools helped. You are responsible for what you send.
- Open an issue before a large change or a new skill.

## Layout

```
skills/<name>/
  README.md     what it does, install, remove, what it does not do
  SKILL.md      when an agent should use it (only if an agent calls it directly)
  tests/        unittest files, run by scripts/test.sh
  ...           the code
```

A new skill also needs a row in the calendar table in the front README.

## Working on reread-gate

Its tests run the real hook script with made up events and need no Claude Code or sign in. Read [its architecture note](skills/reread-gate/ARCHITECTURE.md) first. It must fail open: a bug in it must never stop someone's session, so add a test for each new failure path. Block messages say what to do next.

To try a change in Claude Code:

```sh
claude plugin validate .
claude plugin validate skills/reread-gate
claude --plugin-dir skills/reread-gate
```

Then work a little, type `/compact`, and ask for an edit. `gate.log` in the plugin's data folder shows what the gate did.

## Reporting a bug

Name the skill and give your operating system, `python3 --version`, `git --version` and what you ran. For reread-gate add your Claude Code version and the lines from `gate.log` around the problem. Read them before you paste them.
