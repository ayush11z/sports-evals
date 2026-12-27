"""Download a file once, safely.

- Skips the download if the file is already cached.
- Writes to a temporary file first, then renames it. A download that dies halfway
  never leaves a broken file that looks cached.
- Retries a few times with a growing pause, because big batch downloads hit the
  odd network error.
"""

import hashlib
import time
import urllib.request
from pathlib import Path

USER_AGENT = "desk-research/0.1 (learning project)"


def download(url: str, dest: Path, retries: int = 3, timeout: float = 60) -> Path:
    """Download url to dest unless dest already exists. Returns dest."""
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for attempt in range(1, retries + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                tmp.write_bytes(response.read())
            tmp.rename(dest)
            return dest
        except OSError:
            tmp.unlink(missing_ok=True)
            if attempt == retries:
                raise
            time.sleep(2**attempt)
    return dest


def sha256(path: Path) -> str:
    """Fingerprint of a file. If the source changes, the checksum changes."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()
