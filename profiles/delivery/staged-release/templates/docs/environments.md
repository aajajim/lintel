# Environments

| | DEV | UAT | PROD |
|---|---|---|---|
| Address |  |  |  |
| Deployed from | `main`, automatically | `release/<version>`, on request | accepted release, by a person |
| Who may trigger a deployment |  |  |  |
| Database |  |  |  |
| Data, and how it is refreshed |  |  |  |
| File storage |  |  |  |
| External systems connected to |  |  |  |
| Who has access |  |  |  |
| Where configuration and secrets live |  |  |  |

## People

- Business owner who signs off a release:
- Person who may sign off an urgent fix:
- Person who triggers production deployments:
- Testers:

## How results come back

Where testers send their results file, and who places it in
`docs/releases/<version>/results/`.
