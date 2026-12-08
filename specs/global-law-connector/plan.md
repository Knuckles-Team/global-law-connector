# CONN-GLOBAL-LAW-CONNECTOR — Plan

## Architecture

`global_law_connector/api_client.py` holds one method per operation. `global_law_connector/auth.py` builds the client. The SDK `Connector` and `run` entry serve one tool per method.

## Interfaces

Entry point `scion_sdk.connector`: `global-law-connector = "global_law_connector:connector"`.
