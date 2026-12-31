# Frequently asked questions

## What is this repository?

It is a collection of agent skills: reusable instructions and supporting files that help an AI coding agent follow a defined workflow for a task. Each skill lives in its own folder under `skills/`.

## How do I install or use a skill?

Follow the installation steps in the README for the agent you use, then start a new agent session so the skill is loaded. If a skill is not picked up, check that it was installed in the location your agent reads and that the folder name matches the skill name.

## How do I choose a skill?

Read the description at the top of each skill folder under `skills/` and pick the one whose task and inputs match your work. `WORKFLOWS.md` explains how skills can be combined for larger jobs.

## Can I use only one skill?

Yes. Skills are independent folders, so you can install or copy a single skill without taking the whole collection. Check whether that skill references shared files in `docs/` or `scripts/` before copying it on its own.

## Why did the agent ignore a skill?

Common causes are that the session started before the skill was installed, the skill is installed for a different project or user profile, or the request did not match the skill description. Name the skill explicitly in your request and start a fresh session.

## How do I update the skills?

Pull the latest version of this repository, or reinstall through the method in the README, then start a new agent session. Review local edits before updating so your own changes are not lost.

## How do I contribute a skill?

Read `CONTRIBUTING.md` first. Keep the skill focused on one workflow, write a clear description of when it should be used, and include any scripts or references the skill needs.

## Where do I report a problem?

Open an issue with the skill name, the agent and version you used, the request you made, what you expected, and what the agent did instead. Remove private code, credentials, and customer data from examples.
