"""Tests for reflex_base.vars.object."""

import dataclasses
import shutil
import subprocess
from typing import Any, TypedDict

import pytest
from reflex_base.vars.base import LiteralVar, Var
from reflex_base.vars.number import BooleanVar
from reflex_base.vars.object import ObjectVar


class _UserDict(TypedDict):
    name: str


@dataclasses.dataclass
class _UserDataclass:
    name: str


def _object(var_type: Any, js_expr: str = "state.maybe") -> ObjectVar:
    var = Var(_js_expr=js_expr, _var_type=var_type).guess_type()
    assert isinstance(var, ObjectVar)
    return var


@pytest.mark.parametrize(
    ("var_type", "expected_inner_type"),
    [
        (dict[str, int] | None, dict[str, int]),
        (_UserDict | None, _UserDict),
        (_UserDataclass | None, _UserDataclass),
    ],
)
def test_optional_object_contains_guards_none(var_type: Any, expected_inner_type: Any):
    """contains() on an optional ObjectVar treats null/undefined as {}."""
    maybe = _object(var_type)
    guarded = maybe._or_empty()
    assert guarded is not maybe
    assert guarded._var_type == expected_inner_type

    contains = maybe.contains("a")
    assert isinstance(contains, BooleanVar)
    assert str(contains) == 'Object.hasOwn((state.maybe ?? {}), "a")'


def test_required_object_contains_omits_null_guard():
    """contains() on a non-optional ObjectVar compiles without the null guard."""
    required = _object(dict[str, int], js_expr="state.obj")
    assert required._or_empty() is required
    assert str(required.contains("a")) == 'Object.hasOwn(state.obj, "a")'
    assert (
        str(LiteralVar.create({"a": 1}).contains("a"))
        == 'Object.hasOwn(({ ["a"] : 1 }), "a")'
    )


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is unavailable")
@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("title", "true"),
        ("missing", "false"),
    ],
)
def test_object_contains_cannot_be_shadowed_by_a_key(key: str, expected: str):
    """contains() runs the compiled expression against data holding a shadowing key.

    A dict is allowed to have a `hasOwnProperty` key, so the expression must
    check the key without calling a method on the data.
    """
    expression = str(
        LiteralVar.create({
            "title": "Release notes",
            "hasOwnProperty": "metadata",
        }).contains(key)
    )
    result = subprocess.run(
        ["node", "-e", f"console.log({expression})"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected
