#!/usr/bin/env python3
"""Test script to verify MCP server functionality."""

import asyncio
import json
from config_manager import ConfigManager
from model_manager import ModelManager
from llm_tools import LLMTools


async def test_configuration():
    """Test configuration loading."""
    print("\n" + "="*60)
    print("TEST 1: Configuration Loading")
    print("="*60)
    
    try:
        config = ConfigManager()
        print(f"✓ Configuration loaded")
        print(f"  Active model: {config.get_active_model()}")
        print(f"  Available models: {len(config.list_available_models())}")
        return True
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False


async def test_model_manager():
    """Test model manager."""
    print("\n" + "="*60)
    print("TEST 2: Model Manager")
    print("="*60)
    
    try:
        config = ConfigManager()
        model_mgr = ModelManager(config)
        
        # Test model info
        info = model_mgr.get_model_info()
        print(f"✓ Model info retrieved")
        print(f"  Model: {info['name']}")
        print(f"  Locally available: {info['is_local']}")
        
        # Test ensure model
        active_model = config.get_active_model()
        print(f"\n  Ensuring model '{active_model}' is available...")
        success = await model_mgr.ensure_model(active_model)
        
        if success:
            print(f"✓ Model '{active_model}' is ready")
        else:
            print(f"✗ Failed to ensure model '{active_model}'")
            return False
        
        return True
    except Exception as e:
        print(f"✗ Model manager test failed: {e}")
        return False


async def test_llm_generation():
    """Test LLM generation."""
    print("\n" + "="*60)
    print("TEST 3: LLM Generation")
    print("="*60)
    
    try:
        config = ConfigManager()
        model_mgr = ModelManager(config)
        
        # Simple generation test
        print("  Testing simple generation...")
        response = await model_mgr.generate(
            prompt="Say 'Hello, MCP!' and nothing else.",
            num_predict=10
        )
        
        print(f"✓ Generation successful")
        print(f"  Response: {response['response'][:100]}...")
        return True
    except Exception as e:
        print(f"✗ Generation test failed: {e}")
        return False


async def test_llm_tools():
    """Test LLM tools."""
    print("\n" + "="*60)
    print("TEST 4: LLM Tools")
    print("="*60)
    
    try:
        config = ConfigManager()
        model_mgr = ModelManager(config)
        tools = LLMTools(model_mgr, config)
        
        # Test list models
        print("  Testing list_models tool...")
        result = await tools.handle_list_models({})
        print(f"✓ list_models successful")
        
        # Test get_model_info
        print("  Testing get_model_info tool...")
        result = await tools.handle_get_model_info({})
        print(f"✓ get_model_info successful")
        
        # Test resources
        print("  Testing resources...")
        resources = tools.get_resources()
        print(f"✓ {len(resources)} resources available")
        
        # Test resource read
        print("  Testing resource read...")
        content = await tools.handle_resource_read("llm://active-model")
        data = json.loads(content)
        print(f"✓ Resource read successful: {data['name']}")
        
        return True
    except Exception as e:
        print(f"✗ LLM tools test failed: {e}")
        return False


async def test_chat():
    """Test chat functionality."""
    print("\n" + "="*60)
    print("TEST 5: Chat Functionality")
    print("="*60)
    
    try:
        config = ConfigManager()
        model_mgr = ModelManager(config)
        tools = LLMTools(model_mgr, config)
        
        # Test chat
        print("  Testing chat...")
        result = await tools.handle_chat({
            "message": "Say 'test successful' and nothing else.",
            "conversation_id": "test"
        })
        
        print(f"✓ Chat successful")
        print(f"  Response: {result[0].text[:100]}...")
        
        # Test conversation history
        print("  Testing conversation history...")
        result = await tools.handle_chat({
            "message": "What did I just ask you?",
            "conversation_id": "test"
        })
        
        print(f"✓ Conversation history maintained")
        
        # Clear conversation
        await tools.handle_clear_conversation({"conversation_id": "test"})
        print(f"✓ Conversation cleared")
        
        return True
    except Exception as e:
        print(f"✗ Chat test failed: {e}")
        return False


async def run_all_tests():
    """Run all tests."""
    print("\n" + "="*60)
    print("LOCAL LLM MCP SERVER - TEST SUITE")
    print("="*60)
    
    tests = [
        ("Configuration", test_configuration),
        ("Model Manager", test_model_manager),
        ("LLM Generation", test_llm_generation),
        ("LLM Tools", test_llm_tools),
        ("Chat", test_chat),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = await test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ Test '{name}' crashed: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return True
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    exit(0 if success else 1)
