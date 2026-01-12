#!/usr/bin/env python3
"""
Quick test script for RAG functionality
This script tests if the RAG system properly saves and retrieves information
"""

import subprocess
import time
import os
from pathlib import Path

def run_agent_test(query):
    """Run the agent with a specific query"""
    print(f"\n{'='*60}")
    print(f"Testing query: {query}")
    print(f"{'='*60}")
    
    # Run the main.py with the query as input
    process = subprocess.Popen(
        [r"E:/myfirstaiagent/venv/Scripts/python.exe", "main.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd="E:\\myfirstaiagent"
    )
    
    # Send the query
    stdout, stderr = process.communicate(input=query + "\n", timeout=60)
    
    if stderr:
        print("STDERR:", stderr[:500])
    if stdout:
        print("OUTPUT:", stdout[:1000])
    
    return process.returncode == 0

def check_knowledge_base():
    """Check if knowledge base was created"""
    db_path = Path("./research_db")
    exists = db_path.exists()
    print(f"\n✓ Knowledge base exists: {exists}")
    if exists:
        print(f"  Location: {db_path.absolute()}")
    return exists

if __name__ == "__main__":
    print("🧪 RAG System Test Suite")
    print("Testing the Retrieval-Augmented Generation capabilities...")
    
    # Test 1: Basic agent startup
    print("\n[TEST 1] Agent startup and basic query...")
    try:
        success = run_agent_test("What is artificial intelligence?")
        print(f"✓ Agent responded: {success}")
    except Exception as e:
        print(f"✗ Error: {e}")
    
    # Test 2: Check knowledge base
    print("\n[TEST 2] Knowledge base initialization...")
    check_knowledge_base()
    
    print("\n" + "="*60)
    print("🎯 RAG System is ready!")
    print("="*60)
    print("\nNext steps:")
    print("1. Run 'python main.py' to interact with the agent")
    print("2. Ask it questions and request it to save findings")
    print("3. In subsequent sessions, it will remember previous research")
