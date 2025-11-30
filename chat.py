#!/usr/bin/env python3
"""Local chat interface with MCP tool calling."""

import asyncio
import sys
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from local_mcp_client import LocalMCPClient

console = Console()


async def main():
    """Run the local chat interface."""
    
    # Print header
    console.print()
    console.print(Panel.fit(
        "[bold cyan]Local LLM Chat with MCP Tools[/bold cyan]\n"
        "Your AI can use tools locally without external services!",
        border_style="cyan"
    ))
    console.print()
    
    # Initialize client
    console.print("[yellow]Initializing...[/yellow]")
    client = LocalMCPClient()
    
    active_model = client.config_manager.get_active_model()
    console.print(f"[green]✓ Ready![/green] Using model: [bold]{active_model}[/bold]")
    console.print()
    
    # Show available tools
    console.print("[cyan]Available Tools:[/cyan]")
    for tool in client.available_tools:
        console.print(f"  • [bold]{tool['name']}[/bold]: {tool['description']}")
    console.print()
    
    console.print("[dim]Type 'quit' or 'exit' to leave, 'clear' to reset conversation[/dim]")
    console.print("[dim]Type 'switch <model>' to change models, 'models' to list available models[/dim]")
    console.print("─" * 60)
    console.print()
    
    conversation_id = "main"
    
    while True:
        try:
            # Get user input
            user_input = console.input("[bold blue]You:[/bold blue] ")
            
            if not user_input.strip():
                continue
            
            # Handle commands
            if user_input.lower() in ['quit', 'exit']:
                console.print("\n[yellow]Goodbye! 👋[/yellow]\n")
                break
            
            elif user_input.lower() == 'clear':
                if conversation_id in client.llm_tools.conversation_history:
                    del client.llm_tools.conversation_history[conversation_id]
                console.print("[green]✓ Conversation cleared[/green]\n")
                continue
            
            elif user_input.lower() == 'models':
                models = client.config_manager.list_available_models()
                console.print("\n[cyan]Available Models:[/cyan]")
                for key, model in models.items():
                    active = "✓" if model.name == active_model else " "
                    console.print(f"  {active} [bold]{model.name}[/bold] - {model.description}")
                console.print()
                continue
            
            elif user_input.lower().startswith('switch '):
                model_name = user_input[7:].strip()
                console.print(f"[yellow]Switching to {model_name}...[/yellow]")
                success = await client.model_manager.switch_model(model_name)
                if success:
                    active_model = model_name
                    console.print(f"[green]✓ Switched to {model_name}[/green]\n")
                else:
                    console.print(f"[red]✗ Failed to switch to {model_name}[/red]\n")
                continue
            
            # Chat with tool calling
            console.print()
            console.print("[bold green]Assistant:[/bold green] ", end="")
            
            response = await client.chat(user_input, conversation_id=conversation_id)
            
            # Print response as markdown
            console.print(Markdown(response))
            console.print()
            
        except KeyboardInterrupt:
            console.print("\n\n[yellow]Interrupted. Type 'quit' to exit.[/yellow]\n")
            continue
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]\n")
            continue


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Goodbye! 👋[/yellow]\n")
        sys.exit(0)
