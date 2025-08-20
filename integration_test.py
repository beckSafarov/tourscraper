#!/usr/bin/env python3
"""
Complete integration test for the tour search application.
"""

def test_all_imports():
    """Test all imports work correctly."""
    print("Testing imports...")
    
    try:
        from options_loader import load_select_options
        print("✓ Options loader imported")
    except ImportError as e:
        print(f"✗ Options loader failed: {e}")
        return False
    
    try:
        from ui_components import create_search_form_with_auto_api, create_cached_api_function
        print("✓ UI components imported")
    except ImportError as e:
        print(f"✗ UI components failed: {e}")
        return False
    
    try:
        from response_parser import parse_stateinc_response, extract_tour_options
        print("✓ Response parser imported")
    except ImportError as e:
        print(f"✗ Response parser failed: {e}")
        return False
    
    try:
        from api_client import fetch_stateinc_options
        print("✓ API client imported")
    except ImportError as e:
        print(f"✗ API client failed: {e}")
        return False
    
    print("All imports successful!")
    return True

def test_options_loading():
    """Test loading select options."""
    print("\nTesting options loading...")
    
    try:
        from options_loader import load_select_options
        from pathlib import Path
        
        options = load_select_options(Path('select_options.json'))
        
        print(f"✓ Loaded {len(options)} option groups")
        
        from_opts = options.get("TOWNFROMINC", [])
        to_opts = options.get("STATEINC", [])
        
        print(f"✓ Found {len(from_opts)} departure options")
        print(f"✓ Found {len(to_opts)} destination options")
        
        # Check if Tashkent is available
        tashkent_found = any(opt.get("value") == "708693" for opt in from_opts)
        print(f"✓ Tashkent available: {tashkent_found}")
        
        return True
        
    except Exception as e:
        print(f"✗ Options loading failed: {e}")
        return False

def test_response_parser():
    """Test the response parser with saved response."""
    print("\nTesting response parser...")
    
    try:
        from response_parser import parse_stateinc_response, extract_tour_options
        from pathlib import Path
        
        response_file = Path("api_response.txt")
        if not response_file.exists():
            print("⚠ No saved API response to test with")
            return True
        
        with open(response_file, "r", encoding="utf-8") as f:
            response_text = f.read()
        
        parsed = parse_stateinc_response(response_text)
        print(f"✓ Parsed {len(parsed)} control groups")
        
        tour_options = extract_tour_options(parsed)
        print(f"✓ Extracted {len(tour_options)} tour options")
        
        if tour_options:
            print(f"✓ Sample tour: {tour_options[0]['label']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Response parser failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("TOUR SEARCH APPLICATION - INTEGRATION TEST")
    print("=" * 50)
    
    success = True
    success &= test_all_imports()
    success &= test_options_loading()
    success &= test_response_parser()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ ALL TESTS PASSED - Application ready!")
        print("\nTo run the app: streamlit run index.py")
    else:
        print("✗ SOME TESTS FAILED - Check errors above")
    print("=" * 50)
