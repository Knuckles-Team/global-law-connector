"""The one place the Global Law Connector client is declared, from SDK components."""

from scion_sdk.auth.declare import Bearer, client_factory

from .api_client import Api

# Auth scheme, TLS profile, delegation, retries and credential rotation are SDK
# components. Swap `Bearer` for `ApiKey`, `Basic`, `ClientCredentials`,
# `RefreshToken`, `SessionLogin` or `NoAuth` to match the Global Law Connector API.
_http = client_factory(
    url_env="GLOBAL_LAW_CONNECTOR_BASE_URL",
    auth=Bearer(env="GLOBAL_LAW_CONNECTOR_TOKEN"),
    tls="global-law-connector",
    delegation=True,
)


def get_client() -> Api:
    """Return the Global Law Connector client over the SDK-governed HTTP client."""
    return Api(_http())
