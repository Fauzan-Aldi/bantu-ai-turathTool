import asyncio
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.turath_skill.scripts.turath_tools import search_library, list_all_categories

async def simulation_sharia_student():
    print("🎓 Simulasi Riset Mahasiswa Syariah: Topik Jual Beli (Al-Bay')\n")

    # 1. Cek Kategori Fiqh dulu (Local DB)
    print("1️⃣  Mengecek Kategori Kitab yang tersedia...")
    cats = await list_all_categories()
    fiqh_cats = [c for c in cats.get('categories', []) if 'فقه' in c['name']]
    print(f"   Ditemukan {len(fiqh_cats)} kategori Fiqh. Contoh: {[c['name'] for c in fiqh_cats[:3]]}\n")

    # 2. Cari Referensi Spesifik: 'فقه' (Fiqh)
    keyword = "فقه" 
    print(f"2️⃣  Mencari referensi untuk: '{keyword}'...")
    
    try:
        # Precision 0 (luas)
        results = await search_library(query=keyword, precision=0)
        data = results.get('data', [])
        
        print(f"   📊 Hasil Ditemukan: {len(data)} referensi.")
        
        if data:
            print("\n   📚 **Rekomendasi Kitab untuk Bahan Riset:**")
            for i, item in enumerate(data[:5]): # Ambil 5 teratas
                book_name = item.get('local_book_name') or item.get('book_name') or "Judul tidak diketahui"
                author = item.get('local_author_name') or item.get('author_name') or "Penulis tidak diketahui"
                
                # Coba ambil snippet teks jika ada
                snippet = item.get('text', '')[:100] + "..." if item.get('text') else "Teks tidak tersedia di preview."
                
                print(f"   {i+1}. 📖 {book_name}")
                print(f"      ✍️  Penulis: {author}")
                print(f"      📄  Cuplikan: {snippet}")
                print(f"      🔗  Ref: {item.get('reference_info')}")
                print("-" * 40)
        else:
            print("   ⚠️ Masih 0 hasil. Mungkin server Turath sedang maintenance atau keyword terlalu umum.")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(simulation_sharia_student())
