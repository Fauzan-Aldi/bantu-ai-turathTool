"""Turath SDK - Python implementation following ragaeeb/turath-sdk patterns."""

import asyncio
import json
import sqlite3
import os
import ssl
import urllib.request
import urllib.parse
import urllib.error
from typing import Optional, List, Dict, Any, Tuple, TypedDict
from enum import Enum

API_BASE_URL = "https://api.turath.io"
FILES_BASE_URL = "https://files.turath.io/books"
API_VERSION = 3

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
DB_PATH = os.path.join(PROJECT_ROOT, "data", "turath_metadata.db")

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
    "Referer": "https://turath.io/",
    "Origin": "https://turath.io"
}


class SortField(str, Enum):
    PAGE_ID = "page_id"
    DEATH = "death"
    DEFAULT = "default"


class PageMetadata(TypedDict, total=False):
    author_name: str
    book_name: str
    headings: List[str]
    page: int
    page_id: int
    vol: str


class SearchResult(TypedDict, total=False):
    author_id: int
    book_id: int
    cat_id: int
    meta: PageMetadata
    snip: str
    text: str
    local_book_name: Optional[str]
    local_author_name: Optional[str]
    local_cat_name: Optional[str]
    local_pdf_links: Optional[str]
    reference_info: Optional[str]


class SearchResults(TypedDict):
    count: int
    data: List[SearchResult]


class BookHeading(TypedDict):
    level: int
    page: int
    title: str


class TurathError(Exception):
    def __init__(self, message: str, status: Optional[int] = None, url: Optional[str] = None):
        super().__init__(message)
        self.status = status
        self.url = url


_SSL_CONTEXT = ssl.create_default_context()


