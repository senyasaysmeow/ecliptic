"""Simple Streamlit frontend for Ecliptic backend."""

from __future__ import annotations

from urllib.parse import urljoin

import requests
import streamlit as st


DEFAULT_BACKEND_URL = "http://127.0.0.1:8000"


def build_api_url(base_url: str, path: str) -> str:
    """Build full API URL from base URL and path."""
    return urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))


def api_get(base_url: str, path: str, params: dict | None = None) -> requests.Response:
    """Run GET request against backend."""
    return requests.get(build_api_url(base_url, path), params=params, timeout=30)


def api_post_upload(base_url: str, uploaded_files: list) -> requests.Response:
    """Upload one or more images to backend."""
    files = []
    for f in uploaded_files:
        files.append(
            ("files", (f.name, f.getvalue(), f.type or "application/octet-stream"))
        )
    return requests.post(
        build_api_url(base_url, "/api/upload"), files=files, timeout=120
    )


def show_photos(base_url: str, photos: list[dict], columns: int = 3) -> None:
    """Render photos in simple responsive grid."""
    if not photos:
        st.info("No photos found.")
        return

    cols = st.columns(columns)
    for i, photo in enumerate(photos):
        with cols[i % columns]:
            image_url = build_api_url(base_url, photo.get("filepath", ""))
            caption = photo.get("filename") or photo.get("id", "photo")
            score = photo.get("score")
            if score is not None:
                caption = f"{caption} ({score:.2f})"
            st.image(image_url, caption=caption, use_container_width=True)


def main() -> None:
    st.set_page_config(page_title="Ecliptic Streamlit", layout="wide")
    st.title("Ecliptic - Streamlit")

    backend_url = st.sidebar.text_input("Backend URL", value=DEFAULT_BACKEND_URL)

    st.sidebar.subheader("Health")
    try:
        health_resp = api_get(backend_url, "/health")
        if health_resp.ok:
            health = health_resp.json()
            st.sidebar.success("Connected")
            st.sidebar.write(f"Photos: {health.get('photos_count', 0)}")
            st.sidebar.write(f"Embeddings: {health.get('embeddings_count', 0)}")
        else:
            st.sidebar.error(f"Health check failed: {health_resp.status_code}")
    except requests.RequestException as exc:
        st.sidebar.error(f"Backend unreachable: {exc}")

    st.subheader("Upload")
    uploaded = st.file_uploader(
        "Select image files",
        type=["jpg", "jpeg", "png", "webp", "gif", "bmp", "tiff"],
        accept_multiple_files=True,
    )
    if st.button("Upload", type="primary"):
        if not uploaded:
            st.warning("Pick at least one file.")
        else:
            try:
                with st.spinner("Uploading..."):
                    upload_resp = api_post_upload(backend_url, uploaded)
                if upload_resp.ok:
                    data = upload_resp.json()
                    st.success(data.get("message", "Upload complete"))
                else:
                    detail = upload_resp.text
                    try:
                        detail = upload_resp.json().get("detail", detail)
                    except ValueError:
                        pass
                    st.error(f"Upload failed: {detail}")
            except requests.RequestException as exc:
                st.error(f"Upload error: {exc}")

    st.subheader("Search")
    query = st.text_input("Semantic query", placeholder="sunset on beach")
    search_col1, search_col2 = st.columns([1, 1])
    with search_col1:
        do_search = st.button("Search")
    with search_col2:
        show_all = st.button("Show all")

    photos: list[dict] = []
    if do_search and query.strip():
        try:
            with st.spinner("Searching..."):
                search_resp = api_get(
                    backend_url, "/api/search", params={"q": query.strip(), "limit": 50}
                )
            if search_resp.ok:
                payload = search_resp.json()
                photos = payload.get("results", [])
                st.caption(f"Results: {payload.get('count', len(photos))}")
            else:
                st.error(f"Search failed: {search_resp.text}")
        except requests.RequestException as exc:
            st.error(f"Search error: {exc}")
    else:
        if show_all or not query.strip() or not do_search:
            try:
                photos_resp = api_get(
                    backend_url, "/api/photos", params={"limit": 120, "offset": 0}
                )
                if photos_resp.ok:
                    photos = photos_resp.json()
                    st.caption(f"Photos: {len(photos)}")
                else:
                    st.error(f"Failed to fetch photos: {photos_resp.text}")
            except requests.RequestException as exc:
                st.error(f"Fetch error: {exc}")

    show_photos(backend_url, photos, columns=3)


if __name__ == "__main__":
    main()
