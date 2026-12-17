# Panoptes

Find, triage and fix security findings, run scans and request pentests from your coding agent.

Panoptes is a security testing platform for software teams. This plugin connects your agent to the hosted Panoptes MCP server, so it can read the findings in your workspace with the evidence for each one, triage them, open a pull request that fixes a finding, start a scan and request a pentest of an asset you have verified you own.

![Panoptes](assets/logo.png)

## What your agent can do

- Read findings from code, dependencies, containers, cloud and pentests.
- Triage: ignore, snooze or change the severity of a finding, with a reason.
- Fix: open a pull request that fixes a finding, then check that the fix worked.
- Scan: list scans and start a new one.
- Pentest: request a pentest of an asset you own, follow it and read the report.
- Track: open a ticket for a finding in your issue tracker.

## Setup

1. Create a free account at https://app.pnpts.com and add an asset.
2. Install this plugin.
3. The first time a Panoptes tool is used, your browser opens. Sign in to Panoptes and approve the connection.

There is no key to copy and nothing to run locally. The plugin contains only configuration and one skill; the server is hosted at mcp.pnpts.com.

## What the connection can reach

- Only the workspace of the account you sign in with.
- Your role applies. Members are read-only. Admins and owners can also triage, fix and start scans.
- It cannot manage members, billing or workspace settings.
- Pentests run only on assets your organization has verified it owns.

## Data

The plugin sends nothing by itself. Tool calls go to mcp.pnpts.com, operated by Panoptes Security LLC, and return data from your own workspace. Privacy policy: https://pnpts.com/privacy/. Terms: https://pnpts.com/terms/.

## Support

Documentation: https://pnpts.com/mcp/. Contact: contact@pnpts.com.

## License

MIT. See LICENSE.
