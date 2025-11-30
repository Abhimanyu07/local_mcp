#!/usr/bin/env python3
"""Debug version of chat to see what's happening with tool calls."""

import asyncio
import json
from rich.console import Console
from local_mcp_client import LocalMCPClient

console = Console()


async def main():
    console.print("\n[bold cyan]Debug Chat - Tool Call Diagnostics[/bold cyan]\n")
    
    # Initialize
    client = LocalMCPClient()
    console.print(f"[green]✓ Initialized[/green] Model: {client.config_manager.get_active_model()}\n")
    
    # Test 1: Simple chat without tools
    console.print("[yellow]Test 1: Simple chat (no tools)[/yellow]")
    response = await client.chat_simple("Say hello in one sentence")
    console.print(f"Response: {response}\n")
    
    # Test 2: Chat that should trigger a tool
    console.print("[yellow]Test 2: Chat that should trigger tool[/yellow]")
    
    # Manually check what the LLM responds
    messages = [
        {"role": "system", "content": client._create_system_prompt()},
        {"role": "user", "content": "List all available models using the list_models tool"}
    ]
    
    console.print("[dim]Sending to LLM...[/dim]")
    raw_response = await client.model_manager.chat(messages=messages)
    llm_output = raw_response['message']['content']
    
    console.print(f"\n[cyan]Raw LLM Output:[/cyan]")
    console.print(llm_output)
    console.print()
    
    # Check if it's a tool call
    tool_call = client._parse_tool_call(llm_output)
    
    if tool_call:
        console.print(f"[green]✓ Tool call detected:[/green] {tool_call}")
        
        # Execute the tool
        console.print(f"\n[yellow]Executing tool...[/yellow]")
        result = await client.execute_tool(tool_call['tool'], tool_call['arguments'])
        console.print(f"\n[green]Tool result:[/green]")
        console.print(result)
    else:
        console.print("[red]✗ No tool call detected in response[/red]")
        console.print("[dim]The LLM might not be following the tool calling format[/dim]")
    
    console.print("\n" + "="*60)
    console.print("[bold]Diagnosis:[/bold]")
    console.print("If you see a tool call detected and executed above, tools are working!")
    console.print("If not, the LLM might need better prompting or a different model.")
    console.print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