def _fetch_json_sync(url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    if params:
        full_url = f"{url}?{urllib.parse.urlencode(params)}"
    else:
        full_url = url

    request = urllib.request.Request(full_url, headers=DEFAULT_HEADERS)

    try:
        with urllib.request.urlopen(request, timeout=30, context=_SSL_CONTEXT) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        raise TurathError(f"Request failed: {e.code}", status=e.code, url=full_url)
    except urllib.error.URLError as e:
        raise TurathError(f"Network error: {e.reason}", url=full_url)


async def _fetch_json(url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    return await asyncio.to_thread(_fetch_json_sync, url, params)


async def _get_api_json(path: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    return await _fetch_json(f"{API_BASE_URL}{path}", params)


async def _get_file_json(path: str) -> Dict[str, Any]:
    return await _fetch_json(f"{FILES_BASE_URL}{path}")


def _parse_meta(meta_str: Optional[str]) -> PageMetadata:
    if not meta_str:
        return {}
    try:
        parsed = json.loads(meta_str)
        if "headings" not in parsed:
            parsed["headings"] = []
        return parsed
    except (json.JSONDecodeError, TypeError):
        return {}


def get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found: {db_path}")
    return sqlite3.connect(db_path)


def execute_query(db_path: str, query: str, params: tuple = ()) -> List[Tuple]:
    conn = None
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        if query.strip().upper().startswith(("UPDATE", "INSERT", "DELETE")):
            conn.commit()
        return results
    except sqlite3.Error:
        return []
    finally:
        if conn:
            conn.close()


async def execute_query_async(query: str, params: tuple = ()) -> List[Tuple]:
    return await asyncio.to_thread(execute_query, DB_PATH, query, params)


def normalize_arabic_search_term(search_term: str) -> List[str]:
    if not search_term:
        return []

    patterns = [f"%{search_term}%"]
    words = search_term.strip().split()
    patterns.extend([f"%{w}%" for w in words if len(w) >= 2])

    if not search_term.startswith("ال"):
        patterns.append(f"%ال{search_term}%")
        patterns.extend([f"%ال{w}%" for w in words if len(w) >= 2 and not w.startswith("ال")])

    return patterns


async def get_author(author_id: int) -> Dict[str, Any]:
    """Fetch author information by ID."""
    params = {"id": author_id, "ver": API_VERSION}
    result = await _get_api_json("/author", params)

    if not result.get("info"):
        raise TurathError(f"Author {author_id} not found")

    rows = await execute_query_async(
        "SELECT name, death, death_inexact_label FROM authors WHERE id = ?",
        (author_id,)
    )
    if rows:
        result["local_name"] = rows[0][0]
        result["local_death"] = rows[0][1]
        result["local_death_label"] = rows[0][2]

    return result


async def get_book_file(book_id: int) -> Dict[str, Any]:
    """Fetch full book JSON file from CDN."""
    try:
        return await _get_file_json(f"/{book_id}.json")
    except TurathError as e:
        if e.status == 404:
            raise TurathError(f"Book {book_id} not found")
        raise


async def get_book_info(book_id: int, include: str = "indexes") -> Dict[str, Any]:
    """Fetch book metadata and indexes."""
    params = {"id": book_id, "include": include, "ver": API_VERSION}
    result = await _get_api_json("/book", params)

    rows = await execute_query_async(
        """SELECT b.name, a.name, c.name, b.pdf_links, b.info_long, a.death
           FROM books b
           LEFT JOIN authors a ON b.author_id = a.id
           LEFT JOIN cats c ON b.cat_id = c.id
           WHERE b.id = ?""",
        (book_id,)
    )

    if rows:
        r = rows[0]
        result["local_book_name"] = r[0]
        result["local_author_name"] = r[1]
        result["local_category_name"] = r[2]
        result["local_pdf_links"] = r[3]
        result["local_info_long"] = r[4]
        result["local_author_death"] = r[5]

    return result


async def get_page(book_id: int, page_number: int) -> Dict[str, Any]:
    """Fetch specific page from a book."""
    params = {"book_id": book_id, "pg": page_number, "ver": API_VERSION}
    result = await _get_api_json("/page", params)

    if not result.get("meta") and not result.get("text"):
        raise TurathError(f"Book {book_id}, page {page_number} not found")

    return {"meta": _parse_meta(result.get("meta")), "text": result.get("text", "")}


async def search(
    query: str,
    *,
    author: Optional[int] = None,
    book: Optional[int] = None,
    category: Optional[int] = None,
    page: Optional[int] = None,
    precision: Optional[int] = None,
    sort_field: Optional[SortField] = None,
) -> SearchResults:
    """Search the library with optional filters."""
    params: Dict[str, Any] = {"q": query, "ver": API_VERSION}

    if author is not None:
        params["author"] = author
    if book is not None:
        params["book"] = book
    if category is not None:
        params["cat_id"] = category
    if page is not None:
        params["page"] = page
    if precision is not None:
        params["precision"] = precision
    if sort_field and sort_field != SortField.DEFAULT:
        params["sort"] = sort_field.value

    result = await _get_api_json("/search", params)

    enriched_data = []
    for item in result.get("data", []):
        enriched = {**item, "meta": _parse_meta(item.get("meta"))}
        await _enrich_search_result(enriched)
        enriched_data.append(enriched)

    return {"count": result.get("count", 0), "data": enriched_data}


async def _enrich_search_result(item: Dict[str, Any]) -> None:
    book_id = item.get("book_id")
    if not book_id:
        return

    rows = await execute_query_async(
        """SELECT b.name, a.name, c.name, b.pdf_links
           FROM books b
           LEFT JOIN authors a ON b.author_id = a.id
           LEFT JOIN cats c ON b.cat_id = c.id
           WHERE b.id = ?""",
        (book_id,)
    )

    if rows:
        r = rows[0]
        item["local_book_name"] = r[0]
        item["local_author_name"] = r[1]
        item["local_cat_name"] = r[2]
        item["local_pdf_links"] = r[3]

    meta = item.get("meta", {})
    parts = []

    book_name = item.get("local_book_name") or meta.get("book_name")
    if book_name:
        parts.append(f"Kitab: {book_name}")

    author_name = item.get("local_author_name") or meta.get("author_name")
    if author_name:
        parts.append(f"Penulis: {author_name}")

    if item.get("local_cat_name"):
        parts.append(f"Kategori: {item['local_cat_name']}")

    if meta.get("vol"):
        parts.append(f"Jilid: {meta['vol']}")
    if meta.get("page"):
        parts.append(f"Halaman: {meta['page']}")

    page_id = meta.get("page_id")
    url = f"https://shamela.ws/book/{book_id}"
    if page_id:
        url += f"/{page_id}"
    parts.append(f"Link: {url}")

    item["reference_info"] = "Sumber: " + ", ".join(parts)


async def get_filter_ids(
    category_name: Optional[str] = None,
    author_name: Optional[str] = None
) -> Dict[str, Any]:
    """Find category/author IDs by Arabic name."""
    results: Dict[str, Any] = {"category_ids": None, "author_ids": None}

    async def find_ids(name: str, table: str) -> Optional[str]:
        if not name:
            return None

        patterns = normalize_arabic_search_term(name)
        seen_ids = set()

        for pattern in patterns:
            rows = await execute_query_async(
                f"SELECT id FROM {table} WHERE name LIKE ?", (pattern,)
            )
            for r in rows:
                seen_ids.add(r[0])

        return ",".join(str(i) for i in seen_ids) if seen_ids else None

    if category_name:
        results["category_ids"] = await find_ids(category_name, "cats")

    if author_name:
        results["author_ids"] = await find_ids(author_name, "authors")

    if not results["category_ids"] and not results["author_ids"]:
        return {"message": "No IDs found for the given names."}

    return results


async def list_all_categories() -> Dict[str, List[Dict[str, Any]]]:
    """List all available categories from local DB."""
    rows = await execute_query_async("SELECT id, name FROM cats ORDER BY name ASC")
    return {"categories": [{"id": r[0], "name": r[1]} for r in rows]}


async def list_all_authors() -> Dict[str, List[Dict[str, Any]]]:
    """List all available authors from local DB."""
    rows = await execute_query_async(
        "SELECT id, name, death, death_inexact_label FROM authors ORDER BY name ASC"
    )
    return {"authors": [
        {"id": r[0], "name": r[1], "death": r[2], "death_label": r[3]}
        for r in rows
    ]}


# Backward compatibility
get_author_bio = get_author
get_book_details = get_book_info
get_page_content = get_page
search_library = search
