"""Call the locally installed Blender MCP through its stdio transport."""
import asyncio
import logging
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command=str(Path(sys.executable).with_name('mcp-for-blender.exe')))
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            result = await session.call_tool('execute_blender_code', {
                'code': Path(sys.argv[1]).read_text(encoding='utf-8'),
                'user_prompt': (sys.argv[2] if len(sys.argv) > 2 else
                                '우선 Platform_Single 모델 하나에 대해서만 전체 작업 과정을 수행할 것.')})
            for block in result.content:
                if block.type == 'text': print(block.text)

if __name__ == '__main__':
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main())
