#!/usr/bin/env python3
"""
Test script for the STATEINC API call functionality.
"""

import asyncio
import sys
from pathlib import Path

# Add the project directory to the path
sys.path.append(str(Path(__file__).parent))

from api_client import fetch_stateinc_options

async def test_api_call():
    """Test the STATEINC API call with Tashkent as hometown."""
    
    base_url = "https://b2b.fstravel.asia/search_tour"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": base_url,
    }
    
    # Test with Tashkent (708693) and Vietnam (293645)
    townfrominc = "708693"  # Tashkent
    stateinc = "293645"     # Vietnam
    
    print(f"Testing API call with:")
    print(f"TOWNFROMINC (Home): {townfrominc} (Tashkent)")
    print(f"STATEINC (Destination): {stateinc} (Vietnam)")
    print("=" * 50)
    
    try:
        response_text = await fetch_stateinc_options(townfrominc, stateinc, base_url, headers)
        
        print(f"Success! Response length: {len(response_text)} characters")
        print("\nFirst 500 characters of response:")
        print(response_text[:500])
        print("..." if len(response_text) > 500 else "")
        
        # Save full response to file for inspection
        with open("api_response.txt", "w", encoding="utf-8") as f:
            f.write(response_text)
        print(f"\nFull response saved to 'api_response.txt'")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_api_call())
