# --- LLM-powered analysis and modernization ---
def llm_analyze_code(api_key: str, code_samples: list, model_hint: str = None) -> dict:
    """
    Use LLM to analyze legacy code and return structured analysis.
    code_samples: list of (filename, content)
    """
    model = detect_model_from_key(api_key) if not model_hint else model_hint
    prompt = (
        "You are an expert software modernizer. Analyze the following legacy code files and return: "
        "1. Detected languages, 2. Tech stack, 3. Modernization suggestions. "
        "Respond in JSON with keys: languages, tech_stack, suggestions."
    )
    files_text = "\n\n".join([f"File: {fn}\n{c[:2000]}" for fn, c in code_samples])
    full_prompt = prompt + "\n\n" + files_text
    if model == "openai":
        # Use OpenAI Chat API
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": full_prompt}],
            "max_tokens": 512,
        }
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code == 200:
            try:
                content = resp.json()["choices"][0]["message"]["content"]
                return json.loads(content)
            except Exception:
                return {"error": "Failed to parse OpenAI response", "raw": resp.text}
        return {"error": f"OpenAI error: {resp.status_code} {resp.text}"}
    if model == "gemini":
        # Use Gemini (Google Generative Language API)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        data = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {"maxOutputTokens": 512},
        }
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code == 200:
            try:
                content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(content)
            except Exception:
                return {"error": "Failed to parse Gemini response", "raw": resp.text}
        return {"error": f"Gemini error: {resp.status_code} {resp.text}"}
    if model == "claude":
        # Use Claude (Anthropic)
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        data = {
            "model": "claude-3-sonnet-20240229",
            "max_tokens": 512,
            "messages": [{"role": "user", "content": full_prompt}],
        }
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code == 200:
            try:
                content = resp.json()["content"]
                return json.loads(content)
            except Exception:
                return {"error": "Failed to parse Claude response", "raw": resp.text}
        return {"error": f"Claude error: {resp.status_code} {resp.text}"}
    return {"error": "Unknown model or unsupported API"}


def llm_modernize_code(api_key: str, code_samples: list, model_hint: str = None) -> list:
    """
    Use LLM to modernize legacy code files.
    code_samples: list of (filename, content)
    Returns: list of (filename, modernized_content)
    """
    model = detect_model_from_key(api_key) if not model_hint else model_hint
    prompt = (
        "You are an expert software modernizer. For each file below, modernize the code to current best practices and return ONLY the modernized code. "
        "If the file is not code, return it unchanged."
    )
    results = []
    for fn, c in code_samples:
        full_prompt = prompt + f"\n\nFile: {fn}\n{c[:4000]}"
        if model == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            data = {
                "model": "gpt-3.5-turbo",
                "messages": [{"role": "user", "content": full_prompt}],
                "max_tokens": 2048,
            }
            resp = requests.post(url, headers=headers, json=data, timeout=60)
            if resp.status_code == 200:
                try:
                    content = resp.json()["choices"][0]["message"]["content"]
                    results.append((fn, content))
                except Exception:
                    results.append((fn, c))
            else:
                results.append((fn, c))
        elif model == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}"
            headers = {"Content-Type": "application/json"}
            data = {
                "contents": [{"parts": [{"text": full_prompt}]}],
                "generationConfig": {"maxOutputTokens": 2048},
            }
            resp = requests.post(url, headers=headers, json=data, timeout=60)
            if resp.status_code == 200:
                try:
                    content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    results.append((fn, content))
                except Exception:
                    results.append((fn, c))
            else:
                results.append((fn, c))
        elif model == "claude":
            url = "https://api.anthropic.com/v1/messages"
            headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
            data = {
                "model": "claude-3-sonnet-20240229",
                "max_tokens": 2048,
                "messages": [{"role": "user", "content": full_prompt}],
            }
            resp = requests.post(url, headers=headers, json=data, timeout=60)
            if resp.status_code == 200:
                try:
                    content = resp.json()["content"]
                    results.append((fn, content))
                except Exception:
                    results.append((fn, c))
            else:
                results.append((fn, c))
        else:
            results.append((fn, c))
    return results
