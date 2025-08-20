#!/usr/bin/env python3
"""
Simple test script for the API call.
"""

import asyncio
import httpx

async def simple_test():
    """Simple test of the API call."""
    
    base_url = "https://b2b.fstravel.asia/search_tour"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": base_url,
    }
    
    params = {
        "samo_action": "STATEINC",
        "TOWNFROMINC": "708693",  # Tashkent
        "STATEINC": "293645"      # Vietnam
    }
    
    print(f"Making API call to: {base_url}")
    print(f"Parameters: {params}")
    print("=" * 50)
    
    try:
        async with httpx.AsyncClient(headers=headers, timeout=30, follow_redirects=True) as client:
            response = await client.get(base_url, params=params)
            
            print(f"API URL: {response.url}")
            print(f"Response Status: {response.status_code}")
            print(f"Response Text (first 1000 chars):")
            print(response.text[:1000])
            print("=" * 50)
            
            # Save to file
            with open("api_response.txt", "w", encoding="utf-8") as f:
                f.write(response.text)
            print("Full response saved to 'api_response.txt'")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(simple_test())
