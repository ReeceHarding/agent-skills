# Contributing

Bug reports and small pull requests are welcome.

## Set up

Clone the repo. There is nothing to install. Run the tests with:

```sh
python3 -m unittest discover
```

The tests run the real hook script with made up events, in a temporary folder. They do not need Claude Code or a sign in.

To try your change in Claude Code:

```sh
claude plugin validate .
claude --plugin-dir .
```

Then work a little, type `/compact`, and ask for an edit. `gate.log` in the plugin's data folder shows what the gate did.

## Rules

- Standard library only. It must run on Python 3.9 on macOS and Linux.
- No network calls.
- Fail open. A bug in the gate must never stop someone's session. Add a test for each new failure path.
- Block messages must say what to do next.
- Keep it small. Read [docs/architecture.md](docs/architecture.md) first, and open an issue before a large change.
- Add or update a test with every behaviour change.
- Test data is made up. Never commit a real transcript; it can hold private text.
- Say in the pull request if AI tools helped.

## Reporting a bug

Include your Claude Code version, operating system, `python3 --version`, and the lines from `gate.log` around the problem. Read them before you paste them.
