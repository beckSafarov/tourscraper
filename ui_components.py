"""
Streamlit UI components for the tour search application.
"""

import asyncio
import json
from datetime import date, timedelta
from typing import Dict, List

import streamlit as st

from html_parser import parse_towns_checkboxes_from_html,parse_stars_and_hotel_types_from_html,parse_meal_types_from_html, parse_controls_and_options_from_html

from api_client import fetch_fstravel, fetch_stateinc_options
from response_parser import parse_stateinc_response, extract_tour_options
from utils import _labels, _index_for_value, _value_for_label


def create_expandable_town_checkboxes(towns_data: Dict[str, Dict]) -> List[str]:
    """
    Create checkboxes for towns. When a town is selected, all its child sight values are included.
    
    Args:
        towns_data: Dictionary with town names as keys and town data as values
        
    Returns:
        List of selected sight values for URL construction
    """
    selected_values = []
    
    if not towns_data:
        st.info("No towns/sights data available.")
        return selected_values
    
    st.write("**Select Towns (selecting a town includes all its sights):**")
    
    # Create columns for better layout (2 towns per row)
    cols = st.columns(2)
    selected_towns = []
    
    for idx, (town_key, town_info) in enumerate(towns_data.items()):
        town_text = town_info.get("text", town_key)
        town_value = town_info.get("value", "")
        children = town_info.get("children", [])
        
        # Use modulo to alternate between columns
        with cols[idx % 2]:
            # Town checkbox
            town_selected = st.checkbox(
                f"{town_text} ({len(children)} sights)",
                key=f"town_{town_value}_{town_text}",
                help=f"Select to include all {len(children)} sights from {town_text}"
            )
            
            # If town is selected, collect town info for processing
            if town_selected:
                selected_towns.append((town_text, children))
    
    # Process all selected towns and collect their child values
    total_sights = 0
    for town_text, children in selected_towns:
        for child in children:
            child_value = child.get("value", "")
            if child_value and child_value not in selected_values:
                selected_values.append(child_value)
        total_sights += len(children)
    
    # Display selected values summary
    if selected_values:
        town_count = len(selected_towns)
        st.success(f"✅ Selected {total_sights} sights from {town_count} chosen town{'s' if town_count != 1 else ''}")
        with st.expander("View selected sight values", expanded=False):
            st.code(", ".join(selected_values))
    else:
        st.info("No towns selected yet.")
    
    return selected_values


def create_stars_and_amenities_checkboxes(stars_data: Dict) -> Dict[str, List[str]]:
    """
    Create checkboxes for hotel stars and amenities (hotel types).
    
    Args:
        stars_data: Dictionary containing stars and hotel_types data
        
    Returns:
        Dictionary with selected values for stars and hotel_types
    """
    selected_values = {"stars": [], "hotel_types": []}
    
    if not stars_data:
        st.info("No stars/amenities data available.")
        return selected_values
    
    stars = stars_data.get("stars", [])
    hotel_types = stars_data.get("hotel_types", [])
    
    # Stars section
    if stars:
        st.write("**⭐ Hotel Stars:**")
        
        # Create columns for star ratings (3 per row)
        cols = st.columns(3)
        
        for idx, star in enumerate(stars):
            star_text = star.get("text", "")
            star_value = star.get("value", "")
            
            if star_text and star_value:
                with cols[idx % 3]:
                    star_selected = st.checkbox(
                        star_text,
                        key=f"star_{star_value}",
                        help=f"Value: {star_value}"
                    )
                    
                    if star_selected and star_value not in selected_values["stars"]:
                        selected_values["stars"].append(star_value)
    
    # Divider between sections
    if stars and hotel_types:
        st.divider()
    
    # Hotel Types/Amenities section
    if hotel_types:
        st.write("**🏨 Hotel Types & Amenities:**")
        
        # Create columns for hotel types (2 per row)
        cols = st.columns(2)
        
        for idx, hotel_type in enumerate(hotel_types):
            type_text = hotel_type.get("text", "")
            type_value = hotel_type.get("value", "")
            
            if type_text and type_value:
                with cols[idx % 2]:
                    type_selected = st.checkbox(
                        type_text,
                        key=f"hotel_type_{type_value}",
                        help=f"Value: {type_value}"
                    )
                    
                    if type_selected and type_value not in selected_values["hotel_types"]:
                        selected_values["hotel_types"].append(type_value)
    
    # Display selected values summary
    total_selected = len(selected_values["stars"]) + len(selected_values["hotel_types"])
    if total_selected > 0:
        stars_count = len(selected_values["stars"])
        types_count = len(selected_values["hotel_types"])
        summary_parts = []
        
        if stars_count > 0:
            summary_parts.append(f"{stars_count} star{'s' if stars_count != 1 else ''}")
        if types_count > 0:
            summary_parts.append(f"{types_count} amenity type{'s' if types_count != 1 else ''}")
        
        st.success(f"✅ Selected {' and '.join(summary_parts)}")
        
        with st.expander("View selected values", expanded=False):
            if selected_values["stars"]:
                st.write("**Stars:**", ", ".join(selected_values["stars"]))
            if selected_values["hotel_types"]:
                st.write("**Hotel Types:**", ", ".join(selected_values["hotel_types"]))
    else:
        st.info("No stars or amenities selected yet.")
    
    return selected_values


