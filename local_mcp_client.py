"""Local MCP client that connects the LLM to MCP tools."""

import json
from typing import List, Dict, Any, Optional
from config_manager import ConfigManager
from model_manager import ModelManager
from llm_tools import LLMTools
from rich.console import Console

console = Console()


class LocalMCPClient:
    """Local MCP client that allows LLM to call its own tools."""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.model_manager = ModelManager(self.config_manager)
        self.llm_tools = LLMTools(self.model_manager, self.config_manager)
        self.available_tools = self._get_tool_definitions()
    
    def _get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get tool definitions in a format the LLM can understand."""
        tools = self.llm_tools.get_tools()
        
        # Convert MCP tool format to simple function calling format
        tool_defs = []
        for tool in tools:
            tool_defs.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema
            })
        
        return tool_defs
    
    def _create_system_prompt(self) -> str:
        """Create system prompt with available tools."""
        tools_desc = "\n".join([
            f"- {tool['name']}: {tool['description']}"
            for tool in self.available_tools
        ])
        
        return f"""You are a helpful AI assistant with access to tools.

AVAILABLE TOOLS:
{tools_desc}

TOOL CALLING FORMAT:
When you need to use a tool, respond with ONLY a JSON object (no other text):
{{"tool": "tool_name", "arguments": {{"arg": "value"}}}}

EXAMPLES:
User: "What models are available?"
You: {{"tool": "list_models", "arguments": {{}}}}

User: "Switch to mistral"
You: {{"tool": "switch_model", "arguments": {{"model_name": "mistral:7b"}}}}

User: "Tell me about the current model"
You: {{"tool": "get_model_info", "arguments": {{}}}}

IMPORTANT:
- If using a tool, respond with ONLY the JSON, nothing else
- After tool execution, you'll see the result and can respond normally
- If you don't need a tool, respond normally in plain text"""
    
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute an MCP tool and return the result."""
        try:
            result = await self.llm_tools.handle_tool_call(tool_name, arguments)
            # Extract text from TextContent
            if result and len(result) > 0:
                return result[0].text
            return "Tool executed successfully but returned no content."
        except Exception as e:
            return f"Error executing tool: {str(e)}"
    
    def _parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse LLM response to detect tool calls."""
        # Try to find JSON in the response
        try:
            # Look for JSON object
            start = response.find('{')
            end = response.rfind('}') + 1
            
            if start >= 0 and end > start:
                json_str = response[start:end]
                data = json.loads(json_str)
                
                # Check if it's a tool call
                if "tool" in data and "arguments" in data:
                    return data
        except json.JSONDecodeError:
            pass
        
        return None
    
    async def chat(
        self,
        message: str,
        conversation_id: str = "default",
        max_tool_calls: int = 5
    ) -> str:
        """
        Chat with the LLM, allowing it to call tools.
        
        Args:
            message: User message
            conversation_id: Conversation ID for history
            max_tool_calls: Maximum number of tool calls to prevent infinite loops
        
        Returns:
            Final response from the LLM
        """
        # Initialize conversation with system prompt if new
        if conversation_id not in self.llm_tools.conversation_history:
            self.llm_tools.conversation_history[conversation_id] = [
                {"role": "system", "content": self._create_system_prompt()}
            ]
        
        # Add user message
        self.llm_tools.conversation_history[conversation_id].append({
            "role": "user",
            "content": message
        })
        
        tool_calls_made = 0
        
        while tool_calls_made < max_tool_calls:
            # Get LLM response
            response = await self.model_manager.chat(
                messages=self.llm_tools.conversation_history[conversation_id]
            )
            
            assistant_message = response['message']['content']
            
            # Add to history
            self.llm_tools.conversation_history[conversation_id].append({
                "role": "assistant",
                "content": assistant_message
            })
            
            # Check if LLM wants to call a tool
            tool_call = self._parse_tool_call(assistant_message)
            
            if tool_call:
                tool_calls_made += 1
                tool_name = tool_call["tool"]
                arguments = tool_call["arguments"]
                
                console.print(f"[yellow]🔧 Calling tool: {tool_name}[/yellow]")
                console.print(f"[dim]Arguments: {arguments}[/dim]")
                
                # Execute tool
                tool_result = await self.execute_tool(tool_name, arguments)
                
                console.print(f"[green]✓ Tool result: {tool_result[:100]}...[/green]\n")
                
                # Add tool result to conversation
                self.llm_tools.conversation_history[conversation_id].append({
                    "role": "user",
                    "content": f"Tool '{tool_name}' returned: {tool_result}"
                })
                
                # Continue loop to get next response
                continue
            else:
                # No tool call, return the response
                return assistant_message
        
        return "Maximum tool calls reached. Please start a new conversation."
    
    async def chat_simple(self, message: str) -> str:
        """Simple chat without tool calling capability."""
        messages = [{"role": "user", "content": message}]
        response = await self.model_manager.chat(messages=messages)
        return response['message']['content']
