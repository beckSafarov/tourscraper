"""
HTML parsing functions for extracting tour data.
"""

from typing import Dict, List

from parsel import Selector

from utils import num_or_none
from pathlib import Path
import re
import json
from bs4 import BeautifulSoup #type:ignore

def _parse_css_selectors(sel: Selector) -> List[Dict]:
    """Parse tour data using CSS selectors."""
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
    
    return items


def _parse_table_data(sel: Selector) -> List[Dict]:
    """Parse tour data from HTML tables."""
    items: List[Dict] = []
    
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
            hotel_guess, price_guess = _extract_hotel_and_price(rowd)
            
            # Expand rowd into top-level keys, omitting col_1 if empty and any key with empty value
            expanded = {
                k: v for k, v in rowd.items() if v not in (None, "") and not (k == "col_1")
            }
            item = {
                "provider": "fstravel",
                "price_raw": price_guess,
                "price": num_or_none(price_guess),
            }
            # Only add hotel if it has a value
            if hotel_guess not in (None, ""):
                item["hotel"] = hotel_guess
            
            item.update({k: v for k, v in expanded.items() if v not in (None, "")})
            items.append(item)
    
    return items


def _extract_hotel_and_price(rowd: Dict[str, str]) -> tuple:
    """Extract hotel and price information from row data."""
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
    
    return hotel_guess, price_guess


def parse_tours_from_embedded_html(html: str) -> List[Dict]:
    """Parse tour data from embedded HTML."""
    sel = Selector(text=html)

    # Try CSS selectors first
    items = _parse_css_selectors(sel)

    # If no items found, try table parsing
    if not items:
        items = _parse_table_data(sel)

    items.sort(key=lambda x: (x.get("price") is None, x.get("price") or 0.0))
    return items


def parse_controls_and_options_from_html(response):
    """
    Parse hotel data from samo.hotelDynamic array in JavaScript response.
    Also decode HTML from JS and write it to 'decoded-html-response.html'.
    Returns a dict with hotels list and other extracted data.
    """
    js_text = response.text
    hotels = []

    # 1. Decode HTML from JS and write to file (improved pattern)
    # Look for .ehtml() or .html() calls with encoded HTML
    html_patterns = [
        r'\.ehtml\("(?P<body>(?:\\.|[^"\\])*)"\)',
        r'\.html\("(?P<body>(?:\\.|[^"\\])*)"\)',
        r'samo\.jQuery\([^)]+\)\.html\("(?P<body>(?:\\.|[^"\\])*)"\)',
    ]

    decoded_html = None
    for pattern in html_patterns:
        m = re.search(pattern, js_text, re.S)
        if m:
            raw = m.group("body")
            try:
                decoded_html = json.loads(f'"{raw}"')  # decodes \uXXXX, \n, \"
                Path("decoded-html-response.html").write_text(
                    decoded_html, encoding="utf-8"
                )
                break
            except json.JSONDecodeError:
                continue

    # 2. Extract hotel data from samo.hotelDynamic array (improved pattern)
    # Look for various patterns of hotel dynamic assignment
    hotel_patterns = [
        r"samo\.hotelDynamic\s*=\s*(\[.*?\]);",
        r"hotelDynamic\s*=\s*(\[.*?\]);",
        r"samo\.hotelDynamic\s*=\s*(\[.*?\])\s*;?\s*samo\.jQuery",
    ]

    hotels_js = None
    for pattern in hotel_patterns:
        match = re.search(pattern, js_text, re.DOTALL)
        if match:
            hotels_js = match.group(1)
            break

    if hotels_js:
        # More robust JSON cleaning
        hotels_json = hotels_js

        # Replace single quotes with double quotes (but not inside already quoted strings)
        hotels_json = re.sub(r"'([^']*)'", r'"\1"', hotels_json)

        # Handle object keys without quotes - more precise pattern
        hotels_json = re.sub(r"(\w+)\s*:", r'"\1":', hotels_json)

        # Handle JavaScript special values
        hotels_json = re.sub(r":\s*undefined\b", ": null", hotels_json)
        hotels_json = re.sub(r":\s*null\b", ": null", hotels_json)

        # Remove trailing commas before closing brackets/braces
        hotels_json = re.sub(r",\s*([}\]])", r"\1", hotels_json)

        # Handle functions or complex expressions (replace with null)
        hotels_json = re.sub(r":\s*function\([^}]*\}", ": null", hotels_json)
        hotels_json = re.sub(r":\s*new\s+\w+\([^)]*\)", ": null", hotels_json)

        try:
            hotels = json.loads(hotels_json)
            print(f"Successfully parsed {len(hotels)} hotels from samo.hotelDynamic")
        except json.JSONDecodeError as e:
            print(f"Failed to parse hotels JSON: {e}")
            print(f"Problematic JSON snippet: {hotels_json[:500]}...")

            # Fallback: try to extract individual hotel objects
            try:
                # Look for individual objects starting with { and ending with }
                hotel_objects = re.findall(r"\{[^{}]*\}", hotels_js)
                parsed_hotels = []
                for obj_str in hotel_objects:
                    try:
                        # Clean individual object
                        clean_obj = re.sub(r"'([^']*)'", r'"\1"', obj_str)
                        clean_obj = re.sub(r"(\w+)\s*:", r'"\1":', clean_obj)
                        clean_obj = re.sub(r",\s*}", "}", clean_obj)
                        parsed_hotels.append(json.loads(clean_obj))
                    except:
                        continue
                hotels = parsed_hotels
                print(f"Fallback parsing extracted {len(hotels)} hotels")
            except Exception as fallback_error:
                print(f"Fallback parsing also failed: {fallback_error}")
                hotels = []

    # 3. Extract control options from addOptions calls
    controls = {}

    # Pattern for samo.jQuery(samo.controls.CONTROLNAME).addOptions([...])
    add_options_patterns = [
        r"samo\.jQuery\(samo\.controls\.([A-Z_]+)\)\.addOptions\(\s*(\[[^\]]*\])\s*\)",
        r'\.addOptions\(\s*"([^"]+)"\s*,\s*(\[[^\]]*\])\s*\)',
        r"controls\.([A-Z_]+)[^.]*\.addOptions\(\s*(\[[^\]]*\])\s*\)",
    ]

    for pattern in add_options_patterns:
        for match in re.finditer(pattern, js_text, re.S):
            ctrl_name = match.group(1)
            options_js = match.group(2)

            # Clean and convert JS array to JSON
            options_cleaned = re.sub(r"(\w+):", r'"\1":', options_js)
            options_cleaned = re.sub(r"'([^']*)'", r'"\1"', options_cleaned)
            options_cleaned = re.sub(r",\s*]", "]", options_cleaned)

            try:
                options = json.loads(options_cleaned)
                controls[ctrl_name] = options
            except json.JSONDecodeError as e:
                print(f"Failed to parse options for {ctrl_name}: {e}")
                controls[ctrl_name] = []

    return {
        "hotels": hotels,
        "controls": controls,
        "total_hotels": len(hotels),
        "has_decoded_html": decoded_html is not None,
    }


