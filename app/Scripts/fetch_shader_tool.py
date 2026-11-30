#!/usr/bin/env python3
"""Fetch prebuilt pgmsl shader translator or build it locally from Dawn/Tint."""
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

root = Path(__file__).resolve().parents[1]
tool_dir = root / 'Tools/pgmsl'
tool_bin = tool_dir / 'pgmsl'
build_bin = root / 'Build/pgmsl'

if tool_bin.exists() and os.access(tool_bin, os.X_OK):
    print('Shader translator already present at Tools/pgmsl/pgmsl.')
    raise SystemExit(0)

prebuilt_url = os.environ.get('PGMSL_PREBUILT_URL', '').strip()
if prebuilt_url:
    try:
        print(f'Downloading prebuilt shader translator from {prebuilt_url}...', flush=True)
        archive = root / 'Tools/pgmsl-macos-arm64.tar.gz'
        archive.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(prebuilt_url, timeout=300) as response:
            archive.write_bytes(response.read())
        tool_dir.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive) as pkg:
            pkg.extractall(tool_dir)
        if not tool_bin.exists():
            found = next(tool_dir.rglob('pgmsl'), None)
            if found and found.is_file():
                shutil.copy2(found, tool_bin)
        if tool_bin.exists():
            tool_bin.chmod(0o755)
            build_bin.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tool_bin, build_bin)
            print('Prebuilt shader translator ready.')
            raise SystemExit(0)
    except Exception as err:
        print(f'Warning: prebuilt shader translator unavailable ({err}); building from source...', flush=True)

print('Building pgmsl shader translator from source (takes ~6-8 minutes)...', flush=True)
subprocess.run(['bash', 'ShaderTool/build_pgmsl.sh'], cwd=root, check=True)

if build_bin.exists() and not tool_bin.exists():
    tool_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(build_bin, tool_bin)
if tool_bin.exists():
    tool_bin.chmod(0o755)
if not tool_bin.exists():
    raise SystemExit('Error: pgmsl binary was not produced at Tools/pgmsl/pgmsl.')
print('Built shader translator OK.')
