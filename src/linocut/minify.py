"""Minifies SVGs with the svgo command."""

import os
import shutil
import subprocess
import sys
import tempfile

from linocut.errors import LinocutError
from linocut.files import read_text

INSTALL = "To install it, run: npm install -g svgo"

# Each layer and each line of a redraw is its own path, so paths must not
# merge. The ids stay as written, because several SVGs can end up on one page.
# SVGO 3 removes the viewBox by default. SVGO 4 doesn't, and only prints a
# warning about the setting.
KEEP_PATHS = """export default {
  multipass: true,
  floatPrecision: 1,
  plugins: [
    {
      name: 'preset-default',
      params: { overrides: { mergePaths: false, cleanupIds: false, removeViewBox: false } },
    },
  ],
};
"""

# The default plugins of SVGO. Passing a config also keeps SVGO from using one
# that it finds in the current folder.
DEFAULT_PLUGINS = """export default {
  multipass: true,
  floatPrecision: 1,
};
"""


def find_svgo():
    return shutil.which("svgo")


def run_svgo(svgo, path, config):
    """Minifies a file in place. If SVGO fails, the file stays as it was."""
    with tempfile.TemporaryDirectory() as tmp:
        config_file = os.path.join(tmp, "svgo.config.mjs")
        with open(config_file, "w") as f:
            f.write(config)
        try:
            result = subprocess.run(
                [svgo, "--quiet", "--config", config_file, "-i", path, "-o", path],
                check=False,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError as e:
            raise LinocutError(f"svgo can't start: {e.strerror}") from None
    if result.returncode != 0:
        lines = [line.strip() for line in result.stderr.splitlines() if line.strip()]
        # A warning can come before the error.
        errors = [line for line in lines if "error" in line.lower()]
        reason = (errors or lines or [f"exit code {result.returncode}"])[0]
        raise LinocutError(f"svgo can't minify {path}: {reason}")


def minify_output(path, config):
    """Minifies an SVG that a command wrote. The SVG is complete without this,
    so a problem with SVGO only gives a note."""
    svgo = find_svgo()
    if not svgo:
        print(f"Note: svgo is not on PATH, so {path} is not minified. {INSTALL}", file=sys.stderr)
        return
    try:
        run_svgo(svgo, path, config)
    except LinocutError as e:
        print(f"Note: {path} is not minified. {e}", file=sys.stderr)


def minify(paths):
    """Minifies SVGs in place, as a redraw does."""
    svgo = find_svgo()
    if not svgo:
        raise LinocutError(f"svgo is not on PATH. {INSTALL}")
    for path in paths:
        # This fails for a missing file and for a folder. SVGO takes folders
        # too, and would minify every SVG in them.
        read_text(path)
    for path in paths:
        before = os.path.getsize(path)
        run_svgo(svgo, path, KEEP_PATHS)
        print(f"{path}: {before} -> {os.path.getsize(path)} bytes")
