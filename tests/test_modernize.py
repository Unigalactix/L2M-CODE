import io
import zipfile
import sys
from pathlib import Path
# Ensure repository root is on sys.path so tests can import local modules
sys.path.append(str(Path(__file__).resolve().parents[1]))
from l2m_utils import modernize_code_in_zip


def make_zip_with_py(source_code: str):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('legacy/example.py', source_code)
    b.seek(0)
    return b


def test_modernize_python2_print():
    py2_code = "print 'hello'\n"
    z = make_zip_with_py(py2_code)
    out = modernize_code_in_zip(z)
    with zipfile.ZipFile(out) as oz:
        new = oz.read('legacy/example.py').decode('utf-8')
    assert "print('hello')" in new
