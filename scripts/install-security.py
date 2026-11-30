#!/usr/bin/env python3
"""Enable repository-local hooks without overwriting other hook setups."""
import pathlib
import shutil
import subprocess
import sys

if not shutil.which('gitleaks'):
    sys.exit('Install Gitleaks from https://github.com/gitleaks/gitleaks/releases first. No settings changed.')
subprocess.run(['gitleaks', 'version'], check=True)
root = pathlib.Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel']).decode().strip())
result = subprocess.run(['git', 'config', '--get', 'core.hooksPath'], cwd=root, capture_output=True, text=True)
existing = result.stdout.strip()
if existing and existing != '.githooks':
    sys.exit('Existing custom hooks found. Integrate security checks with them; no settings changed.')
if not existing:
    hooks = pathlib.Path(subprocess.check_output(['git', 'rev-parse', '--git-path', 'hooks'], cwd=root).decode().strip())
    if not hooks.is_absolute():
        hooks = root / hooks
    if any((hooks / name).exists() for name in ('pre-commit', 'pre-push')):
        sys.exit('Existing hooks found. Integrate security checks with them; no settings changed.')
for name in ('pre-commit', 'pre-push'):
    path = root / '.githooks' / name
    if not path.is_file():
        sys.exit('Missing managed hook; no settings changed.')
    path.chmod(path.stat().st_mode | 0o111)
subprocess.run(['git', 'config', '--local', 'core.hooksPath', '.githooks'], cwd=root, check=True)
assert subprocess.check_output(['git', 'config', '--local', '--get', 'core.hooksPath'], cwd=root).decode().strip() == '.githooks'
print('Enabled local pre-commit and pre-push protection for this repository only.')
