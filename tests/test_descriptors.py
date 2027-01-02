# Author: Tom Sapletta · https://tom.sapletta.com
# Part of the ifURI solution.
"""Operation descriptors: one per contract, deterministic digest, resolvable refs, strict args."""
import json

from urirun_contract import Contract, Wire
from urirun_contract.contract_descriptors import (
    assert_references_resolve,
    canonical_uri,
    content_digest,
    descriptor_document,
    operation_descriptor,
    operation_descriptors,
    references,
    unresolved_references,
    validate_arguments,
    write_descriptors,
)
from urirun_contract.contract_export import descriptor_document as exported_document
from urirun_contract.contract_export import neutral_document, schema_document

CONTRACTS = {
    "db/query/get": Contract(
        version="v1",
        effect="query",
        inp={"id": "str", "fields": "?list"},
        out={"oneOf": [
            {"kind": "const:row", "id": "str", "cols": ["str"]},
            {"kind": "const:row", "missing": "const:true"},
        ]},
    ),
    "db/command/put": Contract(
        version="v1",
        effect="command",
        reversible=True,
        inverse_route="db/command/put",
        inp={"id": "str", "value": "str"},
        out={"action": "const:put", "inverse": {"path": "const:db/command/put", "args": "obj"}},
    ),
}
LABELS = {"db/query/get": "Read a row"}
WIRES = [Wire("db/query/get", "db/command/put", {"id": "id"})]


def test_one_descriptor_per_operation_with_required_fields():
    descriptors = operation_descriptors(CONTRACTS, LABELS)
    assert set(descriptors) == {canonical_uri(route) for route in CONTRACTS}
    for route, contract in CONTRACTS.items():
        descriptor = descriptors[canonical_uri(route)]
        assert descriptor["schema"] == "urirun.operation-descriptor/v1"
        assert descriptor["uri"] == canonical_uri(route)
        assert descriptor["version"] == contract.version
        assert descriptor["input"]["type"] == "object"
        assert descriptor["output"]
        assert descriptor["effects"]["effect"] == contract.effect
        assert descriptor["effects"]["mutates"] == (contract.effect == "command")
        assert descriptor["effects"]["reversible"] == contract.reversible
        assert descriptor["digest"].startswith("sha256:")
    assert descriptors[canonical_uri("db/query/get")]["label"] == "Read a row"
    assert descriptors[canonical_uri("db/command/put")]["label"] == ""


def test_descriptors_derive_only_from_the_contract_map():
    descriptors = operation_descriptors(CONTRACTS)
    extra = dict(CONTRACTS)
    extra["db/query/list"] = Contract(effect="query", inp={}, out={"items": "list"})
    with_extra = operation_descriptors(extra)
    assert set(with_extra) == set(descriptors) | {canonical_uri("db/query/list")}
    assert {route: with_extra[route] for route in descriptors} == descriptors


def test_two_routes_with_one_canonical_uri_are_refused():
    contract = CONTRACTS["db/query/get"]
    try:
        operation_descriptors({"db/query/get": contract, "db//query/get": contract})
    except ValueError as exc:
        assert "db/query/get" in str(exc)
    else:
        raise AssertionError("one contract silently replaced another")


def test_digest_is_deterministic_and_schema_sensitive():
    first = operation_descriptors(CONTRACTS)
    second = operation_descriptors(CONTRACTS)
    assert first == second
    assert first[canonical_uri("db/query/get")]["digest"] == \
        second[canonical_uri("db/query/get")]["digest"]

    changed = dict(CONTRACTS)
    changed["db/query/get"] = Contract(
        version="v1",
        effect="query",
        inp={"id": "int", "fields": "?list"},
        out=CONTRACTS["db/query/get"].out,
    )
    mutated = operation_descriptors(changed)
    assert mutated[canonical_uri("db/query/get")]["digest"] != \
        first[canonical_uri("db/query/get")]["digest"]
    assert content_digest({"a": 1, "b": 2}) == content_digest({"b": 2, "a": 1})


