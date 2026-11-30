"""Local-only safeguards. Never print file contents or credential values."""
import pathlib
import re
import shutil
import subprocess
import sys

PRIVATE_SUFFIXES = {'.jks', '.keystore', '.p12', '.pfx', '.key', '.pem',
                    '.doc', '.docx', '.xls', '.xlsx', '.csv', '.pdf',
                    '.sqlite', '.sqlite3', '.db', '.sql', '.dump', '.bak',
                    '.zip', '.7z', '.rar', '.tar', '.gz'}
PRIVATE_DIRS = {'local-data', 'server-data', '.ssh', '.aws', 'private',
                'confidential', 'работа', 'персональные данные'}

def git(*args):
    return subprocess.check_output(['git', *args])

def is_private(name):
    p = pathlib.PurePosixPath(name)
    lower = p.name.lower()
    return (p.suffix.lower() in PRIVATE_SUFFIXES
            or lower in {'id_rsa', 'id_ed25519', 'credentials', 'singing_stats.md'}
            or (lower.startswith('.env') and lower not in {'.env.example', '.env.sample', '.env.template'})
            or any(x.lower() in PRIVATE_DIRS for x in p.parts)
            or name.lower() in {'data/reports.json', 'data/singing_stats.json'})

def check_files(ref=None):
    raw = git('ls-tree', '-r', '--name-only', '-z', ref) if ref else git('ls-files', '-z')
    names = raw.decode('utf-8', errors='replace').split('\0')
    bad = [name for name in names if name and is_private(name)]
    for name in bad:
        print('Blocked private or review-required file:', repr(name), file=sys.stderr)
    return bool(bad)

def scan_history(revision):
    if not shutil.which('gitleaks'):
        print('Push blocked: install Gitleaks from its official releases first.', file=sys.stderr)
        return 1
    # Gitleaks can exit zero after Git reports an invalid revision; validate it first.
    valid = subprocess.run(['git', 'rev-list', '--max-count=1', revision, '--'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if valid.returncode:
        print('Push blocked: commit range is unavailable. Fetch remote refs and retry.', file=sys.stderr)
        return 1
    return subprocess.run(['gitleaks', 'git', '--log-opts=' + revision,
                           '--redact=100', '--no-banner']).returncode

def pre_push(stream):
    """Git supplies refs on stdin; no network access or credential lookup is needed."""
    for line in stream:
        fields = line.split()
        if len(fields) != 4:
            print('Push blocked: invalid ref input.', file=sys.stderr)
            return 1
        _, local, _, remote = fields
        if not all(re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', sha) for sha in (local, remote)):
            return 1
        if set(local) == {'0'}:  # deleting a ref sends no new content
            continue
        if check_files(local):
            return 1
        revision = local if set(remote) == {'0'} else remote + '..' + local
        # Missing remote objects cause a failed scan, never a silent bypass.
        if scan_history(revision):
            return 1
    return 0

if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--pre-push']:
            sys.exit(pre_push(sys.stdin))
        if sys.argv[1:]:
            sys.exit('Unsupported arguments')
        sys.exit(check_files())
    except (OSError, subprocess.CalledProcessError):
        sys.exit('Security check failed; operation blocked.')
