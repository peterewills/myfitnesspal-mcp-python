"""Print the MyFitnessPal session cookies from a local browser as JSON.

Reads the first logged-in Chromium browser, or Firefox with --firefox. The
output is the value for MFP_COOKIES_JSON on a remote deployment:

    railway variables --set "MFP_COOKIES_JSON=$(uv run python scripts/export_cookies.py --firefox)"
"""

import json
import sys

import browser_cookie3

from mfp_mcp.server import _has_real_mfp_session, try_chromium_browsers_for_session_cookies

if "--firefox" in sys.argv[1:]:
    jar = browser_cookie3.firefox(domain_name="myfitnesspal.com")
    cookies = {c.name: c.value for c in jar}
    result = ("Firefox", cookies) if _has_real_mfp_session(cookies) else None
    missing = "Firefox has no logged-in MyFitnessPal session."
else:
    result = try_chromium_browsers_for_session_cookies()
    missing = "No Chromium browser has a logged-in MyFitnessPal session."
if not result:
    sys.exit(missing)
browser, cookies = result
print(f"Using MyFitnessPal session from {browser}", file=sys.stderr)
print(json.dumps(cookies))
