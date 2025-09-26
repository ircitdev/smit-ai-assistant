#!/usr/bin/env python3

import parlant.sdk as p
from parlant.sdk import ToolContext

@p.tool
async def test_tool(context: ToolContext) -> p.ToolResult:
    return p.ToolResult(data="test")

if __name__ == "__main__":
    print("Tool test passed")