def parse_towns_checkboxes_from_html(response):
    """
    Parse towns/regions checkboxes from HTML between samo.jQuery(samo.controls.TOWNS).html("
    and samo.jQuery(samo.controls.MEALS). Extract parent-child checkbox relationships.

    Returns a dict with parent checkboxes as keys and their child checkboxes as values.
    """
    js_text = response
    towns_data = {}

    # Extract HTML content between TOWNS and MEALS controls
    towns_pattern = re.compile(
        r'samo\.jQuery\(samo\.controls\.TOWNS\)\.html\("(.*?)"\);\s*samo\.jQuery\(samo\.controls\.MEALS\)',
        re.DOTALL,
    )

    match = towns_pattern.search(js_text)
    if not match:
        print("Could not find towns HTML section")
        return towns_data

    # Decode the HTML content
    raw_html = match.group(1)
    try:
        # Decode JavaScript-encoded HTML
        html_content = json.loads(f'"{raw_html}"')
    except json.JSONDecodeError as e:
        print(f"Failed to decode towns HTML: {e}")
        return towns_data

    # Parse the HTML with BeautifulSoup
    soup = BeautifulSoup(html_content, "html.parser")

    # Find all parent checkboxes (labels with class 'groupname' containing input with class 'group')
    parent_labels = soup.find_all("label", class_="groupname")

    for parent_label in parent_labels:
        # Get the parent checkbox input
        parent_input = parent_label.find("input", class_="group")
        if not parent_input:
            continue

        # Get parent text content (remove the input element and get clean text)
        parent_text = parent_label.get_text(strip=True)
        if parent_input.get_text():
            parent_text = parent_text.replace(parent_input.get_text(), "").strip()

        # Get parent value
        parent_value = parent_input.get("value", "")

        # Initialize parent entry
        parent_key = f"{parent_text} ({parent_value})" if parent_value else parent_text
        towns_data[parent_key] = {
            "value": parent_value,
            "text": parent_text,
            "children": [],
        }

        # Find the next sibling element that might contain child checkboxes
        # Look for elements with 'hidden' class or similar containers
        next_sibling = parent_label.find_next_sibling()

        # Also check parent containers that might have hidden children
        current_element = parent_label.parent
        child_containers = []

        # Search in various possible locations for child checkboxes
        search_areas = [next_sibling, current_element]

        # Also look for hidden divs/containers after the parent
        if current_element:
            search_areas.extend(current_element.find_next_siblings())
            search_areas.extend(current_element.find_all(class_="hidden"))
            search_areas.extend(current_element.find_all("div"))

        for search_area in search_areas:
            if not search_area:
                continue

            # Find child checkboxes in this area
            child_inputs = search_area.find_all("input", type="checkbox")

            for child_input in child_inputs:
                # Skip if this is the parent input itself
                if child_input == parent_input:
                    continue

                # Skip if this input has class 'group' (it's another parent)
                if "group" in child_input.get("class", []):
                    continue

                # Get child value and text
                child_value = child_input.get("value", "")

                # Find the associated label or text
                child_text = ""

                # Method 1: Look for a label with 'for' attribute matching the input id
                input_id = child_input.get("id")
                if input_id:
                    child_label = search_area.find("label", attrs={"for": input_id})
                    if child_label:
                        child_text = child_label.get_text(strip=True)

                # Method 2: Look for parent label containing this input
                if not child_text:
                    child_label = child_input.find_parent("label")
                    if child_label:
                        child_text = child_label.get_text(strip=True)

                # Method 3: Look for text in next sibling elements
                if not child_text:
                    next_elem = child_input.next_sibling
                    while next_elem and not child_text:
                        if hasattr(next_elem, "strip"):
                            potential_text = next_elem.strip()
                            if potential_text:
                                child_text = potential_text
                                break
                        elif hasattr(next_elem, "get_text"):
                            potential_text = next_elem.get_text(strip=True)
                            if potential_text:
                                child_text = potential_text
                                break
                        next_elem = next_elem.next_sibling

                # Method 4: Use the value as text if no text found
                if not child_text and child_value:
                    child_text = child_value

                # Add child if we have at least a value or text
                if child_value or child_text:
                    child_data = {"value": child_value, "text": child_text}

                    # Avoid duplicates
                    if child_data not in towns_data[parent_key]["children"]:
                        towns_data[parent_key]["children"].append(child_data)

    # Clean up empty parent entries
    towns_data = {
        k: v for k, v in towns_data.items() if v["children"] or v["value"] or v["text"]
    }

    print(f"Parsed {len(towns_data)} parent regions with their child checkboxes")
    for parent_name, data in towns_data.items():
        print(f"  {parent_name}: {len(data['children'])} children")

    return towns_data


