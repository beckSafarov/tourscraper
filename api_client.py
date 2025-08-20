"""
HTTP client functions for fetching tour data from providers.
"""

from typing import Dict, List

import httpx
import streamlit as st

from html_parser import parse_tours_from_embedded_html
from utils import decode_js_embedded_html, merge_with_last


async def fetch_stateinc_options(townfrominc: str, stateinc: str, base_url: str, headers: Dict[str, str]) -> str:
    """
    Make API call to get STATEINC options based on selected TOWNFROMINC and STATEINC values.
    
    Args:
        townfrominc: The selected home town ID
        stateinc: The selected destination state ID
        base_url: Base URL for the API
        headers: HTTP headers to use
        
    Returns:
        Raw response text from the server
    """
    params = {
        "samo_action": "STATEINC",
        "TOWNFROMINC": townfrominc,
        "STATEINC": stateinc
    }
    
    async with httpx.AsyncClient(headers=headers, timeout=30, follow_redirects=True) as client:
        response = await client.get(base_url, params=params)
        
        if response.status_code != 200:
            raise Exception(f"API call failed with status {response.status_code}")
            
        print(f"API URL: {response.url}")
        print(f"Response Status: {response.status_code}")
        print(f"Response Text (first 1000 chars):")
        print(response.text[:1000])
        print("=" * 50)
        
        return response.text


async def fetch_fstravel(params: Dict[str, str], base_url: str, headers: Dict[str, str], defaults: Dict[str, str]) -> List[Dict]:
    """Fetch tour data from fstravel provider."""
    merged = merge_with_last(params, defaults)

    async with httpx.AsyncClient(
        headers=headers, timeout=30, follow_redirects=True
    ) as c:
        await c.get(base_url)  # warm-up cookies/session
        r = await c.get(base_url, params=merged)

    if r.status_code != 200:
        st.warning(f"Upstream status {r.status_code}")
        return []

    html = decode_js_embedded_html(r.text)
    if not html:
        return []

    return parse_tours_from_embedded_html(html)