def test_references_resolve_and_unknown_arguments_are_rejected():
    descriptors = operation_descriptors(CONTRACTS)
    assert references(descriptors[canonical_uri("db/command/put")]) == ["db/command/put"]
    assert unresolved_references(descriptors) == []
    assert_references_resolve(descriptors)

    broken = dict(CONTRACTS)
    broken["db/command/put"] = Contract(
        effect="command", reversible=True, inverse_route="db/command/missing",
    )
    assert unresolved_references(operation_descriptors(broken)) == ["db/command/missing"]

    descriptor = descriptors[canonical_uri("db/query/get")]
    assert validate_arguments(descriptor, {"id": "u1"}) == {"id": "u1"}
    try:
        validate_arguments(descriptor, {"id": "u1", "surprise": True})
    except ValueError as exc:
        assert "unknown argument" in str(exc)
    else:
        raise AssertionError("unknown argument was accepted")


def test_json_export_and_python_api_are_identical(tmp_path):
    document = descriptor_document(CONTRACTS, LABELS)
    assert document["schemaVersion"] == 1
    assert document["descriptors"] == operation_descriptors(CONTRACTS, LABELS)
    assert exported_document is descriptor_document

    written = write_descriptors(CONTRACTS, LABELS, str(tmp_path))
    assert [path.rsplit("/", 1)[-1] for path in written] == ["operations.json"]
    loaded = json.loads((tmp_path / "operations.json").read_text(encoding="utf-8"))
    assert loaded["descriptors"] == operation_descriptors(CONTRACTS, LABELS)


def test_descriptor_grants_no_execution_authority_and_exports_remain_unchanged():
    descriptor = operation_descriptor("db/query/get", CONTRACTS["db/query/get"])
    blob = json.dumps(descriptor).lower()
    for forbidden in ("handler", "execute", "credential", "password", "token", "authority"):
        assert forbidden not in blob

    neutral = neutral_document(CONTRACTS, WIRES)
    assert set(neutral) == {"schemaVersion", "source", "contracts", "wires"}
    assert "descriptors" not in neutral
    assert neutral["contracts"]["db/query/get"]["inp"] == CONTRACTS["db/query/get"].inp
    schema = schema_document(CONTRACTS)
    assert set(schema) == {"$schema", "title", "source", "routes"}
    assert "descriptors" not in schema


def _refusal(call, *args):
    try:
        call(*args)
    except ValueError as exc:
        return str(exc)
    raise AssertionError("the call was accepted")


def test_broken_reference_is_not_published(tmp_path):
    broken = {"db/command/put": Contract(
        effect="command", reversible=True, inverse_route="db/command/missing",
    )}
    assert "db/command/missing" in _refusal(write_descriptors, broken, None, str(tmp_path / "out"))
    assert not (tmp_path / "out").exists()


def test_unknown_arguments_are_rejected_at_every_level():
    descriptor = operation_descriptor("db/query/find", Contract(effect="query", inp={
        "where": {"id": "str"}, "sort": [{"by": "str"}], "extra": "?obj",
    }))
    valid = {"where": {"id": "u1"}, "sort": [{"by": "id"}], "extra": {"anything": {"goes": 1}}}
    assert validate_arguments(descriptor, valid) == valid
    in_object = _refusal(validate_arguments, descriptor, {**valid, "where": {"id": "u1", "x": 1}})
    assert "db/query/find.where: unknown argument(s): x" in in_object
    in_list = _refusal(validate_arguments, descriptor, {**valid, "sort": [{"by": "id", "y": 1}]})
    assert "db/query/find.sort[0]: unknown argument(s): y" in in_list


def test_alternative_inputs_accept_only_their_own_arguments():
    descriptor = operation_descriptor("db/query/one", Contract(effect="query", inp={
        "oneOf": [{"id": "str"}, {"name": "str"}],
    }))
    assert validate_arguments(descriptor, {"name": "a"}) == {"name": "a"}
    assert "unknown argument(s): z" in _refusal(validate_arguments, descriptor, {"id": "1", "z": 1})
