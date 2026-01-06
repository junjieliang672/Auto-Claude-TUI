# TUI Bugs Found - Iteration 1

## Status Legend
- ✅ FIXED
- 🔧 IN PROGRESS
- ❌ NOT FIXED

---

## Critical Bugs

### 1. ✅ FIXED: Invalid CSS selector in terminals.py
**File:** `screens/terminals.py:445`
**Error:** `EmptyTerminalsState .empty-hint kbd {` - Textual doesn't support HTML element selectors
**Fix:** Removed the `kbd` selector styling
**Impact:** App couldn't launch

### 2. ✅ FIXED: Invalid Button variant in insights.py
**File:** `screens/insights.py:721`
**Error:** `variant="outline"` is not a valid Textual button variant
**Fix:** Changed to `variant="default"`
**Impact:** App crashed when navigating to Insights screen

### 3. ✅ FIXED: Multi-project navigation blocker
**File:** `app.py:584-588`
**Issue:** Code blocked navigation when `active_project_id` was None
**Fix:** Removed the project requirement check
**Impact:** Users couldn't navigate to any view without selecting a project

### 4. ✅ FIXED: Multi-project check in new_task action
**File:** `app.py:608-611`
**Issue:** Code blocked task creation without project selection
**Fix:** Removed the project requirement check
**Impact:** Users couldn't create tasks without selecting a project

---

## High Priority Bugs

### 5. 🔧 IN PROGRESS: Settings Select widget crash
**File:** `screens/settings.py:151-157`
**Error:** `InvalidSelectValueError: Illegal select value 'sonnet'`
**Issue:** Select widget options format might be incorrect
**Current State:** Happens during app teardown, not blocking main functionality
**Impact:** Settings screen crashes when unmounting
**Notes:**
- Options are created as `[(m, m.title()) for m in DEFAULT_MODELS]`
- This creates: `[("sonnet", "Sonnet"), ("opus", "Opus"), ("haiku", "Haiku")]`
- Value passed is "sonnet" which SHOULD be valid
- Needs further investigation of Textual Select API

### 6. 🔧 IN PROGRESS: Keyboard shortcuts stop working after Insights screen
**File:** Unknown - likely `screens/insights.py`
**Issue:** After navigating to Insights with 'n' key, subsequent keyboard shortcuts don't switch views
**Current State:** Direct `action_switch_view()` calls work fine
**Evidence:**
- Test shows: k→kanban ✅, a→terminals ✅, n→insights ✅, then ALL subsequent shortcuts stay on insights
- `test_launch.py` proves programmatic view switching works correctly
**Hypothesis:** Insights screen is capturing keyboard events and preventing them from reaching app level
**Impact:** User cannot navigate away from Insights using keyboard shortcuts

---

## Medium Priority Bugs

### 7. ❌ NOT FIXED: Button query selectors return 0 buttons
**File:** `test_comprehensive.py`
**Issue:** `app.query("KanbanScreen Button")` returns 0 buttons for all screens
**Possible Causes:**
- Buttons not mounted yet (timing issue)
- Incorrect query selector syntax
- Buttons are nested inside other widgets (need more specific selector)
**Impact:** Cannot test button clicks programmatically
**Next Steps:** Investigate correct query syntax for Textual widgets

---

## Low Priority / Info

### 8. ❌ NOT FIXED: Duplicate WelcomeScreen ID warning
**File:** `app.py`
**Status:** Previously fixed in `_show_welcome_screen()` but may reoccur
**Note:** Welcome screen will be completely removed as part of multi-project removal

### 9. ❌ NOT FIXED: Select widgets in Appearance tab
**File:** `screens/settings.py:390, 410`
**Issue:** Same Select widget format issue may affect theme and language selectors
**Impact:** Unknown - not tested yet

---

## Test Results Summary

### test_launch.py
```
✅ App launches successfully
✅ Kanban navigation works
✅ Terminals navigation works
✅ Insights navigation works
✅ Roadmap navigation works
❌ Settings Select widget crashes on teardown
```

### test_comprehensive.py
```
Keyboard Navigation:
✅ 'k' → Kanban
✅ 'a' → Terminals
✅ 'n' → Insights
❌ 'd' → Stays on Insights (should go to Roadmap)
❌ 'i' → Stays on Insights (should go to Ideation)
❌ 'l' → Stays on Insights (should go to Changelog)
❌ 'c' → Stays on Insights (should go to Context)
❌ 'w' → Stays on Insights (should go to Worktrees)
❌ 'g' → Stays on Insights (should go to GitHub)
❌ 'm' → Stays on Insights (should go to Agent Tools)
❌ 's' → Stays on Insights (should go to Settings)

Button Tests:
❌ All screens: Found 0 buttons
```

---

## Next Steps

1. **High Priority:**
   - Fix keyboard event capture in Insights screen
   - Fix Settings Select widget initialization
   - Fix button query selectors

2. **Medium Priority:**
   - Remove multi-project UI (welcome screen, project tabs, etc.)
   - Simplify ProjectStore to CWD-only
   - Auto-inject os.getcwd() in backend calls

3. **Testing:**
   - Create proper button click tests once query selectors work
   - Test all screens for keyboard event handling
   - Run full regression suite

---

## Fixes Applied This Iteration

1. ✅ Removed invalid `kbd` CSS selector from terminals.py
2. ✅ Changed button variant from "outline" to "default" in insights.py
3. ✅ Removed multi-project navigation check in app.py `action_switch_view()`
4. ✅ Removed multi-project check in app.py `action_new_task()`
5. ✅ Cleared Python cache to ensure fixes are loaded

---

*Last Updated: Iteration 1*
