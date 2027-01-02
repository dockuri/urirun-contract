# Author: Tom Sapletta · https://tom.sapletta.com
# Part of the ifURI solution.
"""Publish deterministic operation descriptors from an existing contract map.

A descriptor is a projection of one ``Contract``: it never carries a handler, credentials or any
other execution authority. The single source stays the connector's ``CONTRACTS`` mapping; this
module only derives JSON Schema views, effect metadata, an optional search label and a content
digest from it.
"""
from __future__ import annotations

import hashlib
import json
import os
from typing import Any

from urirun_contract.contract_jsonschema import to_json_schema
from urirun_contract.contract_scaffold import route_key

DESCRIPTOR_SCHEMA = "urirun.operation-descriptor/v1"
DESCRIPTOR_SCHEMA_VERSION = 1


def canonical_uri(route: str) -> str:
    """Return the stable operation URI for ``route`` (empty path segments collapsed)."""
    if not isinstance(route, str) or not route.strip():
        raise ValueError("operation route must be a non-empty string")
    value = route.strip()
    if "://" in value:
        scheme, remainder = value.split("://", 1)
        path = "/".join(segment for segment in remainder.split("/") if segment)
        return f"{scheme.strip().lower()}://{path}"
    return "/".join(segment for segment in value.split("/") if segment)


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def content_digest(body: dict) -> str:
    """Digest the descriptor body; identical bodies give identical digests."""
    return "sha256:" + hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()


def operation_descriptor(route: str, contract: Any, label: str | None = None) -> dict:
    """Build one descriptor from ``Contract`` without adding anything to it."""
    body: dict[str, Any] = {
        "schema": DESCRIPTOR_SCHEMA,
        "uri": canonical_uri(route),
        "version": str(contract.version),
        "label": label or "",
        "input": to_json_schema(contract.inp),
        "output": to_json_schema(contract.out),
        "effects": {
            "effect": contract.effect,
            "mutates": contract.effect == "command",
            "reversible": bool(contract.reversible),
            "inverseRoute": contract.inverse_route or None,
        },
    }
    body["digest"] = content_digest(body)
    return body


def operation_descriptors(contracts: dict, labels: "dict[str, str] | None" = None) -> dict:
    """``{route: Contract}`` -> ``{canonical uri: descriptor}``, one descriptor per operation."""
    labels = labels or {}
    descriptors: dict[str, dict] = {}
    for route, contract in contracts.items():
        label = labels.get(route) or labels.get(route_key(route)) or ""
        uri = canonical_uri(route)
        if uri in descriptors:
            raise ValueError(f"two contract routes share the operation URI {uri!r}")
        descriptors[uri] = operation_descriptor(route, contract, label=label)
    return descriptors


def descriptor_document(contracts: dict, labels: "dict[str, str] | None" = None) -> dict:
    """Serializable export of the descriptors; identical to the Python API mapping."""
    return {
        "schemaVersion": DESCRIPTOR_SCHEMA_VERSION,
        "source": "connector CONTRACTS (dataclass) - GENERATED, do not hand-edit",
        "descriptors": operation_descriptors(contracts, labels),
    }


def write_descriptors(contracts: dict, labels: "dict[str, str] | None" = None,
                      out_dir: str = ".") -> list[str]:
    """Write ``operations.json`` (descriptors only); existing contract exports are untouched.

    Nothing is written when a descriptor references an operation that is not published.
    """
    document = descriptor_document(contracts, labels)
    assert_references_resolve(document["descriptors"])
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "operations.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(document, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return [path]


def references(descriptor: dict) -> list[str]:
    """Routes referenced by a descriptor (inverse route and declared output inverse paths)."""
    refs: set[str] = set()
    inverse = descriptor.get("effects", {}).get("inverseRoute")
    if isinstance(inverse, str) and inverse:
        refs.add(inverse)

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "path" and isinstance(value, dict) and isinstance(value.get("const"), str):
                    refs.add(value["const"])
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(descriptor.get("output"))
    return sorted(refs)


def unresolved_references(descriptors: dict) -> list[str]:
    """References that do not resolve to another descriptor in the same document."""
    available: set[str] = set()
    for uri in descriptors:
        available.add(uri)
        available.add(route_key(uri))
    missing: set[str] = set()
    for descriptor in descriptors.values():
        for ref in references(descriptor):
            if ref not in available and route_key(ref) not in available:
                missing.add(ref)
    return sorted(missing)


def assert_references_resolve(descriptors: dict) -> None:
    """Raise when a descriptor references an operation that is not published."""
    missing = unresolved_references(descriptors)
    if missing:
        raise ValueError(f"unresolved operation reference(s): {', '.join(missing)}")


def _check_type(name: str, value: Any, where: str) -> None:
    if name == "string":
        ok = isinstance(value, str)
    elif name == "integer":
        ok = isinstance(value, int) and not isinstance(value, bool)
    elif name == "number":
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif name == "boolean":
        ok = isinstance(value, bool)
    elif name == "object":
        ok = isinstance(value, dict)
    elif name == "array":
        ok = isinstance(value, list)
    else:
        ok = True
    if not ok:
        raise ValueError(f"{where}: expected {name}, got {type(value).__name__}")


def _validate_schema(node: Any, value: Any, where: str) -> None:
    if not isinstance(node, dict):
        raise ValueError(f"{where}: unsupported schema node")
    if "oneOf" in node:
        errors = []
        for index, alternative in enumerate(node["oneOf"]):
            try:
                _validate_schema(alternative, value, f"{where}|oneOf[{index}]")
                return
            except ValueError as exc:
                errors.append(str(exc))
        raise ValueError(f"{where}: matched none of oneOf -> {errors}")
    if "anyOf" in node:
        for alternative in node["anyOf"]:
            try:
                _validate_schema(alternative, value, where)
                return
            except ValueError:
                pass
        raise ValueError(f"{where}: matched none of anyOf")
    if "const" in node:
        if value != node["const"]:
            raise ValueError(f"{where}: {value!r} does not equal {node['const']!r}")
        return
    if "enum" in node:
        if value not in node["enum"]:
            raise ValueError(f"{where}: {value!r} is not one of {node['enum']!r}")
        return
    if node.get("type") == "object":
        if not isinstance(value, dict):
            raise ValueError(f"{where}: expected object, got {type(value).__name__}")
        if "properties" not in node:
            return  # the free-form "obj" token declares no keys
        properties = node["properties"]
        unknown = sorted(str(key) for key in value if key not in properties)
        if unknown:
            raise ValueError(f"{where}: unknown argument(s): {', '.join(unknown)}")
        for required in node.get("required", []):
            if required not in value:
                raise ValueError(f"{where}: missing required key {required!r}")
        for key, item in value.items():
            _validate_schema(properties[key], item, f"{where}.{key}")
        return
    if node.get("type") == "array":
        if not isinstance(value, list):
            raise ValueError(f"{where}: expected array, got {type(value).__name__}")
        items = node.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                _validate_schema(items, item, f"{where}[{index}]")
        return
    if "type" in node:
        _check_type(node["type"], value, where)


def validate_arguments(descriptor: dict, arguments: dict) -> dict:
    """Validate arguments against a descriptor input.

    An unknown argument is rejected at every level, except inside a free-form ``obj``.
    """
    if not isinstance(arguments, dict):
        raise TypeError("arguments must be a mapping")
    uri = descriptor.get("uri", "operation")
    schema = descriptor.get("input", {"type": "object", "properties": {}})
    _validate_schema(schema, arguments, uri)
    return arguments
