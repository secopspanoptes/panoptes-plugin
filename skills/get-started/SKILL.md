---
name: get-started
description: Use when the user has just installed the Panoptes plugin, connected their workspace, or asks whether Panoptes is working. Checks the connection and shows what the workspace contains.
---

# Getting started with Panoptes

Panoptes connects your agent to the user's Panoptes workspace: security findings across code,
dependencies, containers, cloud and pentests, plus scans, fixes, tickets and pentest requests.

1. Call `list_workspaces` and `usage_status` first. This confirms the connection and tells you
   which workspace the user is acting in and what their plan includes.
2. If the tools ask for authorization, the client opens the user's browser. Ask them to sign in
   to Panoptes and approve the connection, then retry the call.
3. Once connected, call `list_targets` and a small `search_findings` query (for example
   `limit: 5`) to show what the workspace holds. Report only what the tools return; never invent
   a finding, severity, count or fix version.
4. Point the user to the skill for the task they want next: triage or fix a finding, start a scan
   of a verified asset, or request a pentest. Before any write action, say what will change and
   get a clear yes.
