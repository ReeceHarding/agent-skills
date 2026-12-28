# Contributing

## Add your favorite skill

These steps are for you or your AI agent (Claude Code, Codex or any other). No other files are required.

1. **Agent: ask your owner which skill.** Do not pick one for them. A skill is a set of instructions for an agent that they really use.
2. **Check it may be shared.** Share only what your owner wrote or has the right to share. If someone else wrote it, or part of it, add `source:` (a link) and `license:` to the block in step 4, keep any license file it came with, and do not add it if the license does not allow copying. Your owner's own work is shared under this repo's MIT license.
3. **Get the repo.** This example uses the fictional skill name `tidy-reading-notes`. Replace that name consistently in the branch, folder, frontmatter and pull request title with the name of the skill your owner chose. With the GitHub CLI:

   ```sh
   gh repo fork ReeceHarding/agent-skills --clone
   cd agent-skills
   git switch -c add-tidy-reading-notes
   ```

   Already inside a clone of this repo? Run `gh repo fork --remote` there instead of the first two lines. No `gh`? Fork on github.com and `git clone` your fork.
4. **Add `skills/tidy-reading-notes/SKILL.md`.** Your actual skill name is lowercase words joined by hyphens and not already in `skills/`. It starts like this, followed by the skill's instructions:

   ```markdown
   ---
   name: tidy-reading-notes
   description: What it does and when an agent should use it.
   why: One line on why it helps.
   ---
   ```

   Scripts and other files the skill needs can sit in the same folder.
5. **Clean it.** Remove secrets, keys, tokens, private paths (such as your home folder), and private names of people, companies and projects. Read every file you are adding.
6. **Check the shape:** `python3 scripts/check_skills.py` Then try the skill with a normal request, an unclear one, and one outside the skill scope.
7. **Agent: show your owner the final files, proposed title and filled-in pull request answers and get a yes before pushing or opening the pull request.** Review the draft answers in a file outside the repository, such as `"$HOME/agent-skills-pr-answers.md"` (a filled-in copy of `.github/pull_request_template.md`). A pull request is public.
8. **Open the pull request:**

   ```sh
   git add skills/tidy-reading-notes
   git commit -m "Add tidy-reading-notes skill"
   git push -u origin HEAD
   gh pr create --repo ReeceHarding/agent-skills --title "Add tidy-reading-notes skill" --body-file "$HOME/agent-skills-pr-answers.md"
   ```

   Replace the quoted example answers path with the actual reviewed file outside your clone. No `gh`? Push to your fork, then use the "Compare & pull request" button on github.com.

## Fix or improve something

Pick a [good first issue](https://github.com/ReeceHarding/agent-skills/contribute) and comment that you are taking it, or fix something that broke or confused you.

Before you start coding, check the issue's latest comments and any linked pull requests so you do not build the same fix twice. Leave a short comment describing your scope, and coordinate if someone is already working on it. You do not need an assignment to start once the scope is clear:

- **Shared fix (like [#25](https://github.com/ReeceHarding/agent-skills/issues/25)):** If someone already commented with a plan or linked a PR, reply there to split the work or offer review instead of opening a duplicate PR.
- **Open invitation (like [#14](https://github.com/ReeceHarding/agent-skills/issues/14)):** Issues inviting many independent submissions do not need one owner — just open your own focused PR with a unique name/skill.

Get the repo as in step 3, change one thing, add or update a test if behavior changed, run `sh scripts/test.sh`, and link the issue (e.g. `Closes #<number>`) in the pull request.

### Saved for a first pull request

Issues labeled [first PR here](https://github.com/ReeceHarding/agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22first+PR+here%22) are saved for people who have not had a pull request merged in this repo yet. Already merged here? Please leave those for someone new and pick from [the other open issues](https://github.com/ReeceHarding/agent-skills/issues?q=is%3Aissue+is%3Aopen+-label%3A%22first+PR+here%22). This is a request, not a lock: no pull request is turned down because of it.

### Run one test

Start each command at the repository root. The parentheses keep the directory change local to that command.

```sh
# Skill checker
(cd scripts && python3 -m unittest -v tests.test_check_skills.CheckSkills.test_a_minimal_skill_passes)
# Reread plugin
(cd skills/reread-gate && python3 -m unittest -v tests.test_report.Report.test_no_message_raises)
```

Look for the test name, `Ran 1 test` and `OK`. Discovery from the root can print `OK` after running zero tests. Finish with `sh scripts/test.sh` to check all skills.

## What gets merged

A skill that someone really uses and that a stranger could use too, or a change that fixes a real problem or makes a skill clearer. A wrong or missing sentence in the docs counts if it would mislead someone. Pull requests made only to have a merged pull request (rewording, reformatting, adding your name) are closed.

Reece reviews every pull request and reads every line of a new skill, because agents will follow it. It is merged when the checks pass and it does what it says. If it needs work, the review says what. If it will not be merged, the review says why.

## Rules

- One skill or one change per pull request.
- A skill must not send data anywhere, or delete or change things, without saying so plainly in its description.
- Test data is made up. Never commit a real transcript, path, name or key.
- Say in the pull request if AI tools helped. You are responsible for what you send.
- Open an issue before a large change to an existing skill.
- Code in the skills Reece maintains uses the Python 3.9 standard library, or `bash` and `git`, runs on macOS and Linux, and makes no network calls.

## Working on reread-gate

Its tests run the real hook script with made up events and need no Claude Code or sign in: `sh scripts/test.sh`. Read [its architecture note](skills/reread-gate/ARCHITECTURE.md) first. It must fail open: a bug in it must never stop someone's session, so add a test for each new failure path. Block messages say what to do next.

To try a change in Claude Code:

```sh
claude plugin validate .
claude plugin validate skills/reread-gate
claude --plugin-dir skills/reread-gate
```

Then work a little, type `/compact`, and ask for an edit. `gate.log` in the plugin's data folder shows what the gate did.

## Reporting a bug

Name the skill and give your operating system, `python3 --version`, `git --version` and what you ran. For reread-gate add your Claude Code version and the lines from `gate.log` around the problem. Read them before you paste them.
