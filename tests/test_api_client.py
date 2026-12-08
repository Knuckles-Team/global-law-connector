"""Tests of the Global Law Connector client logic. SDK behavior is tested by the SDK plugin."""

from unittest.mock import MagicMock

from global_law_connector.api_client import Api


def test_each_operation_calls_its_endpoint():
    http = MagicMock()
    api = Api(http)
    api.get_item("1")
    api.create_item("a")
    api.update_item("1", "b")
    api.delete_item("1")
    http.get.assert_called_once_with("/items/1")
    http.post.assert_called_once_with("/items", json={"name": "a"})
    http.put.assert_called_once_with("/items/1", json={"name": "b"})
    http.delete.assert_called_once_with("/items/1")
