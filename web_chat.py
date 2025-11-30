"""Web-based chat interface with MCP tool calling."""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import asyncio
import json
from local_mcp_client import LocalMCPClient
from rich.console import Console

console = Console()

app = FastAPI(title="Local LLM Chat")
client = None


@app.on_event("startup")
async def startup():
    """Initialize the MCP client on startup."""
    global client
    console.print("[yellow]Initializing Local MCP Client...[/yellow]")
    client = LocalMCPClient()
    console.print("[green]✓ Ready![/green]")


@app.get("/")
async def get_chat_page():
    """Serve the chat interface."""
    return HTMLResponse(content=HTML_TEMPLATE)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for chat."""
    await websocket.accept()
    conversation_id = f"web_{id(websocket)}"
    
    try:
        # Send initial info
        await websocket.send_json({
            "type": "info",
            "model": client.config_manager.get_active_model(),
            "tools": [t["name"] for t in client.available_tools]
        })
        
        while True:
            # Receive message
            data = await websocket.receive_json()
            message_type = data.get("type")
            
            if message_type == "chat":
                user_message = data.get("message")
                
                # Send typing indicator
                await websocket.send_json({"type": "typing", "value": True})
                
                try:
                    # Get response with tool calling
                    response = await client.chat(user_message, conversation_id=conversation_id)
                    
                    # Send response
                    await websocket.send_json({
                        "type": "message",
                        "content": response
                    })
                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "content": str(e)
                    })
                finally:
                    await websocket.send_json({"type": "typing", "value": False})
            
            elif message_type == "switch_model":
                model_name = data.get("model")
                success = await client.model_manager.switch_model(model_name)
                
                await websocket.send_json({
                    "type": "model_switched",
                    "success": success,
                    "model": model_name if success else client.config_manager.get_active_model()
                })
            
            elif message_type == "list_models":
                models = client.config_manager.list_available_models()
                await websocket.send_json({
                    "type": "models_list",
                    "models": [
                        {
                            "name": m.name,
                            "description": m.description,
                            "active": m.name == client.config_manager.get_active_model()
                        }
                        for m in models.values()
                    ]
                })
            
            elif message_type == "clear":
                if conversation_id in client.llm_tools.conversation_history:
                    del client.llm_tools.conversation_history[conversation_id]
                await websocket.send_json({"type": "cleared"})
    
    except WebSocketDisconnect:
        console.print(f"[yellow]Client disconnected[/yellow]")


# HTML Template for the chat interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Local LLM Chat</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .chat-container {
            width: 100%;
            max-width: 900px;
            height: 90vh;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .chat-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .chat-header h1 {
            font-size: 24px;
            font-weight: 600;
        }
        
        .model-info {
            font-size: 14px;
            opacity: 0.9;
        }
        
        .chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            background: #f8f9fa;
        }
        
        .message {
            margin-bottom: 16px;
            display: flex;
            gap: 12px;
        }
        
        .message.user {
            flex-direction: row-reverse;
        }
        
        .message-avatar {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            flex-shrink: 0;
        }
        
        .message.user .message-avatar {
            background: #667eea;
        }
        
        .message.assistant .message-avatar {
            background: #764ba2;
        }
        
        .message-content {
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 12px;
            line-height: 1.5;
        }
        
        .message.user .message-content {
            background: #667eea;
            color: white;
        }
        
        .message.assistant .message-content {
            background: white;
            color: #333;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .message.tool {
            font-size: 13px;
            color: #666;
            font-style: italic;
            margin-left: 52px;
        }
        
        .typing-indicator {
            display: none;
            padding: 12px 16px;
            background: white;
            border-radius: 12px;
            width: fit-content;
            margin-left: 52px;
        }
        
        .typing-indicator.active {
            display: block;
        }
        
        .typing-indicator span {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #999;
            margin: 0 2px;
            animation: typing 1.4s infinite;
        }
        
        .typing-indicator span:nth-child(2) {
            animation-delay: 0.2s;
        }
        
        .typing-indicator span:nth-child(3) {
            animation-delay: 0.4s;
        }
        
        @keyframes typing {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-10px); }
        }
        
        .chat-input-container {
            padding: 20px;
            background: white;
            border-top: 1px solid #e0e0e0;
        }
        
        .chat-input-wrapper {
            display: flex;
            gap: 12px;
        }
        
        .chat-input {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e0e0e0;
            border-radius: 24px;
            font-size: 15px;
            outline: none;
            transition: border-color 0.3s;
        }
        
        .chat-input:focus {
            border-color: #667eea;
        }
        
        .send-button {
            padding: 12px 24px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 24px;
            font-size: 15px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        
        .send-button:hover {
            transform: scale(1.05);
        }
        
        .send-button:active {
            transform: scale(0.95);
        }
        
        .tools-info {
            font-size: 12px;
            color: #666;
            margin-top: 8px;
        }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="chat-header">
            <div>
                <h1>🤖 Local LLM Chat</h1>
                <div class="model-info">Model: <span id="current-model">Loading...</span></div>
            </div>
        </div>
        
        <div class="chat-messages" id="messages">
            <div class="message assistant">
                <div class="message-avatar">🤖</div>
                <div class="message-content">
                    Hello! I'm your local AI assistant with tool-calling capabilities. I can help you with various tasks using my built-in tools. How can I help you today?
                </div>
            </div>
        </div>
        
        <div class="typing-indicator" id="typing">
            <span></span>
            <span></span>
            <span></span>
        </div>
        
        <div class="chat-input-container">
            <div class="chat-input-wrapper">
                <input 
                    type="text" 
                    class="chat-input" 
                    id="message-input" 
                    placeholder="Type your message..."
                    autocomplete="off"
                >
                <button class="send-button" id="send-button">Send</button>
            </div>
            <div class="tools-info" id="tools-info">Available tools: Loading...</div>
        </div>
    </div>
    
    <script>
        const ws = new WebSocket(`ws://${window.location.host}/ws`);
        const messagesDiv = document.getElementById('messages');
        const messageInput = document.getElementById('message-input');
        const sendButton = document.getElementById('send-button');
        const typingIndicator = document.getElementById('typing');
        const currentModelSpan = document.getElementById('current-model');
        const toolsInfo = document.getElementById('tools-info');
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.type === 'info') {
                currentModelSpan.textContent = data.model;
                toolsInfo.textContent = `Available tools: ${data.tools.join(', ')}`;
            }
            else if (data.type === 'message') {
                addMessage('assistant', data.content);
            }
            else if (data.type === 'typing') {
                typingIndicator.classList.toggle('active', data.value);
                if (data.value) {
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
            }
            else if (data.type === 'model_switched') {
                if (data.success) {
                    currentModelSpan.textContent = data.model;
                    addMessage('system', `Switched to model: ${data.model}`);
                }
            }
        };
        
        function addMessage(role, content) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${role}`;
            
            if (role === 'system') {
                messageDiv.innerHTML = `<div class="message tool">${content}</div>`;
            } else {
                const avatar = role === 'user' ? '👤' : '🤖';
                messageDiv.innerHTML = `
                    <div class="message-avatar">${avatar}</div>
                    <div class="message-content">${content}</div>
                `;
            }
            
            messagesDiv.appendChild(messageDiv);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
        
        function sendMessage() {
            const message = messageInput.value.trim();
            if (!message) return;
            
            addMessage('user', message);
            ws.send(JSON.stringify({
                type: 'chat',
                message: message
            }));
            
            messageInput.value = '';
        }
        
        sendButton.addEventListener('click', sendMessage);
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });
    </script>
</body>
</html>
"""


if __name__ == "__main__":
    import uvicorn
    console.print("\n[bold cyan]Starting Local LLM Web Chat[/bold cyan]")
    console.print("[yellow]Open your browser to:[/yellow] [bold]http://localhost:8000[/bold]\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
