# Skill review checklist

Use this checklist when adding or updating an agent skill. A clear skill should be easy to trigger correctly, safe to run, and simple to verify.

## Purpose and scope

- State the task the skill handles and the tasks it should not handle.
- Describe the expected inputs and the final output.
- Note required tools, files, accounts, or permissions.
- Keep examples realistic and remove private data from them.

## Instructions

1. Put the most important steps in the order they should happen.
2. Explain how to handle missing information and failed tool calls.
3. Mark actions that need user approval before they are taken.
4. Avoid instructions that conflict with each other or with the skill description.
5. Keep reference material separate from the main workflow where practical.

## Testing

- Try one normal request, one unclear request, and one request outside the skill scope.
- Confirm that the skill asks for approval before external or irreversible actions.
- Check that the final response states what was done and what remains uncertain.
- Update the description if testing shows the skill triggers too often or not often enough.

## Maintenance

Review the skill when its tools, file formats, or approval rules change. Remove stale examples so future agents do not copy outdated behaviour.
