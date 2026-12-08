"""The Global Law Connector API operations. The SDK serves one MCP tool per public method.

The HTTP verb in each docstring sets the tool's risk class: GET is read-only,
PUT and POST write, DELETE is destructive and asks the caller to confirm.
"""

from typing import Any


class Api:
    """One method per Global Law Connector API operation."""

    def __init__(self, http: Any) -> None:
        self._http = http

    def get_item(self, item_id: str) -> dict[str, Any]:
        """GET /items/{item_id}: read one item by id."""
        return self._http.get(f"/items/{item_id}").json()

    def create_item(self, name: str) -> dict[str, Any]:
        """POST /items: create an item."""
        return self._http.post("/items", json={"name": name}).json()

    def update_item(self, item_id: str, name: str) -> dict[str, Any]:
        """PUT /items/{item_id}: replace an item by id."""
        return self._http.put(f"/items/{item_id}", json={"name": name}).json()

    def delete_item(self, item_id: str) -> dict[str, Any]:
        """DELETE /items/{item_id}: delete an item by id."""
        return self._http.delete(f"/items/{item_id}").json()
