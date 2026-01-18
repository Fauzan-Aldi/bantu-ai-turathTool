import asyncio
import httpx
import json

# --- AREA EKSPERIMEN (Ganti nilai di sini berdasarkan temuan Inspect Element) ---

# 1. Cek URL di Network Tab: Apakah masih ini?
TARGET_URL = "https://api.turath.io/search"

# 2. Cek Headers di Network Tab:
# Salin 'User-Agent' dari browser antum persis ke sini
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://turath.io/",
    "Origin": "https://turath.io"
}

# 3. Cek Parameter (Payload):
# Apakah mereka pakai 'q', 'query', atau lainnya?
PARAMS = {
    "q": "فقه",      # Kata kunci
    "ver": 3,        # Versi API (mungkin sudah v4 atau v5?)
    "limit": 10
}

# --------------------------------------------------------------------------------

async def debug_api():
    print(f"🕵️‍♂️  Memulai Misi Reverse Engineering ke: {TARGET_URL}")
    print(f"📋  Menggunakan Headers (Penyamaran):\n{json.dumps(HEADERS, indent=2)}")
    
    async with httpx.AsyncClient() as client:
        try:
            print("\n🚀  Mengirim Request...")
            response = await client.get(TARGET_URL, headers=HEADERS, params=PARAMS, timeout=10.0)
            
            print(f"📡  Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('data', [])
                count = len(results)
                
                print(f"✅  BERHASIL TEMBUS! Ditemukan {count} hasil.")
                if count > 0:
                    print("   Contoh hasil pertama:")
                    print(f"   - Judul: {results[0].get('book_name')}")
                    print(f"   - Teks: {results[0].get('text', '')[:50]}...")
                else:
                    print("⚠️  Status 200 OK, tapi data kosong (Mungkin parameter salah?)")
                    print(f"   Respon Mentah: {data}")
            elif response.status_code == 403:
                print("⛔  403 FORBIDDEN: Server tahu kita robot. Perlu update User-Agent atau Cookie.")
            elif response.status_code == 401:
                print("🔒  401 UNAUTHORIZED: Butuh Token/API Key di Header.")
            else:
                print(f"❌  Gagal dengan status aneh. Respon: {response.text[:200]}")

        except Exception as e:
            print(f"💥  Error Teknis: {e}")

if __name__ == "__main__":
    asyncio.run(debug_api())
