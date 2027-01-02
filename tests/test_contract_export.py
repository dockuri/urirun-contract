import json
import sys
from types import SimpleNamespace

import pytest

from urirun_contract import Contract, Wire
from urirun_contract.contract_descriptors import operation_descriptors
from urirun_contract.contract_export import main, neutral_document, schema_document, write_artifacts
from urirun_contract.contract_typescript import to_typescript


CONTRACTS = {
    "db/query/get": Contract(
        version="v1",
        effect="query",
        inp={"id": "str", "fields": "?list"},
        out={"oneOf": [
            {"kind": "const:row", "id": "str", "cols": ["str"]},
            {"kind": "const:row", "missing": "const:true"},
        ]},
        errors=("not-found",),
        examples=(
            {"payload": {"id": "u1"},
             "result": {"ok": True, "kind": "row", "id": "u1", "cols": ["a", "b"]}},
        ),
    ),
    "db/command/put": Contract(
        version="v1",
        effect="command",
        reversible=True,
        inverse_route="db/command/put",
        inp={"id": "str", "value": "str"},
        out={"action": "const:put", "inverse": "?obj"},
        examples=(
            {"payload": {"id": "u1", "value": "x"},
             "result": {"ok": True, "action": "put",
                        "inverse": {"path": "db/command/put", "args": {"id": "u1", "value": "old"}}}},
        ),
    ),
}
WIRES = [Wire("db/query/get", "db/command/put", {"id": "id"}, note="row id -> put id")]


def test_neutral_document_shape():
    doc = neutral_document(CONTRACTS, WIRES)
    assert doc["schemaVersion"] == 1
    assert set(doc["contracts"]) == {"db/query/get", "db/command/put"}
    assert doc["contracts"]["db/query/get"]["inverseRoute"] is None
    assert doc["contracts"]["db/command/put"]["inverseRoute"] == "db/command/put"
    assert doc["contracts"]["db/query/get"]["inp"] == {"id": "str", "fields": "?list"}
    assert doc["wires"] == [{"producer": "db/query/get", "consumer": "db/command/put",
                             "mapping": {"id": "id"}, "note": "row id -> put id"}]


def test_json_schema_export():
    doc = schema_document(CONTRACTS)
    put_in = doc["routes"]["db/command/put"]["input"]
    assert put_in["type"] == "object"
    assert put_in["properties"]["value"] == {"type": "string"}
    assert set(put_in["required"]) == {"id", "value"}
    get_out = doc["routes"]["db/query/get"]["output"]
    assert "oneOf" in get_out and len(get_out["oneOf"]) == 2


def test_typescript_export():
    ts = to_typescript(CONTRACTS)
    assert "export type In_db_command_put = {" in ts
    assert '"value": string;' in ts
    assert "[k: string]: unknown;" in ts
    assert "export interface Contracts {" in ts
    assert '"db/query/get": { input: In_db_query_get; output: Out_db_query_get };' in ts


def test_write_artifacts(tmp_path):
    written = write_artifacts(CONTRACTS, WIRES, str(tmp_path))
    names = {p.rsplit("/", 1)[-1] for p in written}
    assert names == {"contracts.json", "contracts.schema.json", "contracts.d.ts"}
    assert (tmp_path / "ts" / "contracts.d.ts").exists()


def test_command_also_writes_operation_descriptors(tmp_path, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "demo_contracts",
                        SimpleNamespace(CONTRACTS=CONTRACTS, WIRES=WIRES))
    assert main(["demo_contracts", str(tmp_path / "out")]) == 0
    assert "wrote 4 artifacts" in capsys.readouterr().out
    document = json.loads((tmp_path / "out" / "operations.json").read_text(encoding="utf-8"))
    assert document["descriptors"] == operation_descriptors(CONTRACTS)
    write_artifacts(CONTRACTS, WIRES, str(tmp_path / "before"))
    for name in ("contracts.json", "contracts.schema.json", "ts/contracts.d.ts"):
        assert (tmp_path / "out" / name).read_bytes() == (tmp_path / "before" / name).read_bytes()


def test_command_writes_nothing_when_a_reference_is_broken(tmp_path, monkeypatch):
    broken = {"db/command/put": Contract(
        effect="command", reversible=True, inverse_route="db/command/missing",
    )}
    monkeypatch.setitem(sys.modules, "demo_contracts", SimpleNamespace(CONTRACTS=broken))
    with pytest.raises(ValueError, match="db/command/missing"):
        main(["demo_contracts", str(tmp_path / "out")])
    assert not (tmp_path / "out").exists()
