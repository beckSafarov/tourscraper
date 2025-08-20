# Tour Search Application - Refactored

This application has been refactored to improve code organization and maintainability.

## File Structure

### Main Application
- `index.py` - Main Streamlit application entry point (simplified)

### Utility Modules
- `utils.py` - General utility functions (numeric parsing, string manipulation, etc.)
- `options_loader.py` - Functions for loading and normalizing select options from JSON
- `html_parser.py` - HTML parsing functions for extracting tour data
- `api_client.py` - HTTP client functions for fetching data from providers
- `ui_components.py` - Streamlit UI component functions

### Data Files
- `select_options.json` - Configuration file with select options
- `tour_results.json` - Sample output data

### Backup
- `index_backup.py` - Original monolithic version (backup)

## Key Improvements

1. **Separation of Concerns**: Each module has a specific responsibility
2. **Smaller Functions**: Large functions broken down into focused, testable units
3. **Reusability**: Utility functions can be easily reused across modules
4. **Maintainability**: Changes to specific functionality are isolated to relevant modules
5. **Testability**: Smaller functions are easier to unit test

## Module Responsibilities

### `utils.py`
- Numeric parsing (`num_or_none`)
- JavaScript HTML extraction (`decode_js_embedded_html`)
- Option list utilities (`_labels`, `_index_for_value`, `_value_for_label`)
- Parameter merging (`merge_with_last`)

### `options_loader.py`
- JSON file loading
- Option format normalization
- Error handling for file operations

### `html_parser.py`
- CSS selector parsing
- Table data extraction
- Tour data structure creation
- Data cleaning (removing empty fields)

### `api_client.py`
- HTTP requests to tour providers
- Response processing
- Error handling for network operations

### `ui_components.py`
- Search form creation
- Results display
- Cached search function factory

## Usage

The application works the same as before, but the code is now more organized and easier to maintain. Run with:

```bash
streamlit run index.py
```

## Benefits of Refactoring

1. **Easier Debugging**: Issues can be traced to specific modules
2. **Parallel Development**: Different developers can work on different modules
3. **Unit Testing**: Each function can be tested independently
4. **Code Reuse**: Functions can be imported and used in other applications
5. **Cleaner Main File**: The main application logic is clear and focused
