"""Simple direct tool interface - no JSON parsing needed."""

import asyncio
from rich.console import Console
from rich.panel import Panel
from config_manager import ConfigManager
from model_manager import ModelManager
from llm_tools import LLMTools

console = Console()


class SimpleChat:
    """Simple chat with direct tool commands."""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.model_manager = ModelManager(self.config_manager)
        self.llm_tools = LLMTools(self.model_manager, self.config_manager)
        self.conversation_history = []
    
    async def handle_command(self, user_input: str) -> str:
        """Handle user commands and tool calls directly."""
        
        # Direct tool commands
        if user_input.startswith('/'):
            parts = user_input[1:].split()
            command = parts[0] if parts else ""
            
            if command == "models":
                result = await self.llm_tools.handle_list_models({})
                return result[0].text
            
            elif command == "switch" and len(parts) > 1:
                model_name = parts[1]
                result = await self.llm_tools.handle_switch_model({"model_name": model_name})
                return result[0].text
            
            elif command == "info":
                result = await self.llm_tools.handle_get_model_info({})
                return result[0].text
            
            elif command == "clear":
                self.conversation_history = []
                return "Conversation cleared"
            
            elif command == "help":
                return """Available commands:
/models - List all available models
/switch <model> - Switch to a different model
/info - Get info about current model
/clear - Clear conversation history
/help - Show this help

Or just chat normally!"""
            
            else:
                return f"Unknown command: /{command}. Type /help for available commands."
        
        # Regular chat
        self.conversation_history.append({"role": "user", "content": user_input})
        
        response = await self.model_manager.chat(messages=self.conversation_history)
        assistant_message = response['message']['content']
        
        self.conversation_history.append({"role": "assistant", "content": assistant_message})
        
        return assistant_message


async def main():
    """Run simple chat interface."""
    
    console.print()
    console.print(Panel.fit(
        "[bold cyan]Simple Local LLM Chat[/bold cyan]\n"
        "Direct tool access with slash commands",
        border_style="cyan"
    ))
    console.print()
    
    chat = SimpleChat()
    
    active_model = chat.config_manager.get_active_model()
    console.print(f"[green]✓ Ready![/green] Using model: [bold]{active_model}[/bold]")
    console.print()
    console.print("[cyan]Commands:[/cyan]")
    console.print("  /models - List models")
    console.print("  /switch <model> - Change model")
    console.print("  /info - Model info")
    console.print("  /clear - Clear history")
    console.print("  /help - Show help")
    console.print()
    console.print("[dim]Type 'quit' to exit[/dim]")
    console.print("─" * 60)
    console.print()
    
    while True:
        try:
            user_input = console.input("[bold blue]You:[/bold blue] ")
            
            if not user_input.strip():
                continue
            
            if user_input.lower() in ['quit', 'exit']:
                console.print("\n[yellow]Goodbye! 👋[/yellow]\n")
                break
            
            console.print()
            console.print("[bold green]Assistant:[/bold green] ", end="")
            
            response = await chat.handle_command(user_input)
            console.print(response)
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
