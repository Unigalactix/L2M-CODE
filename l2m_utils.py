import requests
import zipfile
import io
import os
from typing import List
import tempfile
import json

def validate_api_key(api_key: str, model: str) -> tuple[bool, str]:
    # Demo validation: require non-empty for mock, otherwise just echo success.
    if model == "mock":
        if not api_key:
            return False, "API key is required for mock mode (enter any string)."
        return True, "OK"
    # For real models, we'd attempt an API call. For safety in this demo, just check format.
    if not api_key or len(api_key) < 10:
        return False, "API key looks invalid or too short."
    return True, "OK"


def estimate_cost_and_confidence(model: str, repo_size_bytes: int = 0) -> dict:
    # Simple heuristics for demo purposes.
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
    return {"model": model, "estimated_tokens": tokens, "estimated_price_usd": round(price, 6), "confidence": round(confidence, 2)}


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
