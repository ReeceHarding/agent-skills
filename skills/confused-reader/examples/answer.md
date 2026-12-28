# Answer: First Wrong Turn and Minimal Fix

> **Note:** The walkthrough below is a **simulated prediction** written by the author, not a transcript from a real first-time reader. Replace it with real observations when running this exercise with a fresh reader or agent.

## Intended route

Start in `demo-app/tools/checker/` (or pass the path from the repo root) so both `check.py` and `sample.cfg` resolve.

## First wrong turn

| Version | First command run at `demo-app/` | Result |
| --- | --- | --- |
| **Flawed guide** | `python3 check.py --config sample.cfg` | Fails immediately: `can't open file 'demo-app/check.py': No such file or directory`. The guide omitted the working directory. |
| **Corrected guide** | `cd tools/checker && python3 check.py --config sample.cfg` | Resolves both `check.py` and `sample.cfg` cleanly and prints `OK: 3 checks passed`. |

## Smallest fix (corrected guide)

```markdown
# Quick start

From the repository root (`demo-app/`), move into `tools/checker` and run the check:

    cd tools/checker && python3 check.py --config sample.cfg

Expected output: `OK: 3 checks passed`
```