def create_meals_checkboxes(meals_data: Dict) -> List[str]:
    """
    Create checkboxes for meal types.
    
    Args:
        meals_data: Dictionary containing meals data
        
    Returns:
        List of selected meal values
    """
    selected_values = []
    
    if not meals_data:
        st.info("No meals data available.")
        return selected_values
    
    meals = meals_data.get("meals", [])
    
    if meals:
        st.write("**🍽️ Meal Types:**")
        
        # Create columns for meals (3 per row)
        cols = st.columns(3)
        
        for idx, meal in enumerate(meals):
            meal_text = meal.get("text", "")
            meal_value = meal.get("value", "")
            
            if meal_text and meal_value:
                with cols[idx % 3]:
                    meal_selected = st.checkbox(
                        meal_text,
                        key=f"meal_{meal_value}",
                        help=f"Value: {meal_value}"
                    )
                    
                    if meal_selected and meal_value not in selected_values:
                        selected_values.append(meal_value)
    
    # Display selected values summary
    if selected_values:
        meal_count = len(selected_values)
        st.success(f"✅ Selected {meal_count} meal type{'s' if meal_count != 1 else ''}")
        
        with st.expander("View selected meal values", expanded=False):
            st.code(", ".join(selected_values))
    else:
        st.info("No meal types selected yet.")
    
    return selected_values


def create_cached_api_function(base_url: str, headers: Dict[str, str]):
    """Create a cached API function to avoid repeated calls."""
    @st.cache_data(ttl=3600)  # Cache for 1 hour
    def cached_stateinc_api(townfrominc: str, stateinc: str) -> List[Dict[str, str]]:
        try:
            response_text = asyncio.run(fetch_stateinc_options(townfrominc, stateinc, base_url, headers))
            extracted_town_data = parse_towns_checkboxes_from_html(response_text)
            extracted_star_data = parse_stars_and_hotel_types_from_html(response_text)
            extracted_meal_data = parse_meal_types_from_html(response_text)
           

            print(f"Extracted {len(extracted_star_data)} stars from HTML")
            
            print(f"Parsed stars: {extracted_star_data}")
            return {
                "towns": extracted_town_data,
                "stars": extracted_star_data,
                "meals": extracted_meal_data
            }
        except Exception as e:
            st.error(f"API call failed: {str(e)}")
            return []

    return cached_stateinc_api


def create_search_form_with_auto_api(from_opts: List[Dict[str, str]], to_opts: List[Dict[str, str]], 
                                     cur_opts: List[Dict[str, str]], last_params: Dict[str, str],
                                     base_url: str, headers: Dict[str, str]) -> tuple:
    """Create the search form UI with automatic API calls when towns change."""

    # Create cached API function
    cached_api = create_cached_api_function(base_url, headers)

    # Set default to Tashkent (ID: 708693) if available
    tashkent_idx = 0
    for i, opt in enumerate(from_opts):
        if opt.get("value") == "708693":  # Tashkent ID
            tashkent_idx = i
            break

    # Set default to UAE (ID: 20613) if available
    uae_idx = 0
    for i, opt in enumerate(to_opts):
        if opt.get("value") == "20613":  # UAE ID
            uae_idx = i
            break

    # Selects fed by SelectOptions.json
    from_idx = _index_for_value(from_opts, last_params.get("TOWNFROMINC")) or tashkent_idx
    to_idx = _index_for_value(to_opts, last_params.get("STATEINC")) or uae_idx
    cur_idx = _index_for_value(cur_opts, last_params.get("CURRENCY", "2"))  # Default to USD

    depart_label = st.selectbox(
        "Departure", _labels(from_opts) or ["(missing options)"], index=from_idx,
        key="departure_select"
    )
    dest_label = st.selectbox(
        "Destination", _labels(to_opts) or ["(missing options)"], index=to_idx,
        key="destination_select"
    )

    # Get the selected values
    depart_val = _value_for_label(from_opts, depart_label) or "708693"  # Default to Tashkent
    dest_val = _value_for_label(to_opts, dest_label) or "20613"  # Default to UAE

    # Auto-trigger API call when selections change (using cached function)
    tour_options = []
    selected_towns_sights = []
    selected_stars_amenities = {"stars": [], "hotel_types": []}
    selected_meals = []
    
    if depart_val and dest_val:
        with st.spinner("Loading available tours..."):
            api_result = cached_api(depart_val, dest_val)
            towns_data = api_result.get("towns", {}) if isinstance(api_result, dict) else {}
            stars_data = api_result.get("stars", {}) if isinstance(api_result, dict) else {}
            meals_data = api_result.get("meals", {}) if isinstance(api_result, dict) else {}
            
            # Display checkboxes for towns and sights
            if towns_data:
                st.subheader("📍 Select Towns")
                selected_towns_sights = create_expandable_town_checkboxes(towns_data)
            
            # Display checkboxes for stars and amenities
            if stars_data:
                st.subheader("⭐ Hotel Preferences")
                selected_stars_amenities = create_stars_and_amenities_checkboxes(stars_data)
            
            # Display checkboxes for meals
            if meals_data:
                st.subheader("🍽️ Meal Preferences")
                selected_meals = create_meals_checkboxes(meals_data)
            
    curr_label = st.selectbox("Currency", _labels(cur_opts), index=cur_idx)

    # Default dates: check-in 1 week from now, check-out 7 days after check-in
    default_checkin = date.today() + timedelta(weeks=1)
    default_checkout = default_checkin + timedelta(days=7)
    
    beg = st.date_input("Check-in begin", default_checkin)
    end = st.date_input("Check-in end", default_checkout)
    nights_from = st.number_input(
        "Nights from", 1, 30, int(last_params.get("NIGHTS_FROM", "7"))
    )
    nights_till = st.number_input(
        "Nights till", 1, 30, int(last_params.get("NIGHTS_TILL", "14"))
    )
    adults = st.number_input(
        "Adults", 1, 10, int(last_params.get("ADULT", "2"))
    )
    children = st.number_input(
        "Children", 0, 10, int(last_params.get("CHILD", "0"))
    )

    go = st.button("Search")

    return (depart_label, dest_label, curr_label, beg, end, 
            nights_from, nights_till, adults, children, go, tour_options, 
            selected_towns_sights, selected_stars_amenities, selected_meals)


