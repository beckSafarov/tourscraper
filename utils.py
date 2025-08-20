"""
Utility functions for the tour search application.
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import streamlit as st


def num_or_none(s: Optional[str]) -> Optional[float]:
    """Extract numeric value from string or return None."""
    if not s:
        return None
    s = s.replace(" ", "")
    m = re.search(r"(\d+(?:[.,]\d+)*)", s)
    return float(m.group(1).replace(",", ".")) if m else None


def decode_js_embedded_html(js_text: str) -> Optional[str]:
    """Extract HTML from JavaScript embedded string."""
    ehtml_re = re.compile(
        r'\.(?:ehtml|html)\(\s*(?P<q>["\'])(?P<body>(?:\\.|(?!\1).)*)\1',
        re.S,
    )
    m = ehtml_re.search(js_text)
    if not m:
        return None
    return json.loads(f'"{m.group("body")}"')


def _labels(options: List[Dict[str, str]]) -> List[str]:
    """Extract labels from options list."""
    return [o["label"] for o in options]


def _index_for_value(options: List[Dict[str, str]], value: Optional[str]) -> int:
    """Find index of option with given value."""
    if not options:
        return 0
    if not value:
        return 0
    for i, o in enumerate(options):
        if o.get("value") == str(value):
            return i
    return 0


def _value_for_label(options: List[Dict[str, str]], label: str) -> Optional[str]:
    """Find value for given label in options."""
    for o in options:
        if o["label"] == label:
            return o["value"]
    return None


def merge_with_last(new_params: Dict[str, str], defaults: Dict[str, str]) -> Dict[str, str]:
    """Merge new parameters with session state and defaults."""
    incoming = {k: str(v) for k, v in new_params.items() if v not in (None, "", [])}
    merged = {**defaults, **st.session_state.last_params}
    merged.update(incoming)
    st.session_state.last_params = merged.copy()
    return merged
