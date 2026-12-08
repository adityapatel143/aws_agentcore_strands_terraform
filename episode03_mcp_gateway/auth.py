"""OAuth client-credentials auth for the Episode 3 Gateway (Cognito from Terraform)."""

import os
import threading
import time
from urllib.parse import urlparse

import boto3
import httpx

from shared import config


def require_https(name: str, url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise config.ConfigError(f"{name} must be an https:// URL without embedded credentials")
    return url


class ClientCredentialsAuth(httpx.Auth):
    """Adds a bearer token to each MCP request and refreshes it before it expires.

    The client secret is read from Cognito with your AWS credentials on demand,
    so it is never written to .env or printed.
    """

    def __init__(self, token_url: str, client_id: str, user_pool_id: str, scope: str) -> None:
        self._token_url = require_https("GATEWAY_TOKEN_URL", token_url)
        self._client_id = client_id
        self._user_pool_id = user_pool_id
        self._scope = scope
        self._token = ""
        self._expires_at = 0.0
        self._lock = threading.Lock()

    def _client_secret(self) -> str:
        cognito = boto3.client("cognito-idp", region_name=config.region())
        response = cognito.describe_user_pool_client(
            UserPoolId=self._user_pool_id, ClientId=self._client_id
        )
        return response["UserPoolClient"]["ClientSecret"]

    def token(self) -> str:
        with self._lock:
            if time.time() < self._expires_at - 60:
                return self._token
            response = httpx.post(
                self._token_url,
                data={"grant_type": "client_credentials", "scope": self._scope},
                auth=(self._client_id, self._client_secret()),
                timeout=15,
            )
            response.raise_for_status()
            body = response.json()
            self._token = body["access_token"]
            self._expires_at = time.time() + int(body.get("expires_in", 3600))
            return self._token

    def auth_flow(self, request: httpx.Request):
        request.headers["Authorization"] = f"Bearer {self.token()}"
        yield request


class StaticTokenAuth(httpx.Auth):
    def __init__(self, token: str) -> None:
        self._token = token

    def auth_flow(self, request: httpx.Request):
        request.headers["Authorization"] = f"Bearer {self._token}"
        yield request


def gateway_auth() -> httpx.Auth:
    token = os.environ.get("GATEWAY_BEARER_TOKEN", "").strip()
    if token:
        return StaticTokenAuth(token)
    return ClientCredentialsAuth(
        token_url=config.require("GATEWAY_TOKEN_URL"),
        client_id=config.require("GATEWAY_CLIENT_ID"),
        user_pool_id=config.require("GATEWAY_USER_POOL_ID"),
        scope=config.require("GATEWAY_SCOPE"),
    )
