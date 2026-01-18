#!/usr/bin/env python3
"""
Test available tools/functions (tanpa MCP)
"""
import asyncio
import sys
import os
import inspect

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.turath_skill.scripts import turath_tools


async def test_available_tools():
    print("Testing available tools/functions (tanpa MCP)...")
    print("=" * 60)

    # List all available functions in turath_tools
    print("\n📚 Available Functions in turath_tools:")
    print("-" * 60)

    functions = []
    for name, obj in inspect.getmembers(turath_tools):
        if inspect.isfunction(obj) and not name.startswith("_"):
            functions.append((name, obj))

    for i, (name, func) in enumerate(functions, 1):
        sig = inspect.signature(func)
        doc = func.__doc__ or "No description"
        doc_first_line = doc.strip().split("\n")[0]

        print(f"\n{i}. 🔧 {name}{sig}")
        print(f"   📝 {doc_first_line}")

    print("\n" + "=" * 60)
    print(f"✅ Total {len(functions)} functions available")

    # Quick test each async function
    print("\n🧪 Quick Test Each Function:")
    print("-" * 60)

    # Test list_all_categories
    print("\n• list_all_categories()...")
    try:
        result = await turath_tools.list_all_categories()
        print(f"  ✅ OK - {len(result.get('categories', []))} categories")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test list_all_authors
    print("\n• list_all_authors()...")
    try:
        result = await turath_tools.list_all_authors()
        print(f"  ✅ OK - {len(result.get('authors', []))} authors")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test get_filter_ids
    print("\n• get_filter_ids(category_name='فقه')...")
    try:
        result = await turath_tools.get_filter_ids(category_name="فقه")
        print(f"  ✅ OK - category_ids: {result.get('category_ids')}")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test search_library
    print("\n• search_library(query='القرآن')...")
    try:
        result = await turath_tools.search_library(query="القرآن", precision=3)
        print(f"  ✅ OK - {result.get('count', 0)} results")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test get_book_details
    print("\n• get_book_details(book_id=9942)...")
    try:
        result = await turath_tools.get_book_details(book_id=9942)
        print(f"  ✅ OK - {result.get('local_book_name', 'N/A')}")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    # Test get_page_content
    print("\n• get_page_content(book_id=9942, page_number=1)...")
    try:
        result = await turath_tools.get_page_content(book_id=9942, page_number=1)
        text = result.get('text', '')
        print(f"  ✅ OK - {len(text)} chars")
    except Exception as e:
        print(f"  ❌ Error: {e}")

    print("\n" + "=" * 60)
    print("✅ All tool tests completed!")


if __name__ == "__main__":
    asyncio.run(test_available_tools())
