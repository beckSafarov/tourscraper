"""
Parser for STATEINC API responses.
"""

import re
import json
from typing import List, Dict, Any


def parse_stateinc_response(response_text: str) -> Dict[str, List[Dict[str, Any]]]:
    """
    Parse the STATEINC API response and extract tour options.
    
    Args:
        response_text: Raw response text from the API
        
    Returns:
        Dictionary containing parsed options for different controls
    """
    result = {}
    
    # Pattern to find JavaScript addOptions calls
    pattern = r'samo\.jQuery\(samo\.controls\.(\w+)\)\.addOptions\(\s*\[(.*?)\]\s*\);'
    
    matches = re.findall(pattern, response_text, re.DOTALL)
    
    for control_name, options_str in matches:
        try:
            # Clean up the options string to make it valid JSON
            # Replace JavaScript object notation with JSON
            clean_options = options_str.strip()
            
            # Extract individual option objects
            option_pattern = r'\{[^}]+\}'
            option_matches = re.findall(option_pattern, clean_options)
            
            options = []
            for option_str in option_matches:
                try:
                    # Convert JavaScript object to JSON-like format
                    # Handle common cases like 'inc' and 'title'
                    option_str = option_str.replace("'", '"')
                    option_str = re.sub(r'(\w+):', r'"\1":', option_str)
                    
                    # Try to parse as JSON
                    option_dict = json.loads(option_str)
                    options.append(option_dict)
                except json.JSONDecodeError:
                    # If JSON parsing fails, try manual parsing
                    inc_match = re.search(r'inc:\s*[\'"]([^\'"]*)[\'"]', option_str)
                    title_match = re.search(r'title:\s*[\'"]([^\'"]*)[\'"]', option_str)
                    selected_match = re.search(r'selected:\s*(true|false)', option_str)
                    
                    if inc_match and title_match:
                        options.append({
                            'inc': inc_match.group(1),
                            'title': title_match.group(1),
                            'selected': selected_match.group(1) == 'true' if selected_match else False
                        })
            
            result[control_name] = options
            
        except Exception as e:
            print(f"Error parsing {control_name}: {e}")
            result[control_name] = []
    
    return result


def extract_tour_options(parsed_response: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, str]]:
    """
    Extract tour options in a format suitable for select boxes.
    
    Args:
        parsed_response: Parsed response from parse_stateinc_response
        
    Returns:
        List of dictionaries with 'label' and 'value' keys
    """
    tour_options = []
    
    # Get TOURINC options (tour packages)
    tourinc_options = parsed_response.get('TOURINC', [])
    
    for option in tourinc_options:
        # Skip the default "----" option
        if option.get('inc') != '0' and option.get('title') != '----':
            tour_options.append({
                'label': option.get('title', ''),
                'value': option.get('inc', '')
            })
    
    return tour_options
