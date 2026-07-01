from __future__ import annotations
import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .logging_config import setup_logging


TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(RuntimeError):
    """Binance returned an error response."""


class BinanceClient:
    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ) -> None:
        self.api_key = api_key or os.getenv("BINANCE_API_KEY", "")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET", "")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.logger = setup_logging()
        self._time_offset_ms = 0
        self._time_safety_ms = 1500

        if self.api_key:
            self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _ensure_credentials(self) -> None:
        if not self.api_key or not self.api_secret:
            raise BinanceAPIError(
                "Missing credentials."
            )

    def sync_time(self) -> int:
        url = f"{self.base_url}/fapi/v1/time"
        local_time = int(time.time() * 1000)
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            server_time = int(response.json()["serverTime"])
        except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
            self.logger.warning("Time sync failed; using local clock | error=%s", exc)
            self._time_offset_ms = 0
            return self._time_offset_ms

        self._time_offset_ms = server_time - local_time
        self.logger.info("Time sync | serverTime=%s | localTime=%s | offsetMs=%s", server_time, local_time, self._time_offset_ms)
        return self._time_offset_ms

    def _timestamp(self) -> int:
        if self._time_offset_ms == 0:
            self.sync_time()
        return int(time.time() * 1000) + self._time_offset_ms - self._time_safety_ms

    def _sign_params(self, params: dict[str, Any]) -> dict[str, Any]:
        self._ensure_credentials()
        signed_params = {key: value for key, value in params.items() if value is not None}
        signed_params.setdefault("recvWindow", 10000)
        signed_params["timestamp"] = self._timestamp()
        query_string = urlencode(signed_params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_params["signature"] = signature
        return signed_params

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any],
        retry_on_timestamp_error: bool = True,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        signed_params = self._sign_params(params)
        log_params = {key: value for key, value in signed_params.items() if key != "signature"}

        self.logger.info("API request | %s %s | params=%s", method.upper(), path, log_params)

        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                params=signed_params,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            self.logger.exception("Network failure | %s %s", method.upper(), path)
            raise BinanceAPIError(f"Network failure: {exc}") from exc

        try:
            payload = response.json()
        except ValueError as exc:
            self.logger.error("Invalid JSON response | status=%s | body=%s", response.status_code, response.text)
            raise BinanceAPIError("Binance returned a non-JSON response.") from exc

        self.logger.info("API response | status=%s | body=%s", response.status_code, payload)

        if response.status_code >= 400:
            if (
                retry_on_timestamp_error
                and response.status_code == 400
                and isinstance(payload, dict)
                and payload.get("code") == -1021
            ):
                self.logger.info("Timestamp rejected; syncing time and retrying once.")
                self.sync_time()
                time.sleep(0.25)
                return self._request(method, path, params, retry_on_timestamp_error=False)

            message = payload.get("msg", "Unknown API error") if isinstance(payload, dict) else payload
            raise BinanceAPIError(f"Binance API error {response.status_code}: {message}")

        return payload

    def place_order(self, **params: Any) -> dict[str, Any]:
        return self._request("POST", "/fapi/v1/order", params)

    def place_algo_order(self, **params: Any) -> dict[str, Any]:
        return self._request("POST", "/fapi/v1/algoOrder", params)
