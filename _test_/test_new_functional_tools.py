import asyncio
import sys
import os

# Add project root to sys.path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.turath_skill.scripts.turath_tools import (
    search_library,
    get_book_details,
    list_all_categories,
    get_filter_ids
)

async def test_tools():
    print("🧪 Starting Functional Tools Test...\n")

    # Test 1: List Categories (DB Check)
    print("--- Test 1: List Categories (Local DB) ---")
    try:
        cats = await list_all_categories()
        print(f"✅ Categories fetched: {len(cats.get('categories', []))} found.")
        if cats.get('categories'):
            print(f"   Sample: {cats['categories'][0]}")
    except Exception as e:
        print(f"❌ Failed: {e}")
    print("\n")

    # Test 2: Search Library 'صحيح البخاري'
    print("--- Test 2: Search Library 'صحيح البخاري' (API + DB Enrichment) ---")
    try:
        results = await search_library(query="صحيح البخاري") 
        data = results.get('data', [])
        print(f"✅ Search returned {len(data)} results.")
        
        if data:
            first_result = data[0]
            print("   First Result Enrichment Check:")
            print(f"   - Book ID: {first_result.get('book_id')}")
            print(f"   - Local Book Name: {first_result.get('local_book_name', 'N/A')}")
            print(f"   - Reference Info: {first_result.get('reference_info', 'N/A')}")
            
            # Save book_id for next test
            book_id = first_result.get('book_id')
            
            # Test 3: Get Book Details
            if book_id:
                print(f"\n--- Test 3: Get Book Details for ID {book_id} ---")
                details = await get_book_details(book_id=int(book_id))
                print(f"✅ Details fetched for: {details.get('local_book_name') or details.get('name')}")
                print(f"   - PDF Links: {details.get('local_pdf_links', 'None')}")

    except Exception as e:
        print(f"❌ Failed: {e}")
    print("\n")

    # Test 4: Get Filter IDs
    print("--- Test 4: Get Filter IDs (Local DB) ---")
    try:
        # Try to find a category ID for 'Fiqh' in Arabic
        filters = await get_filter_ids(category_name="فقه") 
        print(f"✅ Filter IDs result: {filters}")
    except Exception as e:
        print(f"❌ Failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_tools())
