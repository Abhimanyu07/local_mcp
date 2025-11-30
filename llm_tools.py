"""LLM tools for MCP server integration."""

from typing import List, Dict, Any, Optional
from mcp.server import Server
from mcp.types import Tool, TextContent, Resource
import mcp.server.stdio
from model_manager import ModelManager
from config_manager import ConfigManager
from rich.console import Console

console = Console()


class LLMTools:
    """MCP tools for LLM interaction."""
    
    def __init__(self, model_manager: ModelManager, config_manager: ConfigManager):
        self.model_manager = model_manager
        self.config_manager = config_manager
        self.conversation_history: Dict[str, List[Dict[str, str]]] = {}
    
    def get_tools(self) -> List[Tool]:
        """Get list of MCP tools."""
        return [
            Tool(
                name="chat",
                description="Chat with the LLM using conversation history. Maintains context across messages.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "message": {
                            "type": "string",
                            "description": "The message to send to the LLM"
                        },
                        "conversation_id": {
                            "type": "string",
                            "description": "Optional conversation ID to maintain history",
                            "default": "default"
                        },
                        "system_prompt": {
                            "type": "string",
                            "description": "Optional system prompt to set context"
                        },
                        "model": {
                            "type": "string",
                            "description": "Optional model name to use (overrides active model)"
                        }
                    },
                    "required": ["message"]
                }
            ),
            Tool(
                name="complete",
                description="Get a single completion from the LLM without conversation history.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "prompt": {
                            "type": "string",
                            "description": "The prompt for completion"
                        },
                        "model": {
                            "type": "string",
                            "description": "Optional model name to use (overrides active model)"
                        },
                        "temperature": {
                            "type": "number",
                            "description": "Temperature for generation (0.0-2.0)",
                            "default": 0.7
                        }
                    },
                    "required": ["prompt"]
                }
            ),
            Tool(
                name="switch_model",
                description="Switch to a different LLM model (hot-swap). Downloads model if not available.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "model_name": {
                            "type": "string",
                            "description": "Name of the model to switch to"
                        }
                    },
                    "required": ["model_name"]
                }
            ),
            Tool(
                name="list_models",
                description="List all available models from the registry.",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="get_model_info",
                description="Get detailed information about a model.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "model_name": {
                            "type": "string",
                            "description": "Optional model name (defaults to active model)"
                        }
                    },
                    "required": []
                }
            ),
            Tool(
                name="clear_conversation",
                description="Clear conversation history for a specific conversation ID.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "conversation_id": {
                            "type": "string",
                            "description": "Conversation ID to clear",
                            "default": "default"
                        }
                    },
                    "required": []
                }
            )
        ]
    
    def get_resources(self) -> List[Resource]:
        """Get list of MCP resources."""
        return [
            Resource(
                uri="llm://active-model",
                name="Active Model",
                description="Information about the currently active LLM model",
                mimeType="application/json"
            ),
            Resource(
                uri="llm://available-models",
                name="Available Models",
                description="List of all available models in the registry",
                mimeType="application/json"
            ),
            Resource(
                uri="llm://config",
                name="Configuration",
                description="Current server configuration",
                mimeType="application/json"
            )
        ]
    
    async def handle_chat(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle chat tool invocation."""
        message = arguments["message"]
        conversation_id = arguments.get("conversation_id", "default")
        system_prompt = arguments.get("system_prompt")
        model = arguments.get("model")
        
        # Initialize conversation if needed
        if conversation_id not in self.conversation_history:
            self.conversation_history[conversation_id] = []
            if system_prompt:
                self.conversation_history[conversation_id].append({
                    "role": "system",
                    "content": system_prompt
                })
        
        # Add user message
        self.conversation_history[conversation_id].append({
            "role": "user",
            "content": message
        })
        
        # Get response
        response = await self.model_manager.chat(
            messages=self.conversation_history[conversation_id],
            model=model
        )
        
        # Add assistant response to history
        assistant_message = response['message']['content']
        self.conversation_history[conversation_id].append({
            "role": "assistant",
            "content": assistant_message
        })
        
        return [TextContent(type="text", text=assistant_message)]
    
    async def handle_complete(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle completion tool invocation."""
        prompt = arguments["prompt"]
        model = arguments.get("model")
        temperature = arguments.get("temperature", 0.7)
        
        response = await self.model_manager.generate(
            prompt=prompt,
            model=model,
            temperature=temperature
        )
        
        return [TextContent(type="text", text=response['response'])]
    
    async def handle_switch_model(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle model switch tool invocation."""
        model_name = arguments["model_name"]
        
        success = await self.model_manager.switch_model(model_name)
        
        if success:
            return [TextContent(
                type="text",
                text=f"Successfully switched to model: {model_name}"
            )]
        else:
            return [TextContent(
                type="text",
                text=f"Failed to switch to model: {model_name}"
            )]
    
    async def handle_list_models(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle list models tool invocation."""
        models = self.config_manager.list_available_models()
        active_model = self.config_manager.get_active_model()
        
        output = "Available Models:\n\n"
        for key, model in models.items():
            active_marker = "✓ " if model.name == active_model else "  "
            output += f"{active_marker}{model.name}\n"
            output += f"   Description: {model.description}\n"
            output += f"   Size: {model.size}\n"
            output += f"   Context Length: {model.context_length}\n\n"
        
        return [TextContent(type="text", text=output)]
    
    async def handle_get_model_info(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle get model info tool invocation."""
        model_name = arguments.get("model_name")
        
        info = self.model_manager.get_model_info(model_name)
        
        output = f"Model Information:\n\n"
        output += f"Name: {info.get('name', 'N/A')}\n"
        output += f"Description: {info.get('description', 'N/A')}\n"
        output += f"Size: {info.get('size', 'N/A')}\n"
        output += f"Context Length: {info.get('context_length', 'N/A')}\n"
        output += f"Locally Available: {'Yes' if info.get('is_local') else 'No'}\n"
        output += f"Active: {'Yes' if info.get('is_active') else 'No'}\n"
        
        return [TextContent(type="text", text=output)]
    
    async def handle_clear_conversation(self, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle clear conversation tool invocation."""
        conversation_id = arguments.get("conversation_id", "default")
        
        if conversation_id in self.conversation_history:
            del self.conversation_history[conversation_id]
            return [TextContent(
                type="text",
                text=f"Cleared conversation: {conversation_id}"
            )]
        else:
            return [TextContent(
                type="text",
                text=f"Conversation not found: {conversation_id}"
            )]
    
    async def handle_tool_call(self, name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        """Route tool calls to appropriate handlers."""
        handlers = {
            "chat": self.handle_chat,
            "complete": self.handle_complete,
            "switch_model": self.handle_switch_model,
            "list_models": self.handle_list_models,
            "get_model_info": self.handle_get_model_info,
            "clear_conversation": self.handle_clear_conversation
        }
        
        handler = handlers.get(name)
        if handler:
            return await handler(arguments)
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    async def handle_resource_read(self, uri: str) -> str:
        """Handle resource read requests."""
        import json
        
        if uri == "llm://active-model":
            info = self.model_manager.get_model_info()
            return json.dumps(info, indent=2)
        
        elif uri == "llm://available-models":
            models = self.config_manager.list_available_models()
            models_dict = {k: v.model_dump() for k, v in models.items()}
            return json.dumps(models_dict, indent=2)
        
        elif uri == "llm://config":
            config = self.config_manager.config.model_dump()
            return json.dumps(config, indent=2)
        
        else:
            return json.dumps({"error": f"Unknown resource: {uri}"})
