# API Key Configuration

This module uses SerpApi's Google Maps API to resolve "n.a." city names. The API key is stored locally and should **NOT** be committed to git.

## Setup

### Option 1: Using .env file

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add your API key:
   ```
   SERPAPI_KEY=your_actual_api_key_here
   ```

The `.env` file is already in `.gitignore` and will not be committed.

### Option 2: Using Environment Variable

Set the environment variable before running your script:

```bash
export SERPAPI_KEY='your_actual_api_key_here'
python your_script.py
```

Or in Python:
```python
import os
os.environ['SERPAPI_KEY'] = 'your_actual_api_key_here'
```

## Verification

The code will automatically load the API key from:
1. Environment variable `SERPAPI_KEY` (highest priority)
2. `.env` file in this directory

If the API key is not found, you'll get a helpful error message with instructions.

## Notes

- The `.env` file is gitignored and will not be committed
- The `.env.example` file serves as a template and can be committed
- API calls are cached by coordinates to minimize usage
- Free plan limit: 250 searches/month
