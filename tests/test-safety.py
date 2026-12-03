#!/usr/bin/env python3
"""Deterministic packaging regressions; no real data or shared directories."""
import argparse
import gzip
import hashlib
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
MODULES = Path('/usr/local/bin') if os.environ.get('VG_TEST_INSTALLED') == '1' else APP / 'docker'
PROBE = Path('/opt/vg/share/testdata/identity-probe.py') if os.environ.get('VG_TEST_INSTALLED') == '1' else APP / 'docker/testdata/identity-probe.py'

def load(name, file):
    loader = importlib.machinery.SourceFileLoader(name, str(file))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module

class Safety(unittest.TestCase):
    def test_owned_cleanup_does_not_follow_child_links_or_delete_old_stage(self):
        safety = load('vg_runtime_safety_test', MODULES / 'runtime_safety.py')
        with tempfile.TemporaryDirectory(prefix='vg-safety-') as tmp:
            root = Path(tmp).resolve()
            stage = root / 'owned'; stage.mkdir()
            old = root / '.old.stage-recovery'; old.mkdir()
            (old / 'sentinel').write_text('old transaction')
            (stage / 'link').symlink_to(old, target_is_directory=True)
            nested = stage / 'nested'; nested.mkdir(); (nested / 'file').write_text('own')
            with safety.Directory(root) as owner:
                safety.remove_owned(owner, stage.name, safety.identity(stage.stat()))
            self.assertFalse(stage.exists())
            self.assertEqual((old / 'sentinel').read_text(), 'old transaction')

    def test_replaced_stage_is_preserved_and_original_can_recover(self):
        safety = load('vg_runtime_safety_test', MODULES / 'runtime_safety.py')
        with tempfile.TemporaryDirectory(prefix='vg-safety-') as tmp:
            root = Path(tmp).resolve(); stage = root / 'owned'; stage.mkdir()
            (stage / 'sentinel').write_text('original')
            with safety.Directory(root) as owner:
                expected = safety.identity(stage.stat())
                stage.rename(root / 'saved')
                stage.mkdir(); (stage / 'sentinel').write_text('replacement')
                with self.assertRaises(OSError):
                    safety.remove_owned(owner, stage.name, expected)
                self.assertEqual((stage / 'sentinel').read_text(), 'replacement')
                # The fixture operator restores the original identity, then retries.
                stage.rename(root / 'replacement'); (root / 'saved').rename(stage)
                safety.remove_owned(owner, stage.name, expected)
                self.assertEqual((root / 'replacement/sentinel').read_text(), 'replacement')

    def test_cleanup_failure_is_nonzero_and_preserves_diagnostics(self):
        gui = load('vg_gui_cleanup_test', MODULES / 'vg-tubemap')
        for failure in ['process', 'directory']:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory(prefix='vg-safety-') as tmp:
                owned = Path(tmp).resolve() / 'session'
                def create(**kwargs):
                    owned.mkdir(mode=0o700); (owned / 'server.log').write_text('diagnostic')
                    return str(owned)
                def emit(message, error=False):
                    messages.append(message)
                    return not message.startswith('vg-tubemap starting')
                messages = []
                cleanup = patch.object(gui, 'stop_group', side_effect=RuntimeError('injected timeout')) if failure == 'process' else patch.object(gui, 'remove_owned', side_effect=OSError('injected unlink failure'))
                with patch.object(sys, 'argv', ['vg-tubemap']), patch.object(gui.tempfile, 'mkdtemp', side_effect=create), patch.object(gui, 'emit', side_effect=emit), cleanup:
                    self.assertNotEqual(gui.main(), 0)
                self.assertEqual((owned / 'server.log').read_text(), 'diagnostic')
                self.assertTrue(any('cleanup failed' in m for m in messages))
                self.assertFalse(any('private session removed' in m for m in messages))

    def test_exact_version_does_not_mask_exit_status_or_extra_text(self):
        probe = load('vg_identity_test', PROBE)
        probe.validate(subprocess.CompletedProcess([], 0, b'v1.79.0\n', b''))
        for code, out, err in [(1, b'v1.79.0\n', b''), (0, b'v1.78.0\n', b''), (0, b'', b''), (0, b'v1.79.0\nextra\n', b''), (0, b'v1.79.0\n', b'failure')]:
            with self.subTest(code=code, out=out, err=err), self.assertRaises(ValueError):
                probe.validate(subprocess.CompletedProcess([], code, out, err))

    def test_start_output_failure_does_not_leak_session(self):
        gui = load('vg_gui_test', MODULES / 'vg-tubemap')
        with tempfile.TemporaryDirectory(prefix='vg-safety-') as tmp:
            owned = Path(tmp) / 'session'
            def create(**kwargs):
                owned.mkdir(mode=0o700)
                return str(owned)
            with patch.object(sys, 'argv', ['vg-tubemap']), \
                 patch.object(gui.tempfile, 'mkdtemp', side_effect=create), \
                 patch.object(gui, 'emit', return_value=False):
                try:
                    result = gui.main()
                except BrokenPipeError:
                    result = 1
            self.assertNotEqual(result, 0)
            self.assertFalse(owned.exists(), 'starting output skipped session cleanup')

    def test_resource_parent_replacement_preserves_foreign_stage(self):
        helper = load('vg_resource_test', MODULES / 'vg-resources')
        with tempfile.TemporaryDirectory(prefix='vg-safety-') as tmp:
            base = Path(tmp)
            root = base / 'resources'; root.mkdir()
            foreign = base / 'foreign'; foreign.mkdir()
            source = base / 'tiny.gz'
            source.write_bytes(gzip.compress(b'H\tVN:Z:1.0\nS\t1\tACGT\n', mtime=0))
            args = argparse.Namespace(resource='local-test', source=str(source),
                assembly='synthetic', license_note='CC0 synthetic',
                sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                resource_root=str(root), dry_run=False, allow_network=False)
            sentinel = []
            def replace_parent(stage, target):
                root.rename(base / 'saved-resources')
                root.symlink_to(foreign, target_is_directory=True)
                other = foreign / stage.name; other.mkdir()
                (other / 'sentinel').write_text('must survive')
                sentinel.append(other / 'sentinel')
                raise OSError('injected promotion failure after parent replacement')
            with patch.object(helper, 'promote', side_effect=replace_parent):
                with self.assertRaises((OSError, ValueError, RuntimeError)):
                    helper.install(args)
            self.assertEqual(len(sentinel), 1)
            self.assertTrue(sentinel[0].is_file(), 'cleanup deleted foreign staging contents')
            self.assertEqual(sentinel[0].read_text(), 'must survive')

if __name__ == '__main__':
    unittest.main()
