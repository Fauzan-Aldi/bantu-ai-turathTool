import asyncio
import sqlite3
import os
import sys

# Setup path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.turath_skill.scripts.turath_tools import DB_PATH

async def local_db_mining():
    print("🔥 RENCANA B: Mining Database Lokal (Tanpa Internet)")
    print(f"📂 Lokasi DB: {DB_PATH}\n")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Cari ID Kategori Fiqh (Hanbali - umum di Saudi, Syafi'i, Maliki, Hanafi)
    print("1️⃣  Mencari Kategori Mazhab...")
    cursor.execute("SELECT id, name FROM cats WHERE name LIKE '%الفقه%'" )
    fiqh_cats = cursor.fetchall()
    
    selected_cat_id = None
    print("   Kategori Ditemukan:")
    for cat in fiqh_cats:
        print(f"   - [{cat[0]}] {cat[1]}")
        # Prioritaskan Fiqh Umum atau Hanbali untuk demo
        if 'Hanbali' in cat[1] or 'Hambali' in cat[1] or 'عام' in cat[1]: 
             selected_cat_id = cat[0]
        if not selected_cat_id: selected_cat_id = cat[0] # Fallback
            
    print(f"\n   🎯 Target Riset: Kategori ID {selected_cat_id}")

    # 2. Ambil Kitab-kitab dari kategori tersebut
    if selected_cat_id:
        print(f"2️⃣  Mengambil Kitab-kitab di kategori tersebut...")
        cursor.execute("""
            SELECT b.name, a.name, b.info_long, b.pdf_links 
            FROM books b 
            LEFT JOIN authors a ON b.author_id = a.id 
            WHERE b.cat_id = ? 
            ORDER BY b.name ASC 
            LIMIT 10
        """, (selected_cat_id,))
        
        books = cursor.fetchall()
        
        print(f"\n✅ **PRODUK RISET ANDA (Daftar Pustaka Awal):**")
        for i, book in enumerate(books):
            title = book[0]
            author = book[1] if book[1] else "Penulis Tanpa Nama"
            has_pdf = "✅ Ada PDF" if book[3] else "❌ Tidak ada PDF"
            
            print(f"{i+1}. **{title}**")
            print(f"   ✍️  Oleh: {author}")
            print(f"   📄  Status: {has_pdf}")
            print("-" * 30)
            
    conn.close()

if __name__ == "__main__":
    asyncio.run(local_db_mining())
