from pathlib import Path

content = r'''"""
Scratch project comment helpers for Mistium's Pyodide Python extension.

Project: https://scratch.mit.edu/projects/1451522913/
Creator: DetectiveSheepy

No third-party Python packages are required.
Uses Pyodide's built-in pyodide.http module and the tested public CORS proxy.
"""

import json
import pyodide.http

PROJECT_ID = 1451522913
PROJECT_USER = "DetectiveSheepy"
COMMENTS_PER_PAGE = 40
MAX_COMMENTS = 1000

# Cache the most recently fetched comments in this persistent Python session.
_comments_cache = []
_comments_loaded = False


async def refresh_comments(max_comments=MAX_COMMENTS):
    """Fetch comments newest-first and store them in _comments_cache."""
    global _comments_cache, _comments_loaded

    all_comments = []
    proxy_base = "https://proxy.cors.dev/"
    scratch_url = (
        "https://api.scratch.mit.edu/users/"
        f"{PROJECT_USER}/projects/{PROJECT_ID}/comments"
    )

    for offset in range(0, max_comments, COMMENTS_PER_PAGE):
        page_url = (
            f"{scratch_url}?limit={COMMENTS_PER_PAGE}&offset={offset}"
        )
        response = await pyodide.http.pyfetch(
            proxy_base + page_url
        )

        if response.status != 200:
            raise RuntimeError(
                f"Scratch comments request failed: HTTP {response.status}"
            )

        page = await response.json()

        if not isinstance(page, list):
            raise RuntimeError("Scratch returned an unexpected response")

        if not page:
            break

        all_comments.extend(page)

        if len(page) < COMMENTS_PER_PAGE:
            break

    _comments_cache = all_comments
    _comments_loaded = True
    return len(_comments_cache)


async def _ensure_comments():
    if not _comments_loaded:
        await refresh_comments()


async def most_recent_comment():
    """Return the newest top-level comment's text."""
    await _ensure_comments()
    if not _comments_cache:
        return ""
    return _comments_cache[0].get("content", "")


async def most_recent_comment_author():
    """Return the username of the newest top-level comment."""
    await _ensure_comments()
    if not _comments_cache:
        return ""
    return _comments_cache[0].get("author", {}).get("username", "")


async def user_who_wrote(comment_text):
    """Return the newest matching comment's author, or an empty string."""
    await _ensure_comments()
    target = str(comment_text).strip().casefold()

    if not target:
        return ""

    for comment in _comments_cache:
        content = str(comment.get("content", "")).strip().casefold()
        if content == target:
            return comment.get("author", {}).get("username", "")

    return ""


async def most_recent_comment_by(username):
    """Return the newest comment by username, or an empty string."""
    await _ensure_comments()
    target = str(username).strip().casefold()

    if not target:
        return ""

    for comment in _comments_cache:
        author = comment.get("author", {}).get("username", "")
        if str(author).casefold() == target:
            return comment.get("content", "")

    return ""


async def refresh_and_get_latest():
    """Convenience helper: refresh the cache, then return newest comment."""
    await refresh_comments()
    return await most_recent_comment()


def comments_as_json():
    """Return the current cached comments as JSON text."""
    return json.dumps(_comments_cache, ensure_ascii=False)
'''
path = Path("/mnt/data/scratch_project_comments.py")
path.write_text(content, encoding="utf-8")
print(f"Created {path} ({path.stat().st_size} bytes)")
