# Troubleshooting

This guide covers common problems when using the tools and skills in this repository with AI coding agents.

## A skill is not discovered

Check that the skill folder is in the location your agent expects, that required metadata files are present and that folder and file names match the README exactly. Restart the agent session after adding or renaming skills.

## A skill loads but does not trigger

Review the skill description and trigger wording. Try a prompt that clearly matches the skill purpose, and check AGENTS.md, CLAUDE.md and WORKFLOWS.md for project level instructions that may override or conflict with the skill.

## Scripts fail to run

Confirm you are running scripts from the repository root unless the script says otherwise, check file permissions where relevant and read the full error message for missing tools or paths. The scripts folder contains helper automation used by this project.

## Plugin or marketplace metadata looks stale

Check the .claude-plugin folder and the README for the current installation path. If you changed skill names or descriptions, update any index or metadata files that list them.

## Contribution checks fail

Read CONTRIBUTING.md, rerun the failing check locally if possible and compare your change with a recent merged pull request. Keep skill changes focused and update documentation when behaviour changes.

## Still stuck?

Search existing GitHub issues first. If you open a new issue, include the agent and version you used, the skill name, the prompt or command you ran, expected and actual behaviour and any error output with secrets removed.
