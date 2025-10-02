#!/usr/bin/env python3
"""
Script to check what's available in MCP library
"""

import sys
print("🔍 Checking MCP imports...", file=sys.stderr)

try:
    import mcp
    print(f"✅ MCP version: {mcp.__version__}", file=sys.stderr)
except Exception as e:
    print(f"❌ MCP import error: {e}", file=sys.stderr)

try:
    from mcp.server import Server
    print("✅ Server import successful", file=sys.stderr)
except Exception as e:
    print(f"❌ Server import error: {e}", file=sys.stderr)

try:
    from mcp.server.models import InitializationOptions
    print("✅ InitializationOptions import successful", file=sys.stderr)
except Exception as e:
    print(f"❌ InitializationOptions import error: {e}", file=sys.stderr)

try:
    from mcp.types import Tool
    print("✅ Tool import from types successful", file=sys.stderr)
except Exception as e:
    print(f"❌ Tool import from types error: {e}", file=sys.stderr)

try:
    from mcp.types import TextContent
    print("✅ TextContent import from types successful", file=sys.stderr)
except Exception as e:
    print(f"❌ TextContent import from types error: {e}", file=sys.stderr)

try:
    import mcp.server.models as models
    print(f"📦 Available in models: {dir(models)}", file=sys.stderr)
except Exception as e:
    print(f"❌ Models dir error: {e}", file=sys.stderr)

try:
    import mcp.types as types
    print(f"📦 Available in types: {dir(types)}", file=sys.stderr)
except Exception as e:
    print(f"❌ Types dir error: {e}", file=sys.stderr)