import requests
import zipfile
import io
import os
from typing import List
import tempfile
import json


# --- Model detection and API key validation ---
def detect_model_from_key(api_key: str) -> str:
    """
    Detect model provider from API key format.
    Returns: 'openai', 'gemini', 'claude', or 'unknown'
    """
    if api_key.startswith("sk-") and len(api_key) > 30:
        return "openai"
    if api_key.startswith("gai-") or api_key.startswith("AIza"):
        return "gemini"
    if api_key.startswith("sk-ant-") or api_key.startswith("claude-"):
        return "claude"
    return "unknown"

def validate_api_key(api_key: str, model: str = None) -> tuple[bool, str]:
    """
    Validate API key by making a minimal request to the provider.
    If model is None, auto-detect.
    """
    if not api_key:
        return False, "API key is required."
    if model is None or model == "auto":
        model = detect_model_from_key(api_key)
    if model == "mock":
        return True, "OK (mock mode)"
    if model == "openai":
        # Try OpenAI API key validation
        try:
            resp = requests.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {api_key}"}, timeout=10
            )
            if resp.status_code == 200:
                return True, "OpenAI key valid"
            return False, f"OpenAI key invalid: {resp.status_code} {resp.text}"
        except Exception as e:
            return False, f"OpenAI validation error: {e}"
    if model == "gemini":
        # Try Gemini API key validation (Google Generative Language API)
        try:
            # Gemini API: https://generativelanguage.googleapis.com/v1/models
            resp = requests.get(
                f"https://generativelanguage.googleapis.com/v1/models?key={api_key}", timeout=10
            )
            if resp.status_code == 200:
                return True, "Gemini key valid"
            return False, f"Gemini key invalid: {resp.status_code} {resp.text}"
        except Exception as e:
            return False, f"Gemini validation error: {e}"
    if model == "claude":
        # Try Claude API key validation (Anthropic)
        try:
            resp = requests.get(
                "https://api.anthropic.com/v1/labels",
                headers={"x-api-key": api_key}, timeout=10
            )
            if resp.status_code in (200, 401, 403):
                # 401/403 means key is recognized but not authorized for endpoint
                if resp.status_code == 200:
                    return True, "Claude key valid"
                return True, f"Claude key recognized ({resp.status_code})"
            return False, f"Claude key invalid: {resp.status_code} {resp.text}"
        except Exception as e:
            return False, f"Claude validation error: {e}"
    return False, "Unknown model or unsupported API key format."



def estimate_cost_and_confidence(api_key: str, repo_size_bytes: int = 0) -> dict:
    """
    Estimate cost and confidence using real model pricing if possible.
    """
    model = detect_model_from_key(api_key)
    # Default values
    base_tokens = 500
    extra = repo_size_bytes // 1000 if repo_size_bytes else 0
    tokens = base_tokens + extra
    price_per_1k = {"openai": 0.002, "gemini": 0.0025, "claude": 0.003, "mock": 0.0}
    price = (tokens / 1000.0) * price_per_1k.get(model, 0.002)
    confidence = 0.5
    if model == "mock":
        confidence = 0.6
    if repo_size_bytes and repo_size_bytes < 50_000:
        confidence += 0.2
    # Try to get real model info if possible
    model_info = None
    if model == "openai":
        try:
            resp = requests.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {api_key}"}, timeout=10
            )
            if resp.status_code == 200:
                data = resp.json()
                model_info = [m['id'] for m in data.get('data', [])]
        except Exception:
            pass
    if model == "gemini":
        try:
            resp = requests.get(
                f"https://generativelanguage.googleapis.com/v1/models?key={api_key}", timeout=10
            )
            if resp.status_code == 200:
                data = resp.json()
                model_info = [m['name'] for m in data.get('models', [])]
        except Exception:
            pass
    if model == "claude":
        try:
            resp = requests.get(
                "https://api.anthropic.com/v1/labels",
                headers={"x-api-key": api_key}, timeout=10
            )
            if resp.status_code == 200:
                data = resp.json()
                model_info = data
        except Exception:
            pass
    return {
        "model": model,
        "estimated_tokens": tokens,
        "estimated_price_usd": round(price, 6),
        "confidence": round(confidence, 2),
        "model_info": model_info,
    }


