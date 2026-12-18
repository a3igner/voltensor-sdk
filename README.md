# VOLτENSOR Python SDK

[![Voltensor — HK Volatility Surfaces & Audited OTC Pricing MCP connector – tool definition quality and endpoint health on Glama](https://glama.ai/mcp/connectors/com.voltensor/voltensor-mcp/badges/score.svg)](https://glama.ai/mcp/connectors/com.voltensor/voltensor-mcp)
[![mcptry](https://mcptry.com/badge/com.voltensor/voltensor-mcp)](https://mcptry.com/servers/com.voltensor/voltensor-mcp)

A thin, typed client for the VOLτENSOR API — HK equity volatility surfaces
and audited OTC pricing. It wraps the same kernel the MCP server and the REST
API serve, so a script, a notebook and an AI agent all reach identical
numbers.

## Install

```bash
pip install voltensor
```

Requires Python ≥ 3.9 and `requests`. The package is on PyPI; to work from
source instead, `pip install "voltensor @ git+https://github.com/a3igner/voltensor-sdk.git"`.

## Quick start

```python
import voltensor

client = voltensor.Client(api_key="vt_live_YOUR_KEY")

# every tool is a method — discover them
print(client.list_tools())

# the vol surface for Tencent, front expiry
r = client.vol_surface_hk__surface(hk_ticker="0700", expiry="2026-12")
print(r["rows"], r["as_of"])

# named endpoints
client.coverage()
client.price(hk_ticker="0700", structure_type="accumulator")
client.verify(hk_ticker="0700", strike_pct=0.97)

# pandas, if you want it
df = client.to_frame(r)
```

## Auth

Get a key at https://voltensor.com (dashboard → issue key). The Free tier is
1,000 calls/month. Set `VOLTENSOR_API_KEY` in the environment to use the
module-level convenience functions without constructing a client.

## How it maps to the API

| SDK | REST |
|---|---|
| `client.<tool>(...)` | `GET /v1/<tool>?...` |
| `client.coverage()` | `GET /v1/coverage` |
| `client.vol_surface("0700", ...)` | `GET /v1/vol-surface/0700?...` |
| `client.price(...)` | `GET /v1/price` |
| `client.verify(...)` | `POST /v1/verify` |

The tool catalogue is read from `/v1/tools` on first use, so the SDK can never
drift from the server — a tool added to the backend is available immediately.

## Not investment advice

Outputs are numerical calculations under stated model assumptions. They are
not offers, not executable prices, and not investment advice.
