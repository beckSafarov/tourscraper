import asyncio
import json
from datetime import date
from pathlib import Path
from typing import Dict, List

import streamlit as st

from options_loader import load_select_options
from ui_components import create_search_form, display_results, create_cached_search_function
from utils import _value_for_label

# ==========================================
# Files & constants
# ==========================================

APP_DIR = Path(__file__).resolve().parent
OPTIONS_FILE = APP_DIR / "select_options.json"  # MUST sit next to this file
BASE_URL = "https://b2b.fstravel.asia/search_tour"

DEFAULTS: Dict[str, str] = {
    "samo_action": "PRICES",
    "CURRENCY": "1",
    "FREIGHT": "1",
    "PRICEPAGE": "1",
    "DOLOAD": "1",
    "DYN_SEPARATE": "1",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": BASE_URL,
}

if "last_params" not in st.session_state:
    st.session_state.last_params = DEFAULTS.copy()




# ==========================================
# Streamlit UI
# ==========================================

def load_select_options() -> Dict[str, List[Dict[str, str]]]:
    """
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
    if not OPTIONS_FILE.exists():
        st.error(f"SelectOptions.json not found at {OPTIONS_FILE}")
        return {}

    try:
        raw = json.loads(OPTIONS_FILE.read_text(encoding="utf-8"))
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

    def _normalize_options(opts_obj) -> List[Dict[str, str]]:
        out: List[Dict[str, str]] = []
        if opts_obj is None:
            return out
        # case 1: {"label": "...", "value": "..."} or {"text": "...", "value": "..."}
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
        # case 2: {"Стамбул":"400493", ...}  OR {"400493":"Стамбул", ...}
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

    options_map: Dict[str, List[Dict[str, str]]] = {}
    for sec in sections:
        key = str(sec.get("select") or "").strip()
        if not key:
            continue
        options_map[key] = _normalize_options(sec.get("options"))

    return options_map


def _labels(options: List[Dict[str, str]]) -> List[str]:
    return [o["label"] for o in options]


def _index_for_value(options: List[Dict[str, str]], value: Optional[str]) -> int:
    if not options:
        return 0
    if not value:
        return 0
    for i, o in enumerate(options):
        if o.get("value") == str(value):
            return i
    return 0


def _value_for_label(options: List[Dict[str, str]], label: str) -> Optional[str]:
    for o in options:
        if o["label"] == label:
            return o["value"]
    return None


# ==========================================
# Parsing helpers
# ==========================================

EHTML_RE = re.compile(
    r'\.(?:ehtml|html)\(\s*(?P<q>["\'])(?P<body>(?:\\.|(?!\1).)*)\1',
    re.S,
)


def decode_js_embedded_html(js_text: str) -> Optional[str]:
    m = EHTML_RE.search(js_text)
    if not m:
        return None
    return json.loads(f'"{m.group("body")}"')


def num_or_none(s: Optional[str]) -> Optional[float]:
    if not s:
        return None
    s = s.replace(" ", "")
    m = re.search(r"(\d+(?:[.,]\d+)*)", s)
    return float(m.group(1).replace(",", ".")) if m else None


def parse_tours_from_embedded_html(html: str) -> List[Dict]:
    sel = Selector(text=html)
    items: List[Dict] = []

    for row in sel.css(".tour-result, .pricerow, .list-item, .price-row, .result-row"):
        hotel = row.css(".hotel-name::text, .hotel-title::text, .hotel::text").get()
        price_raw = "".join(
            row.css(".price::text, .total::text, .sum::text").getall()
        ).strip()
        nights = row.css(".nights::text").re_first(r"\d+")
        if hotel or price_raw:
            items.append(
                {
                    "provider": "fstravel",
                    "hotel": hotel,
                    "price_raw": price_raw,
                    "price": num_or_none(price_raw),
                    "nights": int(nights) if nights else None,
                }
            )

    if not items:
        for table in sel.css("table"):
            header_cells = (
                table.css("thead th")
                or table.css("tr:first-child th")
                or table.css("tr:first-child td")
            )
            headers = [
                (h.xpath("normalize-space(string())").get() or "").strip()
                or f"col_{i+1}"
                for i, h in enumerate(header_cells)
            ]
            body_rows = table.css("tbody tr") or table.css("tr")[1:]
            for r in body_rows:
                cells = [
                    c.xpath("normalize-space(string())").get() or ""
                    for c in r.css("td, th")
                ]
                if not any(cells):
                    continue
                if len(cells) < len(headers):
                    cells += [""] * (len(headers) - len(cells))
                elif len(cells) > len(headers):
                    cells = cells[: len(headers)]
                rowd = dict(zip(headers, cells))
                hotel_guess = None
                price_guess = None
                for k, v in rowd.items():
                    lk = k.lower()
                    if hotel_guess is None and any(x in lk for x in ["hotel", "отель"]):
                        hotel_guess = v
                    if price_guess is None and any(
                        x in lk for x in ["price", "стоим", "цена"]
                    ):
                        price_guess = v
                # Expand rowd into top-level keys, omitting col_1 if empty and any key with empty value
                expanded = {
                    k: v
                    for k, v in rowd.items()
                    if v not in (None, "")
                    and not (k in ["col_1", "col_9", "col_10", "col_12"])
                }
                item = {
                    "provider": "fstravel",
                    "price_raw": price_guess,
                    "price": num_or_none(price_guess),
                }
                # Only add hotel and nights if they have values
                if hotel_guess not in (None, ""):
                    item["hotel"] = hotel_guess
                # If you want to keep nights, add similar check here (not present in table rows)
                item.update({k: v for k, v in expanded.items() if v not in (None, "")})
                items.append(item)

    items.sort(key=lambda x: (x.get("price") is None, x.get("price") or 0.0))
    return items


# ==========================================
# Fetcher (single provider for MVP)
# ==========================================


def merge_with_last(new_params: Dict[str, str]) -> Dict[str, str]:
    incoming = {k: str(v) for k, v in new_params.items() if v not in (None, "", [])}
    merged = {**DEFAULTS, **st.session_state.last_params}
    merged.update(incoming)
    st.session_state.last_params = merged.copy()
    return merged


async def fetch_fstravel(params: Dict[str, str]) -> List[Dict]:
    merged = merge_with_last(params)

    async with httpx.AsyncClient(
        headers=HEADERS, timeout=30, follow_redirects=True
    ) as c:
        await c.get(BASE_URL)  # warm-up cookies/session
        r = await c.get(BASE_URL, params=merged)

    if r.status_code != 200:
        st.warning(f"Upstream status {r.status_code}")
        return []

    html = decode_js_embedded_html(r.text)
    if not html:
        return []

    return parse_tours_from_embedded_html(html)


# ==========================================
# Streamlit UI
# ==========================================

st.set_page_config(page_title="Cheapest Tour MVP", layout="wide")
st.title("Cheapest Tour — single-app MVP")

options_map = load_select_options(OPTIONS_FILE)
from_opts = options_map.get("TOWNFROMINC", [])
to_opts = options_map.get("STATEINC", [])
cur_opts = options_map.get(
    "CURRENCY", [{"label": "USD", "value": "1"}]
)  # default if absent

colA, colB = st.columns(2)
with colA:
    st.subheader("Search parameters")

    # Create search form
    (depart_label, dest_label, curr_label, beg, end, 
     nights_from, nights_till, adults, children, go) = create_search_form(
        from_opts, to_opts, cur_opts, st.session_state.last_params
    )

with colB:
    st.subheader("Notes")
    st.write(
        "Select options are loaded from **SelectOptions.json** in this folder. "
        "The app accepts multiple JSON shapes (list of dicts, dict map, pairs)."
    )


# Create cached search function
cached_search = create_cached_search_function(BASE_URL, HEADERS, DEFAULTS)


if go:
    # map selected labels back to codes/values
    depart_val = _value_for_label(from_opts, depart_label) or ""
    dest_val = _value_for_label(to_opts, dest_label) or ""
    curr_val = _value_for_label(cur_opts, curr_label) or "1"

    params = {
        "TOWNFROMINC": depart_val,
        "STATEINC": dest_val,
        "CURRENCY": curr_val,
        "CHECKIN_BEG": beg.strftime("%Y%m%d"),
        "CHECKIN_END": end.strftime("%Y%m%d"),
        "NIGHTS_FROM": str(int(nights_from)),
        "NIGHTS_TILL": str(int(nights_till)),
        "ADULT": str(int(adults)),
        "CHILD": str(int(children)),
        "samo_action": "PRICES",
    }

    with st.status("Searching…", expanded=True) as status:
        rows = cached_search(params)
        status.update(label=f"Done: {len(rows)} result(s).", state="complete")

    display_results(rows)
