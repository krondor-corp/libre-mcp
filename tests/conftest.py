"""Suite-wide test setup.

Live mode is the default whenever a display is available, which would pop a
LibreOffice window for every integration test on a developer machine. Pin the
suite to headless unless the caller explicitly asks otherwise; the stdio tests
pass this environment through to the spawned server.
"""

import os

os.environ.setdefault("LIBRE_MCP_LIVE", "0")
