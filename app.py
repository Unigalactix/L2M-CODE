import streamlit as st
from l2m_utils import (
    validate_api_key,
    estimate_cost_and_confidence,
    fetch_repo_zip,
    detect_languages_in_zip,
    modernize_code_in_zip,
)
import io
import zipfile

st.set_page_config(page_title="Legacy Code Modernization", layout="wide")

st.title("Legacy Code Modernization")

with st.expander("1. API Key Configuration & Cost Estimation", expanded=True):
    st.write("Enter your API key to enable model-based modernization (supports OpenAI, Gemini, Claude, etc.).")
    api_key = st.text_input("API Key", type="password")
    model_choice = st.selectbox("Model", ["openai", "gemini", "claude", "mock"], index=3)
    if st.button("Verify & Estimate"):
        ok, msg = validate_api_key(api_key, model_choice)
        if not ok:
            st.error(msg)
        else:
            st.success("API key verified (mock).")
            est = estimate_cost_and_confidence(model_choice)
            st.json(est)

st.write("---")

with st.expander("2. Source Code Input & Analysis", expanded=True):
    st.write("Provide a URL to a public GitHub repository or upload a ZIP file containing your legacy code.")
    repo_url = st.text_input("Repository URL (optional)")
    upload = st.file_uploader("Or upload ZIP", type=["zip"])

    if st.button("Analyze"):
        if not repo_url and not upload:
            st.error("Provide a repository URL or upload a ZIP file.")
        else:
            zip_bytes = None
            if repo_url:
                st.info("Fetching repository ZIP...")
                try:
                    zip_bytes = fetch_repo_zip(repo_url)
                except Exception as e:
                    st.error(f"Failed to fetch repo: {e}")
                    zip_bytes = None
            if upload and zip_bytes is None:
                zip_bytes = upload.read()

            if zip_bytes:
                langs = detect_languages_in_zip(io.BytesIO(zip_bytes))
                st.write("Detected languages:", ", ".join(langs) if langs else "Unknown")
                est = estimate_cost_and_confidence(model_choice, repo_size_bytes=len(zip_bytes))
                st.json(est)
                st.session_state["zip_bytes"] = zip_bytes

st.write("---")

with st.expander("3. Modernization Output & Review", expanded=True):
    st.write("Click Modernize to run a safe, local modernization pass (demo). This does not call external LLMs in the demo mode.")
    if st.button("Modernize"):
        if "zip_bytes" not in st.session_state:
            st.error("Analyze a repo first (use Analyze to load a ZIP or repo).")
        else:
            st.info("Running modernization (demo: lib2to3 for Python files)...")
            out_zip = modernize_code_in_zip(io.BytesIO(st.session_state["zip_bytes"]))
            st.session_state["out_zip"] = out_zip.getvalue()
            with zipfile.ZipFile(io.BytesIO(st.session_state["out_zip"])) as z:
                files = z.namelist()
            st.write(f"Modernization produced {len(files)} files")
            st.download_button("Download Modernized ZIP", data=st.session_state["out_zip"], file_name="modernized.zip")
            st.write("Preview of files:")
            with zipfile.ZipFile(io.BytesIO(st.session_state["out_zip"])) as z:
                for name in z.namelist()[:50]:
                    st.write(name)

st.write("---")

with st.expander("4. Download Final Code", expanded=False):
    if "out_zip" in st.session_state:
        st.download_button("Download Final Code as ZIP", data=st.session_state["out_zip"], file_name="modernized_final.zip")
    else:
        st.write("No modernization output available yet.")
