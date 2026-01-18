#!/usr/bin/env python3
"""
Test direct function calls (tanpa MCP)
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.turath_skill.scripts.turath_tools import (
    list_all_categories,
    get_filter_ids,
    search_library,
)


async def test_direct_functions():
    print("Testing direct function calls (tanpa MCP)...")
    print("=" * 60)

    # Test list_all_categories
    print("\n=== Testing list_all_categories ===")
    try:
        result = await list_all_categories()
        cats = result.get("categories", [])
        print(f"✅ Ditemukan {len(cats)} kategori")
        if cats:
            print(f"   Contoh: {[c['name'] for c in cats[:5]]}")
    except Exception as e:
        print(f"❌ Error: {e}")

    # Test get_filter_ids with different terms
    print("\n=== Testing get_filter_ids ===")
    test_terms = ["فقه", "الفقه", "نحو", "حديث"]

    for term in test_terms:
        try:
            result = await get_filter_ids(category_name=term)
            cat_ids = result.get("category_ids")
            print(f"✅ Term '{term}': category_ids = {cat_ids}")
        except Exception as e:
            print(f"❌ Error with term '{term}': {e}")

    # Test search_library
    print("\n=== Testing search_library ===")
    try:
        result = await search_library(query="صحيح البخاري", precision=3)
        count = result.get("count", 0)
        data = result.get("data", [])
        print(f"✅ Search 'صحيح البخاري': {count} total, {len(data)} returned")
        if data:
            first = data[0]
            print(f"   First result: {first.get('local_book_name', 'N/A')}")
    except Exception as e:
        print(f"❌ Error: {e}")

    print("\n" + "=" * 60)
    print("✅ All direct function tests completed!")


if __name__ == "__main__":
    asyncio.run(test_direct_functions())
