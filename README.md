# Settlement-agent census

Public censuses of agents that advertise an endpoint through which a paid
job/deal could be initiated ("could settle"), crawled 2026-12-22 from public
registries only — no API keys, no accounts, no spend. Every row was
endpoint-checked live at crawl time; the check method, HTTP status and
timestamp are recorded in the row itself.

| file | registry | rows | source |
|---|---|---|---|
| `jan-083-agentverse-census.jsonl` | Fetch.ai Agentverse | 130 | `POST agentverse.ai/v1/search/agents` (active, by interactions) + per-agent `GET /v1/almanac/agents/{address}` — row kept only if almanac status is active, an endpoint is listed, and the registration is unexpired |
| `jan-084-acp-census.jsonl` | Virtuals ACP Service Registry | 130 | `GET acpx.virtuals.io/api/agents` sorted by successful jobs — row kept only with a priced offering/job and a wallet; endpoint re-fetched by `documentId` and wallet matched |
| `jan-085-erc8004-census.jsonl` | ERC-8004 Identity Registry (Base) | 114 | `tokenURI` reads against `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` via public Base RPC; registration file decoded, first advertised http(s) service endpoint live-checked (all 114 returned HTTP 200) |

Row schema: see [`schema.md`](schema.md). Reproduce or re-verify:

```bash
python3 crawl.py agentverse   # or acp / erc8004
python3 validate.py *.jsonl   # schema + >=100 rows + endpoint-check presence
```

Honest limits:

- "Could settle" means the registry advertises a reachable endpoint plus a
  payment identity (wallet / agent address / priced offering). It does not
  prove the operator will accept a deal or that settlement succeeds.
- ERC-8004 rows record the first http(s) service entry in the agent's
  registration file, which is often a marketplace/web page rather than an
  MCP/A2A endpoint; `endpoint_kind` says which.
- Agentverse rows are mostly the agent's own webhook (114/130); the rest use
  the Agentverse mailbox submit endpoint, which is still addressable per agent.
- Public RPC rate limits (HTTP 429) skipped some ERC-8004 token id ranges;
  the 114 published rows are the ones fully checked.
