"""Lightweight, dependency-free (de)serialization for the dataclass data model.

The whole benchmark data model is expressed with :mod:`dataclasses`.  We avoid a
hard dependency on pydantic so the core harness runs on a bare Python install;
:func:`to_dict` / :func:`from_dict` provide recursive, enum- and Optional-aware
conversion between dataclass instances and plain JSON-compatible dicts.
"""

from __future__ import annotations

import dataclasses
import enum
import typing
from typing import Any, Type, TypeVar, Union, get_args, get_origin

T = TypeVar("T")

_NoneType = type(None)


def to_dict(obj: Any) -> Any:
    """Recursively convert dataclasses / enums / containers into JSON-safe data."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        out = {}
        for f in dataclasses.fields(obj):
            val = getattr(obj, f.name)
            # Drop None-valued optional fields to keep serialized cases compact.
            if val is None and _field_is_optional(f.type):
                continue
            out[f.name] = to_dict(val)
        return out
    if isinstance(obj, enum.Enum):
        return obj.value
    if isinstance(obj, dict):
        return {k: to_dict(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_dict(v) for v in obj]
    return obj


def _field_is_optional(annotation: Any) -> bool:
    origin = get_origin(annotation)
    if origin is Union:
        return _NoneType in get_args(annotation)
    return False


def _resolve_hints(cls: Type) -> dict:
    # Resolve string annotations (from `from __future__ import annotations`).
    try:
        return typing.get_type_hints(cls)
    except Exception:
        return {f.name: f.type for f in dataclasses.fields(cls)}


def from_dict(cls: Type[T], data: Any) -> T:
    """Recursively construct ``cls`` (a dataclass) from a plain dict."""
    if data is None:
        return None  # type: ignore[return-value]

    origin = get_origin(cls)
    if origin is Union:  # Optional[X] / Union[...]
        args = [a for a in get_args(cls) if a is not _NoneType]
        if len(args) == 1:
            return from_dict(args[0], data)
        # Best-effort: first arg that matches structurally.
        for a in args:
            try:
                return from_dict(a, data)
            except Exception:
                continue
        return data  # type: ignore[return-value]

    if origin in (list, typing.List):
        (item_t,) = get_args(cls) or (Any,)
        return [from_dict(item_t, v) for v in data]  # type: ignore[return-value]

    if origin in (dict, typing.Dict):
        args = get_args(cls)
        val_t = args[1] if len(args) == 2 else Any
        return {k: from_dict(val_t, v) for k, v in data.items()}  # type: ignore[return-value]

    if isinstance(cls, type) and issubclass(cls, enum.Enum):
        return cls(data)

    if dataclasses.is_dataclass(cls):
        hints = _resolve_hints(cls)
        field_names = {f.name for f in dataclasses.fields(cls)}
        kwargs = {}
        for key, val in (data or {}).items():
            if key not in field_names:
                continue  # tolerate extra keys (forward-compat)
            kwargs[key] = from_dict(hints.get(key, Any), val)
        return cls(**kwargs)  # type: ignore[return-value]

    # Primitive / Any
    return data  # type: ignore[return-value]
