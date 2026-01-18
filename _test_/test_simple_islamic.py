#!/usr/bin/env python3
"""
Test simple Islamic query (tanpa MCP)
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.turath_skill.scripts.turath_tools import (
    search_library,
    get_filter_ids,
    get_book_details,
)


async def test_simple_islamic():
    print("Testing simple Islamic query (tanpa MCP)...")
    print("=" * 60)

    # Query: Cari buku tentang الفقه الشافعي
    query_term = "الفقه الشافعي"
    print(f"\nQuery: Cari buku tentang {query_term}")
    print("-" * 60)

    # Step 1: Get filter IDs for Shafi'i Fiqh
    print("\n1. Mencari category ID untuk Fiqh Syafi'i...")
    filter_result = await get_filter_ids(category_name=query_term)
    cat_ids = filter_result.get("category_ids")
    print(f"   Category IDs: {cat_ids}")

    # Step 2: Search library
    print("\n2. Mencari di perpustakaan...")
    search_result = await search_library(
        query=query_term,
        category=int(cat_ids.split(',')[0]) if cat_ids else None,
        precision=3
    )

    count = search_result.get("count", 0)
    data = search_result.get("data", [])
    print(f"   Ditemukan: {count} total hasil, {len(data)} ditampilkan")

    # Step 3: Display results
    print("\n3. Hasil Pencarian:")
    print("-" * 60)

    for i, item in enumerate(data[:5], 1):
        book_name = item.get("local_book_name") or "Unknown"
        author = item.get("local_author_name") or "Unknown"
        category = item.get("local_cat_name") or "Unknown"
        book_id = item.get("book_id")

        print(f"\n   {i}. 📖 {book_name}")
        print(f"      ✍️  Penulis: {author}")
        print(f"      📁 Kategori: {category}")
        print(f"      🔑 ID: {book_id}")

    # Step 4: Get details of first book
    if data:
        first_book_id = data[0].get("book_id")
        if first_book_id:
            print(f"\n4. Detail buku pertama (ID: {first_book_id})...")
            details = await get_book_details(book_id=int(first_book_id))
            print(f"   Nama: {details.get('local_book_name')}")
            print(f"   PDF: {details.get('local_pdf_links', 'Tidak ada')}")

    print("\n" + "=" * 60)
    print("✅ Test completed!")


if __name__ == "__main__":
    asyncio.run(test_simple_islamic())