def parse_stars_and_hotel_types_from_html(response):
    """
    Parse hotel stars and hotel types from HTML content embedded in JavaScript.

    Returns a dict with:
    - 'stars': list of star ratings with value and text
    - 'hotel_types': list of hotel types with value and text
    """
    js_text = response
    stars_data = []
    hotel_types_data = []

    # Extract HTML content from samo.jQuery(samo.controls.STARS).html("...") calls
    stars_pattern = re.compile(
        r'samo\.jQuery\(samo\.controls\.STARS\)\.html\("(.*?)"\);', re.DOTALL
    )

    stars_match = stars_pattern.search(js_text)
    if stars_match:
        raw_html = stars_match.group(1)
        try:
            # Decode JavaScript-encoded HTML
            html_content = json.loads(f'"{raw_html}"')

            # Parse the HTML with BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")

            # 1. Parse hotel stars - look for labels with 'star' class containing inputs with 'star' class
            star_labels = soup.find_all("label", class_="star")
            for star_label in star_labels:
                star_input = star_label.find("input", class_="star")
                if star_input:
                    star_value = star_input.get("value", "")
                    # Get text content from the label, excluding the input
                    star_text = star_label.get_text(strip=True)

                    if star_value or star_text:
                        stars_data.append({"value": star_value, "text": star_text})

            # 2. Parse hotel types - look for labels with 'hoteltype' class containing inputs with 'hoteltype' class
            hoteltype_labels = soup.find_all("label", class_="hoteltype")
            for hoteltype_label in hoteltype_labels:
                hoteltype_input = hoteltype_label.find("input", class_="hoteltype")
                if hoteltype_input:
                    hoteltype_value = hoteltype_input.get("value", "")
                    # Get text content from the label, excluding the input
                    hoteltype_text = hoteltype_label.get_text(strip=True)

                    if hoteltype_value or hoteltype_text:
                        hotel_types_data.append(
                            {"value": hoteltype_value, "text": hoteltype_text}
                        )

        except json.JSONDecodeError as e:
            print(f"Failed to decode stars/hotel types HTML: {e}")

    # Remove duplicates based on value
    stars_unique = []
    seen_star_values = set()
    for star in stars_data:
        if star["value"] not in seen_star_values:
            stars_unique.append(star)
            seen_star_values.add(star["value"])

    hotel_types_unique = []
    seen_type_values = set()
    for hotel_type in hotel_types_data:
        if hotel_type["value"] not in seen_type_values:
            hotel_types_unique.append(hotel_type)
            seen_type_values.add(hotel_type["value"])

    print(
        f"Parsed {len(stars_unique)} hotel stars and {len(hotel_types_unique)} hotel types"
    )

    return {
        "stars": stars_unique,
        "hotel_types": hotel_types_unique,
        "total_stars": len(stars_unique),
        "total_hotel_types": len(hotel_types_unique),
    }


