#!/usr/bin/env python3
"""
📚 Content Generator dari Buku "الأصول من علم الأصول"
    Syaikh Ibn Uthaymeen رحمه الله

Usage:
    python content_generator_ushul.py [nomor_topik]

Contoh:
    python content_generator_ushul.py 3      # Ambil konten Hukum Syariah
    python content_generator_ushul.py 15     # Ambil konten Qiyas
    python content_generator_ushul.py        # Lihat semua topik
"""

import asyncio
import sys
import os
import re

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.turath_skill.scripts.turath_tools import get_page_content

BOOK_ID = 9942  # الأصول من علم الأصول

TOPICS = [
    {'id': 1, 'topic': 'مقدمة المؤلف', 'pages': [1], 'indo': 'Muqaddimah Penulis'},
    {'id': 2, 'topic': 'أصول الفقه - تعريفه', 'pages': [2,3,4], 'indo': 'Definisi Ushul Fiqh'},
    {'id': 3, 'topic': 'الأحكام الشرعية', 'pages': [5,6,7,8,9], 'indo': 'Hukum Syariah (Taklifi & Wadhi)'},
    {'id': 4, 'topic': 'العلم', 'pages': [10,11], 'indo': 'Ilmu & Pembagiannya'},
    {'id': 5, 'topic': 'الكلام - الحقيقة والمجاز', 'pages': [12,13,14,15,16,17], 'indo': 'Kalam, Hakikat & Majaz'},
    {'id': 6, 'topic': 'الأمر', 'pages': [18,19,20,21,22], 'indo': 'Perintah (Al-Amr)'},
    {'id': 7, 'topic': 'النهي', 'pages': [23,24,25,26,27,28], 'indo': 'Larangan (An-Nahy)'},
    {'id': 8, 'topic': 'العام والخاص', 'pages': [29,30,31,32,33,34,35,36,37,38], 'indo': "Umum & Khusus ('Am & Khas)"},
    {'id': 9, 'topic': 'المطلق والمقيد', 'pages': [39,40], 'indo': 'Mutlaq & Muqayyad'},
    {'id': 10, 'topic': 'المجمل والمبين', 'pages': [41,42,43], 'indo': 'Mujmal & Mubayyan'},
    {'id': 11, 'topic': 'الظاهر والمؤول', 'pages': [44,45], 'indo': 'Zhahir & Muawwal'},
    {'id': 12, 'topic': 'النسخ', 'pages': [46,47,48,49,50,51], 'indo': 'Nasakh (Penghapusan Hukum)'},
    {'id': 13, 'topic': 'الأخبار', 'pages': [52,53,54,55,56,57,58], 'indo': 'Khabar & Hadits'},
    {'id': 14, 'topic': 'الإجماع', 'pages': [59,60,61,62], 'indo': 'Ijma (Konsensus Ulama)'},
    {'id': 15, 'topic': 'القياس', 'pages': [63,64,65,66,67,68,69], 'indo': 'Qiyas (Analogi)'},
    {'id': 16, 'topic': 'التعارض', 'pages': [70,71,72,73,74,75,76,77], 'indo': "Ta'arudh (Kontradiksi Dalil)"},
    {'id': 17, 'topic': 'المفتي والمستفتي', 'pages': [78,79], 'indo': 'Mufti & Mustafti'},
]

def clean_text(text: str) -> str:
    """Bersihkan HTML tags dan format text."""
    # Remove HTML span tags but keep content
    text = re.sub(r'<span[^>]*>', '\n📌 ', text)
    text = re.sub(r'</span>', '\n', text)
    # Remove other HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Clean up multiple newlines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def show_all_topics():
    """Tampilkan semua topik yang tersedia."""
    print('📚 DAFTAR TOPIK: الأصول من علم الأصول')
    print('   Syaikh Ibn Uthaymeen رحمه الله')
    print('=' * 60)
    print()

    for t in TOPICS:
        print(f'{t["id"]:2}. 📌 {t["topic"]}')
        print(f'     📝 {t["indo"]}')
        print(f'     📄 {len(t["pages"])} halaman')
        print()

    print('=' * 60)
    print('💡 Gunakan: python content_generator_ushul.py [nomor]')
    print('   Contoh: python content_generator_ushul.py 3')

async def fetch_topic_content(topic_id: int):
    """Ambil konten dari topik tertentu."""
    topic = next((t for t in TOPICS if t['id'] == topic_id), None)

    if not topic:
        print(f'❌ Topik {topic_id} tidak ditemukan!')
        print('   Gunakan nomor 1-17')
        return

    print(f'📖 MENGAMBIL KONTEN: {topic["topic"]}')
    print(f'   {topic["indo"]}')
    print(f'   Halaman: {topic["pages"]}')
    print('=' * 70)
    print()

    full_content = []

    for pg in topic['pages']:
        print(f'⏳ Mengambil halaman {pg}...')
        content = await get_page_content(book_id=BOOK_ID, pg=pg)
        text = content.get('text', '')

        if text:
            cleaned = clean_text(text)
            full_content.append(f'\n--- Halaman {pg} ---\n{cleaned}')

    print()
    print('📄 KONTEN LENGKAP:')
    print('=' * 70)

    for content in full_content:
        print(content)

    print()
    print('=' * 70)
    print(f'✅ Selesai! Total {len(topic["pages"])} halaman')
    print()
    print('💡 IDE KONTEN:')
    print(f'   - Video: "Memahami {topic["indo"]} dalam Ushul Fiqh"')
    print(f'   - Carousel: "{topic["indo"]} - Ringkasan Penting"')
    print(f'   - Thread: "🧵 Apa itu {topic["indo"]}? Penjelasan Lengkap"')

async def main():
    if len(sys.argv) < 2:
        show_all_topics()
    else:
        try:
            topic_id = int(sys.argv[1])
            await fetch_topic_content(topic_id)
        except ValueError:
            print('❌ Masukkan nomor topik (1-17)')
            show_all_topics()

if __name__ == "__main__":
    asyncio.run(main())
