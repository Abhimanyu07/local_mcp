"""Configuration management for Local LLM MCP Server."""

import os
from pathlib import Path
from typing import Dict, Any, Optional, Callable
import yaml
from pydantic import BaseModel, Field
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent
from rich.console import Console

console = Console()


class ModelConfig(BaseModel):
    """Configuration for a single model."""
    name: str
    description: str
    size: str
    context_length: int = Field(alias="context_length", default=4096)


class ModelParams(BaseModel):
    """Model generation parameters."""
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40
    num_ctx: int = 4096
    num_predict: int = 512
    repeat_penalty: float = 1.1


class ServerConfig(BaseModel):
    """MCP Server configuration."""
    name: str = "local-llm-server"
    version: str = "1.0.0"
    transport: str = "stdio"


class OllamaConfig(BaseModel):
    """Ollama client configuration."""
    host: str = "http://localhost:11434"
    timeout: int = 120
    auto_pull: bool = True


class HotReloadConfig(BaseModel):
    """Hot-reload configuration."""
    enabled: bool = True
    watch_config: bool = True


class Config(BaseModel):
    """Main configuration model."""
    active_model: str
    models: Dict[str, ModelConfig]
    model_params: ModelParams
    server: ServerConfig
    ollama: OllamaConfig
    hot_reload: HotReloadConfig


class ConfigFileHandler(FileSystemEventHandler):
    """Handler for configuration file changes."""
    
    def __init__(self, config_path: Path, callback: Callable):
        self.config_path = config_path
        self.callback = callback
        
    def on_modified(self, event: FileModifiedEvent):
        """Handle file modification events."""
        if event.src_path == str(self.config_path):
            console.print(f"[yellow]Config file changed, reloading...[/yellow]")
            self.callback()


class ConfigManager:
    """Manages configuration loading, validation, and hot-reloading."""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self.config: Optional[Config] = None
        self.observer: Optional[Observer] = None
        self.reload_callbacks: list[Callable] = []
        
        # Load initial configuration
        self.load_config()
        
    def load_config(self) -> Config:
        """Load and validate configuration from YAML file."""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"Config file not found: {self.config_path}")
            
            with open(self.config_path, 'r') as f:
                config_data = yaml.safe_load(f)
            
            self.config = Config(**config_data)
            console.print(f"[green]✓[/green] Configuration loaded successfully")
            console.print(f"[blue]Active model:[/blue] {self.config.active_model}")
            
            return self.config
            
        except Exception as e:
            console.print(f"[red]✗ Error loading configuration:[/red] {e}")
            raise
    
    def reload_config(self):
        """Reload configuration and trigger callbacks."""
        try:
            old_model = self.config.active_model if self.config else None
            self.load_config()
            new_model = self.config.active_model
            
            # Trigger callbacks if model changed
            if old_model != new_model:
                console.print(f"[yellow]Model changed: {old_model} → {new_model}[/yellow]")
                for callback in self.reload_callbacks:
                    callback(new_model)
                    
        except Exception as e:
            console.print(f"[red]✗ Error reloading configuration:[/red] {e}")
    
    def register_reload_callback(self, callback: Callable):
        """Register a callback to be called when config is reloaded."""
        self.reload_callbacks.append(callback)
    
    def start_watching(self):
        """Start watching the configuration file for changes."""
        if not self.config.hot_reload.watch_config:
            return
            
        handler = ConfigFileHandler(self.config_path, self.reload_config)
        self.observer = Observer()
        self.observer.schedule(handler, str(self.config_path.parent), recursive=False)
        self.observer.start()
        console.print(f"[green]✓[/green] Watching config file for changes")
    
    def stop_watching(self):
        """Stop watching the configuration file."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            console.print("[yellow]Stopped watching config file[/yellow]")
    
    def get_active_model(self) -> str:
        """Get the currently active model name."""
        return self.config.active_model
    
    def set_active_model(self, model_name: str):
        """Set the active model and update config file."""
        if model_name not in self.config.models:
            available = ", ".join(self.config.models.keys())
            raise ValueError(f"Model '{model_name}' not found. Available: {available}")
        
        # Update in-memory config
        self.config.active_model = model_name
        
        # Update config file
        with open(self.config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        config_data['active_model'] = model_name
        
        with open(self.config_path, 'w') as f:
            yaml.dump(config_data, f, default_flow_style=False)
        
        console.print(f"[green]✓[/green] Active model set to: {model_name}")
        
        # Trigger callbacks
        for callback in self.reload_callbacks:
            callback(model_name)
    
    def get_model_config(self, model_name: Optional[str] = None) -> ModelConfig:
        """Get configuration for a specific model."""
        if model_name is None:
            model_name = self.config.active_model
        
        if model_name not in self.config.models:
            raise ValueError(f"Model '{model_name}' not found in configuration")
        
        return self.config.models[model_name]
    
    def list_available_models(self) -> Dict[str, ModelConfig]:
        """List all available models from configuration."""
        return self.config.models
