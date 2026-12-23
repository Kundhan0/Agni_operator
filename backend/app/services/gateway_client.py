"""Read-only HTTP client connecting Agni_operator to agni-gateway /internal/v1/state/*."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from app.core.config import Settings

logger = logging.getLogger("agni_operator.gateway")


class GatewayStateClient:
    """Fetches live factory state strictly through read-only Gateway internal APIs.

    Never invents missing data when the Gateway is unconfigured or unreachable.
    """

    def __init__(self, settings: Settings, http_client: Optional[httpx.Client] = None) -> None:
        self.base_url = settings.gateway_base_url.strip().rstrip("/")
        self._service_key = settings.gateway_service_key.strip()
        self.timeout_seconds = settings.gateway_timeout_seconds
        self._http_client = http_client

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url)

    def _headers(self) -> Dict[str, str]:
        headers: Dict[str, str] = {}
        if self._service_key:
            headers["X-Service-Key"] = self._service_key
        return headers

    def get_state(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "available": False,
                "reason": "gateway_not_configured",
                "source_service": "gateway",
                "advisory_only": True,
            }
        url = f"{self.base_url}{path}"
        try:
            if self._http_client is not None:
                resp = self._http_client.get(url, params=params, headers=self._headers(), timeout=self.timeout_seconds)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.get(url, params=params, headers=self._headers())
            if resp.status_code != 200:
                return {
                    "available": False,
                    "reason": f"gateway_http_{resp.status_code}",
                    "source_service": "gateway",
                    "advisory_only": True,
                }
            data = resp.json()
            if isinstance(data, dict):
                data.setdefault("available", True)
                return data
            return {"available": False, "reason": "malformed_gateway_response", "source_service": "gateway"}
        except httpx.TimeoutException:
            logger.warning("Gateway state request timed out: %s", path)
            return {"available": False, "reason": "gateway_timeout", "source_service": "gateway", "advisory_only": True}
        except httpx.HTTPError as exc:
            logger.warning("Gateway state request failed (%s): %s", path, type(exc).__name__)
            return {"available": False, "reason": "gateway_unavailable", "source_service": "gateway", "advisory_only": True}

    def status(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {"configured": False, "mode": "standalone_local_db"}
        # Query lightweight root '/' to avoid circular deadlock with Gateway /api/v1/health
        res = self.get_state("/")
        return {
            "configured": True,
            "reachable": bool(res.get("available", False)),
            "gateway_service": res.get("service", "unreachable"),
        }
