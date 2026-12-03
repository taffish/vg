#!/usr/bin/env python3
"""Small deterministic CLI protocol test, not a scientific accuracy benchmark."""
from pathlib import Path
import random
import subprocess
import tempfile

with tempfile.TemporaryDirectory(prefix='vg-giraffe-test-') as tmp:
    root = Path(tmp)
    rng = random.Random(17)
    sequence = ''.join(rng.choice('ACGT') for _ in range(240))
    (root/'input.gfa').write_text('H\tVN:Z:1.0\nS\t1\t'+sequence+'\nP\tref\t1+\t*\n')
    def run(args, data=None):
        result = subprocess.run(['vg']+args, cwd=root, input=data, text=True,
                                capture_output=True, timeout=60)
        if result.returncode:
            raise RuntimeError(str(args)+'\n'+result.stdout+'\n'+result.stderr)
        return result.stdout
    run(['gbwt', '-G', 'input.gfa', '--gbz-format', '-g', 'graph.gbz'])
    run(['index', '-t', '1', '-j', 'graph.dist', 'graph.gbz'])
    run(['minimizer', '-t', '1', '-k', '15', '-w', '5', '-d', 'graph.dist',
         '-o', 'graph.min', '-z', 'graph.zip', 'graph.gbz'])
    output = run(['giraffe-server', '-t', '1', '-Z', 'graph.gbz', '-m', 'graph.min',
                  '-d', 'graph.dist', '-z', 'graph.zip', '--parameter-preset', 'default'],
                 'invalid\tACGT!\nread1\t'+sequence[60:160]+'\nPROCESS_BATCH\n')
    assert 'ERROR\tinvalid\t' in output, output
    assert 'READ\tread1\t1\n' in output, output
    lines = [line.split('\t') for line in output.splitlines() if line.startswith('read1\t')]
    assert len(lines) == 1 and len(lines[0]) >= 12 and int(lines[0][1]) == 100, output
    assert lines[0][5] != '*', output
    print('Giraffe-server PASS: indexes, bad request recovery, mapped read, EOF exit')
