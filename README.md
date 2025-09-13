# Legacy Code Modernization (L2M) - Demo Streamlit App

This repository contains a small demo Streamlit application that showcases a workflow for modernizing legacy codebases using LLMs.

Contents:
- `app.py` - Streamlit application with UI sections for API key configuration, source analysis, modernization, and download.
- `l2m_utils.py` - Helper utilities (mock API validation, GitHub ZIP fetch, language detection, simple modernization using `lib2to3`).
- `requirements.txt` - Minimal dependencies.

Run locally:

1. Create a virtual environment and install dependencies.

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt
```

2. Start the Streamlit app:

```powershell
streamlit run app.py
```

Notes:
- This is a demo: real LLM calls are not performed. Replace `validate_api_key`, `estimate_cost_and_confidence`, and `modernize_code_in_zip` with real integrations to enable full functionality.
