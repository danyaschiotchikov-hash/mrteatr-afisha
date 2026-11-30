"""Regression tests use synthetic fixtures and temporary repositories only."""
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('security_guard', ROOT / 'scripts/security_guard.py')
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.previous = Path.cwd()
        self.temp = tempfile.TemporaryDirectory()
        os.chdir(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Security test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        Path('README.md').write_text('Synthetic test repository\n')
        self.commit('baseline')
        self.base = self.git('rev-parse', 'HEAD').strip()

    def tearDown(self):
        os.chdir(self.previous)
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.check_output(['git', *args], stderr=subprocess.DEVNULL).decode()

    def commit(self, message):
        self.git('add', '--all')
        self.git('commit', '-qm', message)

    def test_private_paths_and_safe_examples(self):
        for path in ['records.xlsx', 'archive.zip', 'backup.sql', '.env.production',
                     'private/records.json', 'Работа/notes.txt', '.ssh/config', 'release.jks']:
            self.assertTrue(guard.is_private(path), path)
        for path in ['.env.example', '.env.template', 'src/app.ts', 'app/data/schedule.json']:
            self.assertFalse(guard.is_private(path), path)

    def test_staged_document_blocks_even_if_removed_from_worktree(self):
        Path('records.csv').write_text('synthetic,fixture\n')
        self.git('add', 'records.csv')
        Path('records.csv').unlink()
        self.assertTrue(guard.check_files())

    def test_invalid_ref_blocks(self):
        self.assertEqual(guard.pre_push(io.StringIO('refs/heads/main --all refs/heads/main nope\n')), 1)

    def test_ref_deletion_has_no_content(self):
        self.assertEqual(guard.pre_push(io.StringIO('ref ' + '0'*40 + ' ref ' + self.base + '\n')), 0)

    def test_secret_removed_in_later_commit_still_blocks(self):
        self.assertIsNotNone(shutil.which('gitleaks'), 'Gitleaks is required for this test')
        Path('fixture.txt').write_text('-----BEGIN RSA PRIVATE KEY-----\n' + 'A'*64 + '\n-----END RSA PRIVATE KEY-----\n')
        self.commit('add synthetic secret')
        Path('fixture.txt').unlink()
        self.commit('remove synthetic secret')
        head = self.git('rev-parse', 'HEAD').strip()
        self.assertNotEqual(guard.pre_push(io.StringIO(f'ref {head} ref {self.base}\n')), 0)

    def test_clean_new_branch_passes(self):
        self.assertIsNotNone(shutil.which('gitleaks'))
        self.assertEqual(guard.pre_push(io.StringIO('ref ' + self.base + ' ref ' + '0'*40 + '\n')), 0)

    def test_unknown_remote_revision_blocks(self):
        self.assertIsNotNone(shutil.which('gitleaks'))
        self.assertNotEqual(guard.pre_push(io.StringIO('ref ' + self.base + ' ref ' + '1'*40 + '\n')), 0)

    def test_installer_enables_both_hooks(self):
        hooks = Path('.githooks')
        hooks.mkdir()
        for name in ('pre-commit', 'pre-push'):
            shutil.copy(ROOT / '.githooks' / name, hooks / name)
        result = subprocess.run([os.sys.executable, str(ROOT / 'scripts/install-security.py')],
                                capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.git('config', '--local', '--get', 'core.hooksPath').strip(), '.githooks')

    def test_installer_preserves_custom_hooks(self):
        self.git('config', '--local', 'core.hooksPath', 'custom-hooks')
        result = subprocess.run([os.sys.executable, str(ROOT / 'scripts/install-security.py')],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git('config', '--local', '--get', 'core.hooksPath').strip(), 'custom-hooks')

if __name__ == '__main__':
    unittest.main()
