# Textual 7.0.0 CSS Bug Fix

## Problem
The Auto Claude TUI failed to launch with a CSS parsing error:
```
Error at line 40: hatch: right $panel;
expected a percentage here; found '#0E0E12'
```

## Root Cause
The error was NOT in our CSS files (`styles/main.tcss`), but in **Textual library itself** at:
- File: `.venv/lib/python3.14/site-packages/textual/app.py`
- Line: 344
- Issue: Invalid `hatch` property syntax in Textual's built-in CSS for `Screen.-maximized-view`

## Solution
Patched Textual's app.py by commenting out the problematic line:

```python
# Changed from:
hatch: right $panel;

# To:
/* hatch: right $panel; */
```

## How to Apply Fix

```bash
cd apps/tui

# Comment out the problematic CSS
sed -i.bak 's/hatch: right \$panel;/\/\* hatch: right \$panel; \*\//' \
    .venv/lib/python3.14/site-packages/textual/app.py

# Clear Python cache
rm -rf .venv/lib/python3.14/site-packages/textual/__pycache__

# Test the app
.venv/bin/python test_app_launch.py
```

## Verification
After applying the fix:
- ✅ All tests pass
- ✅ App launches successfully without CSS errors
- ✅ TUI renders correctly

## Note
This is a temporary workaround. The fix will need to be reapplied if:
1. The virtual environment is recreated
2. Textual is upgraded/reinstalled
3. Another developer sets up the project

Consider pinning Textual version or reporting this issue upstream.
