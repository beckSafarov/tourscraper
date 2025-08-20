#!/usr/bin/env python3
"""Test the refactored HTML parser functions."""

import json
from html_parser import (
    parse_js_api_response,
    parse_embedded_html_content,
    parse_hotel_dynamic_data
)

# Sample JavaScript response for testing
sample_js_response = '''
samo.jQuery(samo.controls.TOWNS).addOptions([
    {inc: "0", title: "----"},
    {inc: "123", title: "New York"},
    {inc: "456", title: "Los Angeles"}
]);

samo.jQuery(samo.controls.MEALS).addOptions([
    {inc: "0", title: "----"},
    {inc: "BB", title: "Breakfast"},
    {inc: "HB", title: "Half Board"}
]);

samo.jQuery(samo.controls.TOWNS).html("<div>Some HTML content</div>");

samo.hotelDynamic = [
    {id: 1, name: "Hotel A", price: 100},
    {id: 2, name: "Hotel B", price: 200}
];
'''

def test_parse_js_api_response():
    """Test parsing control options from JS response."""
    print("Testing parse_js_api_response...")
    result = parse_js_api_response(sample_js_response)
    
    print(f"Found controls: {list(result.keys())}")
    
    if 'TOWNS' in result:
        print(f"TOWNS options: {result['TOWNS']}")
    
    if 'MEALS' in result:
        print(f"MEALS options: {result['MEALS']}")
    
    print("✓ parse_js_api_response test completed\n")

def test_parse_embedded_html_content():
    """Test parsing embedded HTML content."""
    print("Testing parse_embedded_html_content...")
    result = parse_embedded_html_content(sample_js_response)
    
    print(f"Found HTML content types: {list(result.keys())}")
    
    for content_type, html in result.items():
        print(f"{content_type}: {html[:50]}...")
    
    print("✓ parse_embedded_html_content test completed\n")

def test_parse_hotel_dynamic_data():
    """Test parsing hotel dynamic data."""
    print("Testing parse_hotel_dynamic_data...")
    result = parse_hotel_dynamic_data(sample_js_response)
    
    print(f"Found {len(result)} hotels")
    
    for hotel in result:
        print(f"Hotel: {hotel}")
    
    print("✓ parse_hotel_dynamic_data test completed\n")

if __name__ == "__main__":
    print("Testing refactored HTML parser functions...\n")
    
    try:
        test_parse_js_api_response()
        test_parse_embedded_html_content()
        test_parse_hotel_dynamic_data()
        
        print("🎉 All tests completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
