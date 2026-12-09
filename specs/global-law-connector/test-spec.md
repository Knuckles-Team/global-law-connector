# CONN-GLOBAL-LAW-CONNECTOR — Test specification

Proving tests are planned; the owning change adds each. Landed tests are marked.

| Test ID | Requirement | Proving test |
|---|---|---|
| T-001 | `CONN-GLOBAL-LAW-CONNECTOR-R001` | `tests/test_deployment.py::test_upstream_child_answers_list_jurisdictions` (landed; the stdio smoke needs a provisioned clone — it skips without one) |
| T-002 | `CONN-GLOBAL-LAW-CONNECTOR-R001` | `tests/test_deployment.py::test_request_path_makes_no_external_calls` (landed; the network-detached proof needs the image and a provisioned clone) |
| T-003 | `CONN-GLOBAL-LAW-CONNECTOR-R002` | `tests/test_tool_surface.py::test_mount_matches_recorded_tools_list_snapshot` (planned) |
| T-004 | `CONN-GLOBAL-LAW-CONNECTOR-R002` | `tests/test_tool_surface.py::test_pin_drift_fails_the_parity_test` (planned) |
| T-005 | `CONN-GLOBAL-LAW-CONNECTOR-R003` | `tests/test_tool_surface.py::test_every_served_tool_is_annotated_read_only` (planned) |
| T-006 | `CONN-GLOBAL-LAW-CONNECTOR-R004` | `tests/test_scoping.py::test_scoped_corpora_guide_passes_through_verbatim` (planned) |
| T-007 | `CONN-GLOBAL-LAW-CONNECTOR-R004` | `tests/test_scoping.py::test_every_added_corpus_records_its_license_terms` (planned) |
| T-008 | `CONN-GLOBAL-LAW-CONNECTOR-R005` | `tests/test_governor.py::test_queue_refuses_past_depth` (planned) |
| T-009 | `CONN-GLOBAL-LAW-CONNECTOR-R005` | `tests/test_governor.py::test_partial_answer_floors_pass_through` (planned) |
| T-010 | `CONN-GLOBAL-LAW-CONNECTOR-R006` | `tests/test_provenance.py::test_citation_and_caveat_fields_pass_through` (planned) |
| T-011 | `CONN-GLOBAL-LAW-CONNECTOR-R006` | `tests/test_provenance.py::test_repo_ships_no_law_text` (planned) |
| T-012 | `CONN-GLOBAL-LAW-CONNECTOR-R007` | `tests/test_pin_update.py::test_update_runs_verify_before_and_after` (planned) |
| T-013 | `CONN-GLOBAL-LAW-CONNECTOR-R007` | `tests/test_pin_update.py::test_divergence_is_refused_fast_forward_only` (planned) |
| T-014 | `CONN-GLOBAL-LAW-CONNECTOR-R008` | `tests/test_deployment.py::test_served_surface_is_registered_at_connect` (planned) |
| T-015 | `CONN-GLOBAL-LAW-CONNECTOR-R009` | `tests/test_content.py::test_prompts_and_skills_are_installed_content` (planned) |
| T-016 | `CONN-GLOBAL-LAW-CONNECTOR-R010` | `tests/test_ontology.py::test_ontology_manifest_matches_classes` (planned) |
| T-017 | `CONN-GLOBAL-LAW-CONNECTOR-R010` | `tests/test_ontology.py::test_metadata_only_ingestion_binds_types` (planned) |
| T-018 | `CONN-GLOBAL-LAW-CONNECTOR-R011` | `tests/test_delivery.py::test_spec_bundle_and_trailers_gate_green` (planned) |
