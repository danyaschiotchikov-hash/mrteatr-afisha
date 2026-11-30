#!/usr/bin/env python3
"""Reject tracked private files without printing their contents."""
import pathlib
import subprocess
import sys
names = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
bad = []
for name in filter(None, names):
    p = pathlib.PurePosixPath(name)
    if (p.suffix.lower() in {'.jks', '.keystore', '.p12', '.pfx', '.key'}
        or p.name in {'id_rsa', 'id_ed25519', 'credentials', 'SINGING_STATS.md'}
        or (p.name.startswith('.env') and p.name not in {'.env.example', '.env.sample', '.env.template'})
        or any(x in p.parts for x in {'local-data', 'server-data', '.ssh', '.aws'})
        or name in {'data/reports.json', 'data/singing_stats.json'}):
        bad.append(name)
for name in bad:
    print('Private file must not be tracked:', name)
sys.exit(bool(bad))
