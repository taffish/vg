#!/usr/bin/env python3
"""Exact official slug and exit status; lightweight on every native builder."""
import subprocess
import sys

def validate(result):
    if result.returncode != 0 or result.stdout != b'v1.79.0\n' or result.stderr:
        raise ValueError('VG identity failed: exit=%s stdout=%r stderr=%r' %
                         (result.returncode, result.stdout[:2000], result.stderr[:2000]))

if __name__ == '__main__':
    try:
        validate(subprocess.run(['vg', 'version', '-s'], capture_output=True, timeout=30))
        print('VG identity PASS: v1.79.0')
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
