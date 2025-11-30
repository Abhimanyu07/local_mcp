#!/usr/bin/env python3
"""Quick test script to interact with the local LLM directly."""

import asyncio
from config_manager import ConfigManager
from model_manager import ModelManager


async def main():
    print("🚀 Starting Local LLM Test...\n")
    
    # Initialize
    config = ConfigManager()
    model = ModelManager(config)
    
    # Simple chat
    print("=" * 60)
    print("Testing Chat...")
    print("=" * 60)
    
    messages = [
        {"role": "user", "content": "Hello! Explain what you are in one sentence."}
    ]
    
    print(f"\n💬 User: {messages[0]['content']}")
    print("\n🤖 Assistant: ", end="", flush=True)
    
    response = await model.chat(messages=messages)
    print(response['message']['content'])
    
    print("\n" + "=" * 60)
    print("✅ Test Complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
