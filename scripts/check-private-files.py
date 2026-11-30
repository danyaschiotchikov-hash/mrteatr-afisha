#!/usr/bin/env python3
"""Check the Git index without reading or printing personal file contents."""
import subprocess
import sys
from security_guard import check_files
try:
    sys.exit(check_files())
except (OSError, subprocess.CalledProcessError):
    sys.exit('Private-file check failed; operation blocked.')
