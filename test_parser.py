#!/usr/bin/env python3
"""
Test the response parser.
"""

from response_parser import parse_stateinc_response, extract_tour_options

def test_parser():
    """Test the response parser with the API response."""
    
    # Read the API response
    with open("api_response.txt", "r", encoding="utf-8") as f:
        response_text = f.read()
    
    print("Testing response parser...")
    print("=" * 50)
    
    # Parse the response
    parsed = parse_stateinc_response(response_text)
    
    print(f"Found {len(parsed)} control groups:")
    for control_name, options in parsed.items():
        print(f"  {control_name}: {len(options)} options")
    
    print("\n" + "=" * 50)
    
    # Extract tour options
    tour_options = extract_tour_options(parsed)
    print(f"Extracted {len(tour_options)} tour options:")
    
    for i, option in enumerate(tour_options[:5]):  # Show first 5
        print(f"  {i+1}. {option['label']} (ID: {option['value']})")
    
    if len(tour_options) > 5:
        print(f"  ... and {len(tour_options) - 5} more")
    
    print("\n" + "=" * 50)
    print("TOURINC options (first 3):")
    tourinc_options = parsed.get('TOURINC', [])
    for i, option in enumerate(tourinc_options[:3]):
        print(f"  {i+1}. {option}")

if __name__ == "__main__":
    test_parser()
