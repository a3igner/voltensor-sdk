"""VOLτENSOR client — a thin, typed wrapper over the REST API.

Every MCP tool is also reachable as a REST endpoint `/v1/{tool}`. This client
exposes each tool as a Python method, discovered from `/v1/tools` at first use
so the client and the server can never drift. A pandas option turns a tool's
`rows` into a DataFrame.

Usage::

    import voltensor

    client = voltensor.Client(api_key="vt_live_...")
    client.vol_surface_hk__surface(hk_ticker="0700", expiry="2026-12")
    client.universe__list()            # -> {"rows": [...], "as_of": "..."}
    client.to_frame(client.universe__list())   # -> pandas.DataFrame

The same key and quota serve the MCP endpoint and the REST endpoint — this
client is just another skin over the one kernel.
"""

from __future__ import annotations

import json as _json
from typing import Any, Optional

import requests

DEFAULT_BASE_URL = "https://api.voltensor.com"


class VoltensorError(Exception):
    """Raised when the API returns an error (auth, quota, bad arguments)."""

    def __init__(self, status: int, message: str, code: str = ""):
        self.status = status
        self.code = code
        super().__init__(f"[{status}] {message}" + (f" ({code})" if code else ""))


class Client:
    """A client for the VOLτENSOR REST API.

    Parameters
    ----------
    api_key:
        A `vt_live_...` key from your account dashboard. Required unless the
        server is reached without auth (never the public endpoint).
    base_url:
        Override the endpoint (default https://api.voltensor.com).
    timeout:
        Per-request timeout in seconds.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ):
        self.api_key = api_key or ""
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._tools: Optional[dict[str, dict]] = None

    # -- low-level ---------------------------------------------------------

    def _headers(self) -> dict:
        h = {"Accept": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _request(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.base_url}{path}"
        try:
            r = self._session.request(
                method, url, headers=self._headers(), timeout=self.timeout, **kwargs
            )
        except requests.RequestException as e:
            raise VoltensorError(0, f"request failed: {e}") from e
        if r.status_code >= 400:
            try:
                body = r.json()
                msg = body.get("error") or body.get("message") or r.text
                code = body.get("code", "")
            except Exception:
                msg, code = r.text, ""
            raise VoltensorError(r.status_code, str(msg)[:300], code)
        if not r.content:
            return {}
        return r.json()

    # -- discovery ---------------------------------------------------------

    @property
    def tools(self) -> dict[str, dict]:
        """The server's tool catalogue, keyed by tool name (cached)."""
        if self._tools is None:
            data = self._request("GET", "/v1/tools")
            self._tools = {t["name"]: t for t in data.get("tools", [])}
        return self._tools

    def list_tools(self) -> list[str]:
        """Sorted list of available tool names."""
        return sorted(self.tools)

    def tool(self, name: str, **params) -> dict:
        """Call any tool by name with keyword parameters."""
        return self._request("GET", f"/v1/{name}", params=params or None)

    # -- named convenience endpoints ---------------------------------------

    def coverage(self) -> dict:
        """Covered tickers / expiries / strikes (alias of universe__list)."""
        return self._request("GET", "/v1/coverage")

    def vol_surface(self, hk_ticker: str, **params) -> dict:
        """Fitted vol surface slice for a ticker (alias)."""
        return self._request(
            "GET", f"/v1/vol-surface/{hk_ticker}", params=params or None
        )

    def price(self, **params) -> dict:
        """GMC + Local Vol fair value (alias of otc_pricing__price)."""
        return self._request("GET", "/v1/price", params=params or None)

    def verify(self, **params) -> dict:
        """Audit certificate (alias of audited_pricing__verify)."""
        return self._request("POST", "/v1/verify", json=params or None)

    # -- pandas convenience ------------------------------------------------

    @staticmethod
    def to_frame(result: dict, key: str = "rows"):
        """Return a tool's rows as a pandas.DataFrame (requires pandas)."""
        import pandas as pd  # noqa: I001  (optional dependency)

        rows = result.get(key, []) if isinstance(result, dict) else result
        return pd.DataFrame(rows)

    # -- dynamic tool methods ----------------------------------------------

    def __getattr__(self, name: str):
        """Expose every server tool as a method (e.g. client.ads__index())."""
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            tools = object.__getattribute__(self, "tools")
        except VoltensorError:
            raise AttributeError(name)
        if name not in tools:
            raise AttributeError(f"unknown tool {name!r} (call list_tools())")

        def call(**params):
            return self._request("GET", f"/v1/{name}", params=params or None)

        call.__name__ = name
        call.__doc__ = tools[name].get("description", "")
        return call

    def __repr__(self) -> str:  # pragma: no cover
        key = f"{self.api_key[:4]}…" if self.api_key else "none"
        return f"<voltensor.Client base={self.base_url} key={key}>"


def __getattr__(name: str):
    """Module-level convenience: voltensor.vol_surface_hk__surface(...) via a
    shared default client when an API key is set in VOLTENSOR_API_KEY."""
    import os

    if name.startswith("_"):
        raise AttributeError(name)
    key = os.environ.get("VOLTENSOR_API_KEY", "")
    client = Client(api_key=key)
    try:
        tools = client.tools
    except VoltensorError:
        raise AttributeError(name)
    if name not in tools:
        raise AttributeError(name)

    def call(**params):
        return client.tool(name, **params)

    call.__name__ = name
    call.__doc__ = tools[name].get("description", "")
    return call


__all__ = ["Client", "VoltensorError", "to_frame"]
