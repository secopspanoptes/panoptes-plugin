---
name: panoptes-security
description: Use when the user asks about security findings, vulnerabilities, scans or pentests in their Panoptes workspace, or wants to triage or fix a finding. Explains which Panoptes tool to call for each task and what needs confirmation.
---

# Working with Panoptes

Panoptes holds the security findings for the user's workspace: code, dependencies, containers, cloud and pentests. Use the Panoptes tools for anything about those findings. Never invent a finding, a severity or a fix version; report what the tools return.

## Reading

- Start with `security_status` for a general question, such as "are we secure?" or "what should I do next?". It says what was found, what was not checked and why. Pass on what was not checked, and never call the workspace secure because a list is empty.
- Use `search_findings` for questions about single findings. Filter by `severity`, `type`, `status`, `repo` or free text `query` before summarising, and say how many results matched.
- `list_targets` lists the workspace's assets. `list_scans` and `get_scan` show scan history.
- `list_engagements`, `list_findings`, `get_finding` and `get_report` cover pentests and their evidence.
- `usage_status` shows the plan and what is left this period. `list_workspaces` shows which workspace the connection acts in.

## Changing things

These change the workspace or reach the user's systems. Say what will happen and get a clear yes first.

- `triage_finding`: ignore, snooze, resolve or change the severity of a finding. Always pass the user's reason.
- `create_fix_pr`: opens a pull request in the user's repository. Afterwards, report the pull request link and what it changes. Use `verify_fix` only after the pull request is merged.
- `start_scan`: starts a scan of a verified asset.
- `open_finding_ticket`: opens a ticket in a tracker the user has connected.
- `submit_custom_pentest_application` and `start_engagement`: request or start a pentest. Pentests run only on assets the workspace has verified it owns, and a request is reviewed by a Panoptes operator before anything runs.

## When a tool refuses

- A read-only member cannot change anything. Tell the user an admin or owner has to do it.
- A plan limit is not an error to retry. Tell the user what the plan allows.
- An asset that is not verified cannot be scanned or tested. Point the user to the Panoptes app to verify it.
