import hashlib
from download_model import digest

def test_digest(tmp_path):
    path = tmp_path / "test.gguf"
    path.write_bytes(b"test")
    assert digest(path) == hashlib.sha256(b"test").hexdigest()
