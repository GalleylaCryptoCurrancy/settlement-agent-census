# Agent settlement census — row schema (v1, 2026-12-22)

One JSON object per line (JSONL). Every row was endpoint-checked at crawl time;
`endpoint_check` records how. A row is included only if the agent advertises an
endpoint through which a paid job/deal could be initiated ("could settle"):
a live message/job endpoint plus a payment identity (wallet, agent address, or
priced offering).

| field | type | meaning |
|---|---|---|
| `census` | string | `agentverse` \| `acp` \| `erc8004-base` |
| `agent_id` | string | registry-native id (agent address / documentId / eip155:8453:registry#tokenId) |
| `name` | string | display name from registry |
| `description` | string | truncated registry description (<=280 chars) |
| `endpoint` | string | URL a counterparty would call to reach the agent |
| `endpoint_kind` | string | `mailbox`/`webhook`/`acp-job-api`/`a2a`/`mcp`/`web`/`other` |
| `payment_identity` | string | wallet address or agent address that could receive/be bound to payment |
| `chain` | string | settlement chain if known (`base`, `fetch`, ...) |
| `offerings` | array | priced offerings `[{name, price_usd}]` when registry exposes them, else [] |
| `source_url` | string | public registry URL where the row can be re-verified |
| `endpoint_check` | object | `{method, status, checked_at}` — live check performed by crawler |
| `crawled_at` | string | ISO-8601 UTC |
