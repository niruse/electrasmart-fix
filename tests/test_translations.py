"""Checks on the English texts of the setup form.

Plain JSON and AST checks: Home Assistant is not needed to run them.
Run with `python -m pytest -q` from the repository root.
"""

import ast
import json
from pathlib import Path

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "electrasmart"


def _load_en() -> dict:
    return json.loads((COMPONENT / "translations" / "en.json").read_text("utf-8"))


def _strings(node):
    """Yield (path, text) for every text in a nested translations dict."""
    stack = [("", node)]
    while stack:
        path, value = stack.pop()
        if isinstance(value, dict):
            stack.extend((f"{path}.{key}".lstrip("."), v) for key, v in value.items())
        else:
            yield path, value


def _error_keys_in_config_flow() -> set[str]:
    """Error keys the config flow passes to the form, e.g. {"base": "cannot_connect"}."""
    tree = ast.parse((COMPONENT / "config_flow.py").read_text("utf-8"))
    keys = set()
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call):
            continue
        for arg in call.args:
            if isinstance(arg, ast.Dict):
                keys.update(
                    v.value
                    for v in arg.values
                    if isinstance(v, ast.Constant) and isinstance(v.value, str)
                )
    return keys


def test_en_has_no_unresolved_key_reference():
    # `[%key:...%]` is resolved only by Home Assistant core's translation build.
    # A custom integration's en.json is shown as it is.
    bad = [path for path, text in _strings(_load_en()) if "[%key:" in text]
    assert bad == []


def test_en_texts_are_not_empty():
    empty = [path for path, text in _strings(_load_en()) if not text.strip()]
    assert empty == []


def test_every_error_the_config_flow_shows_has_an_english_text():
    used = _error_keys_in_config_flow()
    # Guard the extraction itself: these are the errors the flow shows today.
    assert {"cannot_connect", "invalid_phone_number", "invalid_auth"} <= used
    assert used - set(_load_en()["config"]["error"]) == set()


def test_already_configured_abort_has_an_english_text():
    # Raised by _abort_if_unique_id_configured() in the config flow.
    assert _load_en()["config"]["abort"]["already_configured"].strip()
