# Exercise: Spot the First Wrong Turn

All names and paths below are fictional. Do **not** open `answer.md` until you finish reading this prompt.

## Reader and starting state

- **Reader:** A newcomer opening this repository for the first time at the repo root (`demo-app/`).
- **Goal:** Run the sample health check and see `OK: 3 checks passed`.
- **Observable finish:** The terminal prints `OK: 3 checks passed` with exit code `0`.

## File tree

```text
demo-app/
├── README.md
└── tools/
    └── checker/
        ├── check.py
        └── sample.cfg
```

## Flawed setup guide

```markdown
# Quick start

Run the check to verify your setup:

    python3 check.py --config sample.cfg
```

## Task

1. Predict what happens when a newcomer copies that command at `demo-app/`.
2. Identify the **earliest** missing fact or wrong cue.
3. Propose the smallest edit that gets a newcomer to `OK: 3 checks passed`.
4. Compare your prediction with [answer.md](answer.md).
