import asyncio
import json
from datetime import date
from pathlib import Path
from typing import Dict, List

import streamlit as st

from options_loader import load_select_options
from ui_components import create_search_form_with_auto_api, display_results, create_cached_search_function
from utils import _value_for_label

# ==========================================
# Files & constants
# ==========================================

APP_DIR = Path(__file__).resolve().parent
OPTIONS_FILE = APP_DIR / "select_options.json"  # MUST sit next to this file
BASE_URL = "https://b2b.fstravel.asia/search_tour"

DEFAULTS: Dict[str, str] = {
    "samo_action": "PRICES",
    "CURRENCY": "2",  # USD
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

    # Create search form with auto API calls
    (depart_label, dest_label, curr_label, beg, end, 
     nights_from, nights_till, adults, children, go, tour_options, 
     selected_towns_sights, selected_stars_amenities, selected_meals) = create_search_form_with_auto_api(
        from_opts, to_opts, cur_opts, st.session_state.last_params, BASE_URL, HEADERS
    )

with colB:
    st.subheader("Notes")
    st.write(
        "Select options are loaded from **SelectOptions.json** in this folder. "
        "The app accepts multiple JSON shapes (list of dicts, dict map, pairs)."
    )
    st.write("---")
    st.write(
        "**Auto Tour Loading:** When you select departure and destination cities, "
        "the app automatically loads available tour packages for that route."
    )
    
    # Display tour count if available
    if 'tour_options' in locals() and tour_options:
        st.metric("Available Tours", len(tour_options))


# Create cached search function
cached_search = create_cached_search_function(BASE_URL, HEADERS, DEFAULTS)

if go:
    # map selected labels back to codes/values
    depart_val = _value_for_label(from_opts, depart_label) or ""
    dest_val = _value_for_label(to_opts, dest_label) or ""
    curr_val = _value_for_label(cur_opts, curr_label) or "2"  # Default to USD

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

    # Add selected towns/sights to the URL parameters
    if selected_towns_sights:
        # Join all selected sight values with commas
        towns_param = ",".join(str(value) for value in selected_towns_sights if value)
        if towns_param:
            params["TOWNS"] = towns_param
            st.info(f"🎯 Including {len(selected_towns_sights)} selected sights in search: {', '.join(str(v) for v in selected_towns_sights[:5])}{'...' if len(selected_towns_sights) > 5 else ''}")
            st.code(f"TOWNS parameter: {towns_param}", language="text")
    else:
        st.warning("⚠️ No towns/sights selected - searching without location filters")

    # Add selected stars to the URL parameters
    if selected_stars_amenities.get("stars"):
        stars_param = ",".join(str(value) for value in selected_stars_amenities["stars"] if value)
        if stars_param:
            params["STARS"] = stars_param
            st.info(f"⭐ Including {len(selected_stars_amenities['stars'])} selected star ratings")

    # Add selected hotel types/amenities to the URL parameters
    if selected_stars_amenities.get("hotel_types"):
        hotel_types_param = ",".join(str(value) for value in selected_stars_amenities["hotel_types"] if value)
        if hotel_types_param:
            params["HOTELTYPE"] = hotel_types_param
            st.info(f"🏨 Including {len(selected_stars_amenities['hotel_types'])} selected hotel amenities")

    # Add selected meals to the URL parameters
    if selected_meals:
        meals_param = ",".join(str(value) for value in selected_meals if value)
        if meals_param:
            params["MEALS"] = meals_param
            st.info(f"🍽️ Including {len(selected_meals)} selected meal types")

    # Display the final URL that will be called
    query_string = "&".join([f"{k}={v}" for k, v in params.items()])
    final_url = f"{BASE_URL}?{query_string}"
    st.code(f"Final Search URL: {final_url}", language="text")

    with st.status("Searching…", expanded=True) as status:
        rows = cached_search(params)
        status.update(label=f"Done: {len(rows)} result(s).", state="complete")

    display_results(rows)