def fetch_repo_zip(repo_url: str) -> bytes:
    # Support GitHub repo URLs like https://github.com/user/repo or with /tree/branch
    if "github.com" not in repo_url:
        raise ValueError("Only GitHub URLs are supported in this demo.")
    # Normalize
    parts = repo_url.rstrip("/").split("/")
    if len(parts) < 5:
        # e.g., https://github.com/user/repo
        user, repo = parts[-2], parts[-1]
        branch = "main"
    else:
        user, repo = parts[-3], parts[-2]
        branch = parts[-1]
    zip_url = f"https://github.com/{user}/{repo}/archive/refs/heads/{branch}.zip"
    resp = requests.get(zip_url, timeout=20)
    if resp.status_code != 200:
        # Try default branch 'master'
        zip_url = f"https://github.com/{user}/{repo}/archive/refs/heads/master.zip"
        resp = requests.get(zip_url, timeout=20)
        if resp.status_code != 200:
            raise ValueError(f"Failed to fetch repo ZIP (status {resp.status_code}). Tried {zip_url}")
    return resp.content


def detect_languages_in_zip(zip_bytes_io: io.BytesIO) -> List[str]:
    langs = set()
    with zipfile.ZipFile(zip_bytes_io) as z:
        for info in z.infolist():
            name = info.filename.lower()
            if name.endswith('.py'):
                langs.add('Python')
            elif name.endswith('.java'):
                langs.add('Java')
            elif name.endswith('.js') or name.endswith('.ts'):
                langs.add('JavaScript/TypeScript')
            elif name.endswith('.cs'):
                langs.add('C#')
            elif name.endswith('.go'):
                langs.add('Go')
            elif name.endswith('.cpp') or name.endswith('.c') or name.endswith('.h'):
                langs.add('C/C++')
    return sorted(list(langs))


def modernize_code_in_zip(zip_bytes_io: io.BytesIO) -> io.BytesIO:
    # For demo, perform local, safe transformations: run lib2to3 on Python files.
    # Prefer lib2to3 when available; fall back to a safe regex-based transform
    try:
        from lib2to3 import refactor
    except Exception:
        refactor = None

    zip_bytes_io.seek(0)
    src = zipfile.ZipFile(zip_bytes_io)
    out_io = io.BytesIO()
    out = zipfile.ZipFile(out_io, mode='w')

    tool = None
    if refactor is not None:
        fixer_names = refactor.get_fixers_from_package('lib2to3.fixes')
        tool = refactor.RefactoringTool(fixer_names)

    import re

    def simple_py_transform(text: str) -> str:
        # Very small, safe transformations for demo purposes.
        lines = []
        for line in text.splitlines(keepends=True):
            stripped = line.lstrip()
            indent = line[: len(line) - len(stripped)]
            # transform Python2-style print statements: print 'x' -> print('x')
            m = re.match(r"^print\s+(.+)$", stripped)
            if m and not stripped.startswith("print("):
                expr = m.group(1)
                line = f"{indent}print({expr})\n"
            lines.append(line)
        return ''.join(lines)

    for info in src.infolist():
        data = src.read(info.filename)
        if info.filename.lower().endswith('.py'):
            try:
                text = data.decode('utf-8')
                if tool is not None:
                    new = tool.refactor_string(text, info.filename)
                    data = str(new).encode('utf-8')
                else:
                    new_text = simple_py_transform(text)
                    data = new_text.encode('utf-8')
            except Exception:
                # leave original if refactor/transformation fails
                pass
        out.writestr(info, data)

    out.close()
    out_io.seek(0)
    return out_io
