import json
import os
from datetime import datetime
from io import BytesIO

import streamlit as st
from openai import OpenAI
from pypdf import PdfReader

APP_TITLE = "Credit Analyst Review Demo"
DATA_DIR = "data"
BOOKS_FILE = os.path.join(DATA_DIR, "books.json")
MODEL_NAME = "gpt-4o-mini"
MAX_BOOK_CHARS = 12000
MAX_REPORT_CHARS = 16000


def ensure_data_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def load_books() -> list[dict]:
    if not os.path.exists(BOOKS_FILE):
        return []
    with open(BOOKS_FILE, "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_books(books: list[dict]) -> None:
    ensure_data_dir()
    with open(BOOKS_FILE, "w", encoding="utf-8") as handle:
        json.dump(books, handle, indent=2, ensure_ascii=True)


def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(file_bytes))
    parts = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        parts.append(page_text)
    return "\n".join(parts).strip()


def get_openai_client(api_key: str) -> OpenAI | None:
    cleaned = api_key.strip()
    if not cleaned:
        return None
    return OpenAI(api_key=cleaned)


def summarize_book(client: OpenAI, title: str, book_text: str) -> str:
    trimmed_text = book_text[:MAX_BOOK_CHARS]
    prompt = (
        "You are summarizing an investing book for a credit analyst.\n"
        f"Book title: {title}\n\n"
        "Provide:\n"
        "1) 5-7 bullet summary of key ideas\n"
        "2) Any credit-relevant frameworks or checklists\n"
        "3) 3 questions a credit analyst should ask after reading\n\n"
        f"Book text (excerpt):\n{trimmed_text}"
    )
    response = client.responses.create(
        model=MODEL_NAME,
        input=prompt,
    )
    return response.output_text.strip()


def build_review_prompt(books: list[dict], report_text: str) -> str:
    book_sections = []
    for book in books:
        book_sections.append(
            f"Title: {book['title']}\nSummary:\n{book['summary']}"
        )
    books_blob = "\n\n".join(book_sections)
    trimmed_report = report_text[:MAX_REPORT_CHARS]

    return (
        "You are a senior credit portfolio manager reviewing a credit analyst's report.\n"
        "Use the guidance from the top investing books provided.\n\n"
        "Top books summaries:\n"
        f"{books_blob}\n\n"
        "Analyst report (excerpt):\n"
        f"{trimmed_report}\n\n"
        "Deliverables:\n"
        "- Overall assessment (short paragraph)\n"
        "- Strengths (bullets)\n"
        "- Gaps / weaknesses (bullets)\n"
        "- Alignment to book principles (bullets)\n"
        "- Follow-up questions for the analyst (bullets)\n"
    )


def review_report(client: OpenAI, books: list[dict], report_text: str) -> str:
    prompt = build_review_prompt(books, report_text)
    response = client.responses.create(
        model=MODEL_NAME,
        input=prompt,
    )
    return response.output_text.strip()


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, layout="wide")
    st.title(APP_TITLE)
    st.write(
        "Upload your top 10 investing books once, then upload a credit analyst report "
        "to generate a review based on those books."
    )

    env_key = os.getenv("OPENAI_API_KEY", "").strip()
    if "api_key" not in st.session_state:
        st.session_state.api_key = env_key

    if not st.session_state.api_key:
        st.info("Enter your OpenAI API key to continue.")
        st.session_state.api_key = st.text_input(
            "OpenAI API key", type="password", placeholder="sk-..."
        ).strip()

    client = get_openai_client(st.session_state.api_key)
    if not client:
        st.warning("API key required to proceed.")
        st.stop()

    ensure_data_dir()
    books = load_books()

    st.subheader("Step 1: Upload top 10 investing books (PDF)")
    if books:
        st.success(f"{len(books)} book summaries loaded.")
        for book in books:
            st.markdown(f"- **{book['title']}** (processed {book['processed_at']})")
        if st.button("Reset books"):
            save_books([])
            st.rerun()
    else:
        uploaded_books = st.file_uploader(
            "Upload 10 PDFs", type=["pdf"], accept_multiple_files=True
        )
        if uploaded_books and st.button("Process books"):
            processed = []
            with st.spinner("Summarizing books..."):
                for uploaded in uploaded_books[:10]:
                    book_text = extract_text_from_pdf(uploaded.getvalue())
                    if not book_text:
                        continue
                    summary = summarize_book(client, uploaded.name, book_text)
                    processed.append(
                        {
                            "title": uploaded.name,
                            "summary": summary,
                            "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        }
                    )
            if processed:
                save_books(processed)
                st.success("Books saved.")
                st.rerun()
            else:
                st.warning("No readable text found in uploaded PDFs.")

    st.divider()

    st.subheader("Step 2: Upload analyst report (PDF)")
    report_file = st.file_uploader("Upload analyst report", type=["pdf"])
    if report_file and books:
        if st.button("Generate review"):
            with st.spinner("Generating review..."):
                report_text = extract_text_from_pdf(report_file.getvalue())
                if not report_text:
                    st.warning("No readable text found in the report.")
                else:
                    review = review_report(client, books, report_text)
                    st.markdown("### Review")
                    st.write(review)
    elif report_file and not books:
        st.info("Please upload and process your top 10 books first.")


if __name__ == "__main__":
    main()