def parse_meal_types_from_html(response):
    """
    Parse meal types from HTML content in MEALS control section.

    Returns a dict with:
    - 'meals': list of meal types with value and text
    - 'total_meals': count of meal types found
    """
    js_text = response
    meals_data = []

    # Extract HTML content from samo.jQuery(samo.controls.MEALS).html("...") calls
    meals_pattern = re.compile(
        r'samo\.jQuery\(samo\.controls\.MEALS\)\.html\("(.*?)"\);', re.DOTALL
    )

    meals_match = meals_pattern.search(js_text)
    if meals_match:
        raw_html = meals_match.group(1)
        try:
            # Decode JavaScript-encoded HTML
            html_content = json.loads(f'"{raw_html}"')

            # Parse the HTML with BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")

            # Find the MEALS div container
            meals_div = soup.find("div", {"name": "MEALS", "class": "MEALS"})
            if not meals_div:
                # Fallback: look for any div with class MEALS
                meals_div = soup.find("div", class_="MEALS")
            if not meals_div:
                # Fallback: search entire content for meal checkboxes
                meals_div = soup

            # Find all checkbox inputs within the meals container
            meal_checkboxes = meals_div.find_all("input", type="checkbox")

            for checkbox in meal_checkboxes:
                meal_value = checkbox.get("value", "")
                meal_text = ""

                # Method 1: Look for associated label with 'for' attribute
                input_id = checkbox.get("id")
                if input_id:
                    meal_label = soup.find("label", attrs={"for": input_id})
                    if meal_label:
                        meal_text = meal_label.get_text(strip=True)

                # Method 2: Look for parent label containing this input
                if not meal_text:
                    meal_label = checkbox.find_parent("label")
                    if meal_label:
                        meal_text = meal_label.get_text(strip=True)

                # Method 3: Look for text in next sibling elements
                if not meal_text:
                    next_elem = checkbox.next_sibling
                    while next_elem and not meal_text:
                        if hasattr(next_elem, "strip"):
                            potential_text = next_elem.strip()
                            if potential_text:
                                meal_text = potential_text
                                break
                        elif hasattr(next_elem, "get_text"):
                            potential_text = next_elem.get_text(strip=True)
                            if potential_text:
                                meal_text = potential_text
                                break
                        next_elem = next_elem.next_sibling

                # Method 4: Look for text in previous sibling elements
                if not meal_text:
                    prev_elem = checkbox.previous_sibling
                    while prev_elem and not meal_text:
                        if hasattr(prev_elem, "strip"):
                            potential_text = prev_elem.strip()
                            if potential_text:
                                meal_text = potential_text
                                break
                        elif hasattr(prev_elem, "get_text"):
                            potential_text = prev_elem.get_text(strip=True)
                            if potential_text:
                                meal_text = potential_text
                                break
                        prev_elem = prev_elem.previous_sibling

                # Method 5: Use value as text if no text found
                if not meal_text and meal_value:
                    meal_text = meal_value

                # Add meal if we have at least a value or text
                if meal_value or meal_text:
                    meals_data.append({"value": meal_value, "text": meal_text})

        except json.JSONDecodeError as e:
            print(f"Failed to decode meals HTML: {e}")

    # Remove duplicates based on value
    meals_unique = []
    seen_values = set()
    for meal in meals_data:
        if meal["value"] not in seen_values:
            meals_unique.append(meal)
            seen_values.add(meal["value"])

    print(f"Parsed {len(meals_unique)} meal types")

    return {"meals": meals_unique, "total_meals": len(meals_unique)}
