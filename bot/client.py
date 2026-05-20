
import hashlib
import hmac
import os
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logging

logger = setup_logging().getChild("client")

BASE_URL = os.getenv("BINANCE_TESTNET_BASE_URL", "https://testnet.binancefuture.com")

API_KEY    = os.getenv("BINANCE_TESTNET_API_KEY", "")
API_SECRET = os.getenv("BINANCE_TESTNET_API_SECRET", "")


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx response or an error code."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """Thin, reusable HTTP client for Binance Futures Testnet."""

    def __init__(
        self,
        api_key: str = API_KEY,
        api_secret: str = API_SECRET,
        base_url: str = BASE_URL,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError(
                "API credentials are missing. "
                "Set BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET environment variables."
            )
        self._api_key    = api_key
        self._api_secret = api_secret
        self._base_url   = base_url.rstrip("/")
        self._timeout    = timeout
        self._session    = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})


    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append a server timestamp and HMAC-SHA256 signature to *params*."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params


    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        logger.debug("HTTP %s %s", response.status_code, response.url)
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error("API error response: %s", data)
            raise BinanceAPIError(code=data["code"], message=data.get("msg", "Unknown error"))

        if not response.ok:
            logger.error("HTTP error %s: %s", response.status_code, data)
            response.raise_for_status()

        logger.debug("Response payload: %s", data)
        return data

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, signed: bool = False) -> Dict[str, Any]:
        params = params or {}
        if signed:
            params = self._sign(params)
        logger.debug("GET %s params=%s", endpoint, {k: v for k, v in params.items() if k != "signature"})
        response = self._session.get(f"{self._base_url}{endpoint}", params=params, timeout=self._timeout)
        return self._handle_response(response)

    def post(self, endpoint: str, params: Optional[Dict[str, Any]] = None, signed: bool = True) -> Dict[str, Any]:
        params = params or {}
        if signed:
            params = self._sign(params)
        log_params = {k: v for k, v in params.items() if k != "signature"}
        logger.info("POST %s params=%s", endpoint, log_params)
        response = self._session.post(f"{self._base_url}{endpoint}", params=params, timeout=self._timeout)
        return self._handle_response(response)
