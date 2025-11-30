"""Model management for Local LLM MCP Server using Ollama."""

import asyncio
from typing import Optional, Dict, Any, List
import ollama
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from config_manager import ConfigManager, ModelConfig

console = Console()


class ModelManager:
    """Manages LLM models via Ollama."""
    
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.client = ollama.Client(host=config_manager.config.ollama.host)
        self.current_model: Optional[str] = None
        
    async def ensure_model(self, model_name: str) -> bool:
        """Ensure a model is available, downloading if necessary."""
        try:
            # Check if model exists locally
            local_models = self.list_local_models()
            
            if model_name in local_models:
                console.print(f"[green]✓[/green] Model '{model_name}' is already available")
                return True
            
            # Auto-pull if enabled
            if self.config_manager.config.ollama.auto_pull:
                console.print(f"[yellow]Downloading model '{model_name}'...[/yellow]")
                return await self.pull_model(model_name)
            else:
                console.print(f"[red]✗ Model '{model_name}' not found and auto_pull is disabled[/red]")
                return False
                
        except Exception as e:
            console.print(f"[red]✗ Error ensuring model:[/red] {e}")
            return False
    
    async def pull_model(self, model_name: str) -> bool:
        """Download a model from Ollama registry."""
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                task = progress.add_task(f"Pulling {model_name}...", total=None)
                
                # Pull model (this is synchronous in ollama library)
                # We'll run it in a thread pool to avoid blocking
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    lambda: self.client.pull(model_name)
                )
                
                progress.update(task, completed=True)
            
            console.print(f"[green]✓[/green] Successfully pulled model '{model_name}'")
            return True
            
        except Exception as e:
            console.print(f"[red]✗ Error pulling model:[/red] {e}")
            return False
    
    def list_local_models(self) -> List[str]:
        """List models available locally."""
        try:
            models = self.client.list()
            return [model['name'] for model in models.get('models', [])]
        except Exception as e:
            console.print(f"[red]✗ Error listing models:[/red] {e}")
            return []
    
    def delete_model(self, model_name: str) -> bool:
        """Delete a model from local storage."""
        try:
            self.client.delete(model_name)
            console.print(f"[green]✓[/green] Deleted model '{model_name}'")
            return True
        except Exception as e:
            console.print(f"[red]✗ Error deleting model:[/red] {e}")
            return False
    
    async def switch_model(self, model_name: str) -> bool:
        """Switch to a different model (hot-swap)."""
        try:
            # Ensure model is available
            if not await self.ensure_model(model_name):
                return False
            
            # Update configuration
            self.config_manager.set_active_model(model_name)
            self.current_model = model_name
            
            console.print(f"[green]✓[/green] Switched to model '{model_name}'")
            return True
            
        except Exception as e:
            console.print(f"[red]✗ Error switching model:[/red] {e}")
            return False
    
    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = False,
        **kwargs
    ) -> Any:
        """Generate text using the active model."""
        if model is None:
            model = self.config_manager.get_active_model()
        
        # Ensure model is available
        await self.ensure_model(model)
        
        # Merge default params with kwargs
        params = self.config_manager.config.model_params.model_dump()
        params.update(kwargs)
        
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.generate(
                    model=model,
                    prompt=prompt,
                    stream=stream,
                    options=params
                )
            )
            return response
            
        except Exception as e:
            console.print(f"[red]✗ Error generating:[/red] {e}")
            raise
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = False,
        **kwargs
    ) -> Any:
        """Chat with the active model."""
        if model is None:
            model = self.config_manager.get_active_model()
        
        # Ensure model is available
        await self.ensure_model(model)
        
        # Merge default params with kwargs
        params = self.config_manager.config.model_params.model_dump()
        params.update(kwargs)
        
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat(
                    model=model,
                    messages=messages,
                    stream=stream,
                    options=params
                )
            )
            return response
            
        except Exception as e:
            console.print(f"[red]✗ Error in chat:[/red] {e}")
            raise
    
    def get_model_info(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Get information about a model."""
        if model_name is None:
            model_name = self.config_manager.get_active_model()
        
        try:
            # Get config info
            model_config = self.config_manager.get_model_config(model_name)
            
            # Check if locally available
            local_models = self.list_local_models()
            is_local = model_name in local_models
            
            return {
                "name": model_config.name,
                "description": model_config.description,
                "size": model_config.size,
                "context_length": model_config.context_length,
                "is_local": is_local,
                "is_active": model_name == self.config_manager.get_active_model()
            }
            
        except Exception as e:
            console.print(f"[red]✗ Error getting model info:[/red] {e}")
            return {}
