import asyncio
import httpx
import json
import sqlite3
import os
from typing import Optional, List, Dict, Any, Tuple

# Configuration
TURATH_API_BASE_URL = "https://api.turath.io"
# Calculate project root relative to this file: src/turath_skill/scripts/turath_tools.py -> ../../../
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
DB_PATH = os.path.join(PROJECT_ROOT, "data", "turath_metadata.db")

# Functional Helpers

def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Creates and returns a database connection."""
    if not os.path.exists(db_path):
         raise FileNotFoundError(f"Database file not found at: {db_path}")
    return sqlite3.connect(db_path)

def execute_query(db_path: str, query: str, params: tuple = ()) -> List[Tuple]:
    """
    Executes a pure SQL query and returns results.
    Side-effect: Reads from DB.
    """
    conn = None
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        # We only commit if it's an UPDATE/INSERT/DELETE (basic heuristic)
        if query.strip().upper().startswith(("UPDATE", "INSERT", "DELETE")):
            conn.commit()
        return results
    except sqlite3.Error as e:
        print(f"SQLite Error: {e}")
        print(f"Query: {query} | Params: {params}")
        return []
    finally:
        if conn:
            conn.close()

async def execute_query_async(query: str, params: tuple = ()) -> List[Tuple]:
    """Async wrapper for DB execution."""
    return await asyncio.to_thread(execute_query, DB_PATH, query, params)

def normalize_arabic_search_term(search_term: str) -> List[str]:
    """
    Pure function: Transforms a search term into multiple Arabic variants.
    """
    if not search_term:
        return []
        
    search_patterns = [f"%{search_term}%"]
    words = search_term.strip().split()
    
    # Word variants
    search_patterns.extend([f"%{word}%" for word in words if len(word) >= 2])

    # Definite article 'Al' variants
    if not search_term.startswith("ال"):
        search_patterns.append(f"%ال{search_term}%")
        search_patterns.extend([f"%ال{word}%" for word in words if len(word) >= 2 and not word.startswith("ال")])

    return search_patterns

# Headers for bypassing bot detection
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://turath.io/",
    "Origin": "https://turath.io"
}

# Core Domain Functions

async def get_filter_ids(category_name: Optional[str] = None, author_name: Optional[str] = None) -> Dict[str, Any]:
    """
    Finds category and/or author IDs from local DB.
    """
    results = {"category_ids": None, "author_ids": None}
    
    async def find_ids(name: str, table: str) -> Tuple[Optional[str], List[str]]:
        if not name:
            return None, []
        
        patterns = normalize_arabic_search_term(name)
        found_rows = []
        seen_ids = set()

        for pattern in patterns:
            rows = await execute_query_async(f"SELECT id, name FROM {table} WHERE name LIKE ?", (pattern,))
            for r in rows:
                if r[0] not in seen_ids:
                    found_rows.append(r)
                    seen_ids.add(r[0])
        
        if not found_rows:
            return None, []
            
        ids_str = ",".join(str(r[0]) for r in found_rows)
        names = [r[1] for r in found_rows]
        return ids_str, names

    if category_name:
        results["category_ids"], _ = await find_ids(category_name, "cats")
        
    if author_name:
        results["author_ids"], _ = await find_ids(author_name, "authors")

    if not results["category_ids"] and not results["author_ids"]:
        return {"message": "Tidak ada ID yang ditemukan untuk nama kategori atau penulis yang diberikan."}

    return results

async def get_book_details(book_id: int, include: Optional[str] = None, ver: int = 3) -> Dict[str, Any]:
    """Fetches book details from API and enriches with local DB data."""
    params = {"id": book_id, "ver": ver}
    if include:
        params["include"] = include

    async with httpx.AsyncClient(base_url=TURATH_API_BASE_URL) as client:
        try:
            response = await client.get("/book", params=params, headers=DEFAULT_HEADERS)
            response.raise_for_status()
            api_result = response.json()
        except Exception as e:
            api_result = {"error": str(e)}

    # Local Enrichment (Side Effect: May update PDF links in DB)
    if "error" not in api_result:
        # Update PDF links logic
        meta = api_result.get("meta")
        if isinstance(meta, dict):
            pdf_links = meta.get("pdf_links")
            if isinstance(pdf_links, dict) and pdf_links.get("files") and pdf_links.get("root"):
                await execute_query_async(
                    "UPDATE books SET pdf_links = ?, has_pdf = 1 WHERE id = ?", 
                    (json.dumps(pdf_links), book_id)
                )
            else:
                await execute_query_async(
                    "UPDATE books SET pdf_links = NULL, has_pdf = 0 WHERE id = ?", 
                    (book_id,)
                )

        # Fetch local data
        rows = await execute_query_async(
            "SELECT name, author_id, cat_id, pdf_links, info_long, printed, size FROM books WHERE id = ?", 
            (book_id,)
        )
        
        if rows:
            row = rows[0]
            api_result.update({
                "local_book_name": row[0],
                "local_pdf_links": row[3],
                "local_info_long": row[4],
                "local_printed": row[5],
                "local_size_mb": row[6]
            })
            
            # Fetch Author & Category info
            if row[1]: # author_id
                auth_rows = await execute_query_async("SELECT name, death FROM authors WHERE id = ?", (row[1],))
                if auth_rows:
                    api_result["local_author_name"] = auth_rows[0][0]
                    api_result["local_author_death"] = auth_rows[0][1]
            
            if row[2]: # cat_id
                cat_rows = await execute_query_async("SELECT name FROM cats WHERE id = ?", (row[2],))
                if cat_rows:
                    api_result["local_category_name"] = cat_rows[0][0]

    return api_result

async def get_page_content(book_id: int, pg: int, ver: int = 3) -> Dict[str, Any]:
    """Fetches text content of a page."""
    params = {"book_id": book_id, "pg": pg, "ver": ver}
    async with httpx.AsyncClient(base_url=TURATH_API_BASE_URL) as client:
        try:
            response = await client.get("/page", params=params, headers=DEFAULT_HEADERS)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}

async def search_library(
    q: str,
    ver: int = 3,
    page: Optional[int] = None,
    book: Optional[str] = None,
    author: Optional[str] = None,
    cat: Optional[str] = None,
    printed: Optional[str] = None,
    type: Optional[str] = None,
    death: Optional[str] = None,
    non_author: int = 1,
    sort: str = "default",
    precision: int = 0, # Changed from 2 to 0 for broader results
    stem: int = 1,
) -> Dict[str, Any]:
    """Searches the library and enriches results."""
    params = {
        "q": q, 
        "ver": ver,
    }
    
    # Optional filters - only add if not None
    if non_author is not None: params["non_author"] = non_author
    if precision is not None: params["precision"] = precision
    if sort and sort != "default": params["sort"] = sort
    if stem is not None: params["stem"] = stem
    if page is not None: params["page"] = page
    if book is not None: params["book"] = book
    if author is not None: params["author"] = author
    if cat is not None: params["cat"] = cat
    if printed is not None: params["printed"] = printed
    if type is not None: params["type"] = type
    if death is not None: params["death"] = death

    async with httpx.AsyncClient(base_url=TURATH_API_BASE_URL) as client:
        try:
            # print(f"DEBUG: Calling {TURATH_API_BASE_URL}/search with params: {params}") # Reduced verbosity
            response = await client.get("/search", params=params, headers=DEFAULT_HEADERS)
            response.raise_for_status()
            result_json = response.json()
        except Exception as e:
            return {"error": str(e)}

    # Enrichment
    if "data" in result_json and isinstance(result_json["data"], list):
        for item in result_json["data"]:
             await _enrich_item(item)
             
    return result_json

async def _enrich_item(item: Dict[str, Any]):
    """Mutates item with local DB info."""
    book_id = item.get("book_id")
    if not book_id:
        return

    rows = await execute_query_async(
        """
        SELECT b.name, a.name, c.name, b.pdf_links, b.info_long
        FROM books b
        LEFT JOIN authors a ON b.author_id = a.id
        LEFT JOIN cats c ON b.cat_id = c.id
        WHERE b.id = ?
        """,
        (book_id,)
    )
    
    local_data = {}
    if rows:
        r = rows[0]
        local_data = {
            "local_book_name": r[0],
            "local_author_name": r[1],
            "local_cat_name": r[2],
            "local_pdf_links": r[3],
            "local_info_long": r[4]
        }
        item.update(local_data)
    
    # Generate Reference Info String
    meta = {}
    if item.get("meta"):
        try:
            meta = json.loads(item["meta"])
        except:
            pass

    parts = []
    
    # Book Name
    b_name = local_data.get("local_book_name") or meta.get("book_name")
    if b_name: parts.append(f"Kitab: {b_name}")
    
    # Author
    a_name = local_data.get("local_author_name") or meta.get("author_name")
    if a_name: parts.append(f"Penulis: {a_name}")

    # Cat
    if local_data.get("local_cat_name"): parts.append(f"Kategori: {local_data['local_cat_name']}")

    # Vol/Page
    if meta.get("vol"): parts.append(f"Jilid: {meta['vol']}")
    if meta.get("page"): parts.append(f"Halaman: {meta['page']}")
    
    # Link
    page_id = meta.get("page_id")
    url = f"https://shamela.ws/book/{book_id}"
    if page_id: url += f"/{page_id}"
    parts.append(f"Link: {url}")
    
    item["reference_info"] = "Sumber: " + ", ".join(parts)

async def get_author_bio(author_id: int, ver: int = 3) -> Dict[str, Any]:
    """Fetches author bio from API + DB."""
    params = {"id": author_id, "ver": ver}
    
    async with httpx.AsyncClient(base_url=TURATH_API_BASE_URL) as client:
        try:
            response = await client.get("/author", params=params, headers=DEFAULT_HEADERS)
            response.raise_for_status()
            api_result = response.json()
        except Exception as e:
            api_result = {"error": str(e)}

    if "error" not in api_result:
        rows = await execute_query_async(
            "SELECT name, death, death_inexact_label FROM authors WHERE id = ?",
            (author_id,)
        )
        if rows:
            api_result.update({
                "local_author_name": rows[0][0],
                "local_author_death": rows[0][1],
                "local_author_death_label": rows[0][2]
            })

    return api_result

async def list_all_categories() -> Dict[str, List[Dict[str, Any]]]:
    """Lists all categories."""
    rows = await execute_query_async("SELECT id, name FROM cats ORDER BY name ASC")
    return {"categories": [{"id": r[0], "name": r[1]} for r in rows]}

async def list_all_authors() -> Dict[str, List[Dict[str, Any]]]:
    """Lists all authors."""
    rows = await execute_query_async("SELECT id, name, death, death_inexact_label FROM authors ORDER BY name ASC")
    return {"authors": [
        {"id": r[0], "name": r[1], "death": r[2], "death_inexact_label": r[3]} 
        for r in rows
    ]}
