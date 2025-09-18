import streamlit as st
from l2m_utils import (
    validate_api_key,
    estimate_cost_and_confidence,
    fetch_repo_zip,
    detect_languages_in_zip,
    modernize_code_in_zip,
    llm_analyze_code,
    llm_modernize_code,
    detect_model_from_key,
)
import io
import zipfile

st.set_page_config(page_title="Legacy Code Modernization", layout="wide")

st.title("Legacy Code Modernization")

with st.expander("1. API Key Configuration & Cost Estimation", expanded=True):
    st.write("Enter your API key to enable model-based modernization (supports OpenAI, Gemini, Claude, etc.).")
    api_key = st.text_input("API Key", type="password")
    auto_model = detect_model_from_key(api_key) if api_key else "mock"
    st.write(f"Detected model: {auto_model}")
    if st.button("Verify & Estimate"):
        ok, msg = validate_api_key(api_key, auto_model)
        if not ok:
            st.error(msg)
        else:
            st.success(f"API key verified for {auto_model}.")
            est = estimate_cost_and_confidence(api_key)
            st.json(est)

st.write("---")

with st.expander("2. Source Code Input & Analysis", expanded=True):
    st.write("Provide a URL to a public GitHub repository or upload a ZIP file containing your legacy code.")
    repo_url = st.text_input("Repository URL (optional)")
    upload = st.file_uploader("Or upload ZIP", type=["zip"])

    if st.button("Analyze"):
        if not api_key:
            st.error("Enter your API key first.")
        elif not repo_url and not upload:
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
                # Extract up to 5 code samples for analysis
                code_samples = []
                with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
                    for info in z.infolist():
                        if info.filename.lower().endswith(('.py', '.js', '.java', '.ts', '.cpp', '.c', '.cs')):
                            try:
                                content = z.read(info.filename).decode('utf-8', errors='ignore')
                                code_samples.append((info.filename, content))
                            except Exception:
                                continue
                        if len(code_samples) >= 5:
                            break
                st.info("Sending code samples to LLM for analysis...")
                analysis = llm_analyze_code(api_key, code_samples)
                st.write("LLM Analysis Result:")
                st.json(analysis)
                est = estimate_cost_and_confidence(api_key, repo_size_bytes=len(zip_bytes))
                st.json(est)
                st.session_state["zip_bytes"] = zip_bytes
                st.session_state["analysis"] = analysis

st.write("---")

with st.expander("3. Modernization Output & Review", expanded=True):
    st.write("Click Modernize to use the selected LLM to modernize your code.")
    if st.button("Modernize"):
        if not api_key:
            st.error("Enter your API key first.")
        elif "zip_bytes" not in st.session_state:
            st.error("Analyze a repo first (use Analyze to load a ZIP or repo).")
        else:
            st.info("Sending code files to LLM for modernization...")
            # Extract code samples
            code_samples = []
            with zipfile.ZipFile(io.BytesIO(st.session_state["zip_bytes"])) as z:
                for info in z.infolist():
                    if info.filename.lower().endswith(('.py', '.js', '.java', '.ts', '.cpp', '.c', '.cs')):
                        try:
                            content = z.read(info.filename).decode('utf-8', errors='ignore')
                            code_samples.append((info.filename, content))
                        except Exception:
                            continue
            # Send to LLM for modernization
            modernized = llm_modernize_code(api_key, code_samples)
            # Create output ZIP
            out_io = io.BytesIO()
            with zipfile.ZipFile(out_io, mode='w') as out_zip:
                for fn, content in modernized:
                    out_zip.writestr(fn, content)
            out_io.seek(0)
            st.session_state["out_zip"] = out_io.getvalue()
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
