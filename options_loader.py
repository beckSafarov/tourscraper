"""
Functions for loading and processing select options from JSON files.
"""

import json
from pathlib import Path
from typing import Dict, List

import streamlit as st


def _normalize_options(opts_obj) -> List[Dict[str, str]]:
    """Normalize various option formats to standard format."""
    out: List[Dict[str, str]] = []
    if opts_obj is None:
        return out
    
    # case 1: list of dicts with label/text and value
    if isinstance(opts_obj, list):
        for item in opts_obj:
            if isinstance(item, dict):
                label = (
                    item.get("label")
                    or item.get("text")
                    or item.get("name")
                    or item.get("title")
                )
                value = (
                    item.get("value")
                    or item.get("code")
                    or item.get("id")
                    or item.get("val")
                )
                if label is None and value is not None:
                    label = str(value)
                if value is None and label is not None:
                    value = str(label)
                if label is None and value is None:
                    continue
                out.append({"label": str(label), "value": str(value)})
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                out.append({"label": str(item[0]), "value": str(item[1])})
            else:
                s = str(item)
                out.append({"label": s, "value": s})
        return out
    
    # case 2: dict mapping labels to values or vice versa
    if isinstance(opts_obj, dict):
        for k, v in opts_obj.items():
            # guess which is label vs value
            if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
                # label=k, value=v
                out.append({"label": str(k), "value": str(v)})
            else:
                # label=v, value=k
                out.append({"label": str(v), "value": str(k)})
        return out
    
    # fallback
    s = str(opts_obj)
    return [{"label": s, "value": s}]


def load_select_options(options_file: Path) -> Dict[str, List[Dict[str, str]]]:
    """
    Load and normalize select options from JSON file.
    
    Returns a map like:
      {
        "TOWNFROMINC": [{"label":"Стамбул","value":"400493"}, ...],
        "STATEINC":    [{"label":"Анталья","value":"19415"}, ...],
        ...
      }
    Accepts any of these top-level JSON shapes:
      - {"TOWNFROMINC":[...], "STATEINC":[...]}
      - [{"select":"TOWNFROMINC","options":[...]} , {"select":"STATEINC","options":[...]}]
      - plain list of options -> assumed to be for TOWNFROMINC
    """
    if not options_file.exists():
        st.error(f"SelectOptions.json not found at {options_file}")
        return {}

    try:
        raw = json.loads(options_file.read_text(encoding="utf-8"))
    except Exception as e:
        st.error(f"Failed to read SelectOptions.json: {e}")
        return {}

    # --- unify to list of {'select': key, 'options': [...] } ---
    sections: List[Dict[str, object]] = []
    if isinstance(raw, dict):
        # keys -> options
        sections = [{"select": k, "options": v} for k, v in raw.items()]
    elif isinstance(raw, list) and all(
        isinstance(x, dict) and "select" in x for x in raw
    ):
        sections = raw  # already in desired form
    elif isinstance(raw, list):
        # plain list -> assume TOWNFROMINC
        sections = [{"select": "TOWNFROMINC", "options": raw}]
    else:
        sections = [{"select": "TOWNFROMINC", "options": raw}]

    options_map: Dict[str, List[Dict[str, str]]] = {}
    for sec in sections:
        key = str(sec.get("select") or "").strip()
        if not key:
            continue
        options_map[key] = _normalize_options(sec.get("options"))

    return options_map