def display_results(rows: List[Dict]) -> None:
    """Display search results."""
    if rows:
        cheapest = rows[0]
        st.success(
            f"Cheapest: {cheapest.get('hotel') or '(unknown)'} — {cheapest.get('price_raw') or 'n/a'}"
        )
        st.dataframe(rows, use_container_width=True)
        st.download_button(
            "Download JSON",
            data=json.dumps(rows, ensure_ascii=False, indent=2),
            file_name="tour_results.json",
        )
    else:
        st.warning("No results for these parameters.")


def create_cached_search_function(base_url: str, headers: Dict[str, str], defaults: Dict[str, str]):
    """Create a cached search function with the given configuration."""
    @st.cache_data(ttl=600)
    def cached_search(params: Dict[str, str]) -> List[Dict]:
        return asyncio.run(fetch_fstravel(params, base_url, headers, defaults))
    
    return cached_search


async def make_stateinc_api_call(townfrominc: str, stateinc: str, base_url: str, headers: Dict[str, str]) -> str:
    """Make the STATEINC API call and return response text."""
    return await fetch_stateinc_options(townfrominc, stateinc, base_url, headers)


def handle_api_call_button(from_opts: List[Dict[str, str]], to_opts: List[Dict[str, str]], 
                          depart_label: str, dest_label: str, base_url: str, headers: Dict[str, str]) -> None:
    """Handle the API call button click."""
    # Get selected values
    depart_val = _value_for_label(from_opts, depart_label) or "708693"  # Default to Tashkent
    dest_val = _value_for_label(to_opts, dest_label) or "20613"  # Default to UAE
    
    try:
        # Make the API call
        response_text = asyncio.run(make_stateinc_api_call(depart_val, dest_val, base_url, headers))
        
        # Parse the response
        parsed_response = parse_stateinc_response(response_text)
        tour_options = extract_tour_options(parsed_response)
        
        # Display the results
        st.subheader("API Call Results")
        
        # Show the URL that was called
        api_url = f"{base_url}?samo_action=STATEINC&TOWNFROMINC={depart_val}&STATEINC={dest_val}"
        st.code(f"API URL: {api_url}")
        
        # Show parsed tour options
        if tour_options:
            st.success(f"Found {len(tour_options)} tour options:")
            
            # Display as a nice table
            st.dataframe(tour_options, use_container_width=True)
            
            # Show download button for tour options
            st.download_button(
                "Download Tour Options JSON",
                data=json.dumps(tour_options, ensure_ascii=False, indent=2),
                file_name="tour_options.json",
                mime="application/json"
            )
        else:
            st.warning("No tour options found in the response.")
        
        # Show parsed controls summary
        st.subheader("All Parsed Controls")
        controls_summary = []
        for control_name, options in parsed_response.items():
            controls_summary.append({
                "Control": control_name,
                "Options Count": len(options),
                "Sample Option": options[0].get('title', 'N/A') if options else 'N/A'
            })
        
        if controls_summary:
            st.dataframe(controls_summary, use_container_width=True)
        
        # Expandable section for raw response
        with st.expander("View Raw API Response"):
            st.text_area("Raw Response Text", response_text, height=300)
        
    except Exception as e:
        st.error(f"API call failed: {str(e)}")
