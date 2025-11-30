#!/usr/bin/env python3
"""Example script demonstrating local LLM usage without MCP."""

import asyncio
from config_manager import ConfigManager
from model_manager import ModelManager


async def main():
    """Run example interactions with the local LLM."""
    
    # Initialize
    print("Initializing Local LLM...")
    config = ConfigManager()
    model = ModelManager(config)
    
    # Example 1: Simple completion
    print("\n" + "="*60)
    print("Example 1: Simple Completion")
    print("="*60)
    
    prompt = "Explain what an MCP server is in one sentence."
    print(f"\nPrompt: {prompt}")
    
    response = await model.generate(prompt=prompt)
    print(f"\nResponse: {response['response']}")
    
    # Example 2: Chat with conversation history
    print("\n" + "="*60)
    print("Example 2: Chat Conversation")
    print("="*60)
    
    messages = [
        {"role": "user", "content": "What is Python?"},
    ]
    
    print(f"\nUser: {messages[0]['content']}")
    response = await model.chat(messages=messages)
    assistant_msg = response['message']['content']
    print(f"Assistant: {assistant_msg}")
    
    # Continue conversation
    messages.append({"role": "assistant", "content": assistant_msg})
    messages.append({"role": "user", "content": "What are its main uses?"})
    
    print(f"\nUser: {messages[-1]['content']}")
    response = await model.chat(messages=messages)
    print(f"Assistant: {response['message']['content']}")
    
    # Example 3: Model switching
    print("\n" + "="*60)
    print("Example 3: Hot-Swap Model")
    print("="*60)
    
    print(f"\nCurrent model: {config.get_active_model()}")
    
    # List available models
    print("\nAvailable models:")
    for name, model_config in config.list_available_models().items():
        print(f"  - {model_config.name}: {model_config.description}")
    
    # Switch model (if you have another model downloaded)
    # Uncomment to test:
    # print("\nSwitching to llama3.2:3b...")
    # await model.switch_model("llama3.2:3b")
    # print(f"New active model: {config.get_active_model()}")
    
    # Example 4: Model info
    print("\n" + "="*60)
    print("Example 4: Model Information")
    print("="*60)
    
    info = model.get_model_info()
    print(f"\nActive Model Info:")
    print(f"  Name: {info['name']}")
    print(f"  Description: {info['description']}")
    print(f"  Size: {info['size']}")
    print(f"  Context Length: {info['context_length']}")
    print(f"  Locally Available: {info['is_local']}")
    
    print("\n" + "="*60)
    print("Examples completed!")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
