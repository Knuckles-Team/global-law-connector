# CONN-GLOBAL-LAW-CONNECTOR — Requirements

| ID | Requirement | Acceptance |
|---|---|---|
| `CONN-GLOBAL-LAW-CONNECTOR-R001` | **One tool per operation.** The connector must register each Global Law Connector API operation as its own tool. | `tests/test_api_client.py::test_each_operation_calls_its_endpoint` |
