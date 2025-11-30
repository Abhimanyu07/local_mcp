"""Local LLM MCP Server - Main entry point."""

import asyncio
import signal
import sys
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent

from config_manager import ConfigManager
from model_manager import ModelManager
from llm_tools import LLMTools
from rich.console import Console

console = Console()


class LocalLLMServer:
    """Main MCP server for local LLM interaction."""
    
    def __init__(self, config_path: str = "config.yaml"):
        # Initialize configuration
        self.config_manager = ConfigManager(config_path)
        
        # Initialize model manager
        self.model_manager = ModelManager(self.config_manager)
        
        # Initialize LLM tools
        self.llm_tools = LLMTools(self.model_manager, self.config_manager)
        
        # Create MCP server
        self.server = Server(self.config_manager.config.server.name)
        
        # Setup handlers
        self._setup_handlers()
        
        # Register hot-reload callback
        self.config_manager.register_reload_callback(self._on_model_change)
    
    def _setup_handlers(self):
        """Setup MCP server handlers."""
        
        @self.server.list_tools()
        async def list_tools():
            """List available tools."""
            return self.llm_tools.get_tools()
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict):
            """Handle tool calls."""
            try:
                result = await self.llm_tools.handle_tool_call(name, arguments)
                return result
            except Exception as e:
                console.print(f"[red]✗ Error in tool '{name}':[/red] {e}")
                return [TextContent(type="text", text=f"Error: {str(e)}")]
        
        @self.server.list_resources()
        async def list_resources():
            """List available resources."""
            return self.llm_tools.get_resources()
        
        @self.server.read_resource()
        async def read_resource(uri: str):
            """Handle resource read requests."""
            try:
                content = await self.llm_tools.handle_resource_read(uri)
                return content
            except Exception as e:
                console.print(f"[red]✗ Error reading resource '{uri}':[/red] {e}")
                return f"Error: {str(e)}"
    
    async def _on_model_change(self, new_model: str):
        """Callback when model is changed via hot-reload."""
        console.print(f"[cyan]Hot-reload: Switching to model '{new_model}'[/cyan]")
        await self.model_manager.ensure_model(new_model)
    
    async def initialize(self):
        """Initialize the server and ensure active model is available."""
        console.print("[bold cyan]Local LLM MCP Server[/bold cyan]")
        console.print(f"Version: {self.config_manager.config.server.version}\n")
        
        # Ensure active model is available
        active_model = self.config_manager.get_active_model()
        console.print(f"[yellow]Ensuring active model is available: {active_model}[/yellow]")
        await self.model_manager.ensure_model(active_model)
        
        # Start config file watching if enabled
        if self.config_manager.config.hot_reload.enabled:
            self.config_manager.start_watching()
        
        console.print("\n[green]✓ Server initialized successfully[/green]")
        console.print("[blue]Ready to accept MCP connections[/blue]\n")
    
    async def run(self):
        """Run the MCP server."""
        try:
            # Initialize
            await self.initialize()
            
            # Run server with stdio transport
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    self.server.create_initialization_options()
                )
        except KeyboardInterrupt:
            console.print("\n[yellow]Shutting down...[/yellow]")
        except Exception as e:
            console.print(f"\n[red]✗ Server error:[/red] {e}")
            raise
        finally:
            # Cleanup
            self.config_manager.stop_watching()
            console.print("[green]✓ Server stopped[/green]")
    
    def shutdown(self, signum, frame):
        """Handle shutdown signals."""
        console.print("\n[yellow]Received shutdown signal[/yellow]")
        self.config_manager.stop_watching()
        sys.exit(0)


async def main():
    """Main entry point."""
    # Change to script directory
    script_dir = Path(__file__).parent
    import os
    os.chdir(script_dir)
    
    # Create and run server
    server = LocalLLMServer()
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, server.shutdown)
    signal.signal(signal.SIGTERM, server.shutdown)
    
    # Run server
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
