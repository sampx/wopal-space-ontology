#!/usr/bin/env python3
"""Exercise the public create entry point against isolated real sparse Git trees."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('ontology-worktree.sh').resolve()
BRANCH = 'ontology/example/new-work'


class WorktreeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='ontology-worktree-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        self.env.update(HOME=str(self.root / 'home'), XDG_CONFIG_HOME=str(self.root / 'home'),
                        GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        self.space = self.root / 'space'
        self.canonical = self.root / 'ontology'
        self.source = self.space / '.wopal'
        self.target = self.space / '.worktrees/ontology-new-work'
        (self.space / '.wopal-space').mkdir(parents=True)
        (self.space / '.wopal-space/STRUCTURE.md').write_text('---\nspace: example\n---\n')
        self.canonical.mkdir()
        self.git(self.canonical, 'init', '-q', '-b', 'main')
        self.git(self.canonical, 'config', 'user.name', 'Fixture')
        self.git(self.canonical, 'config', 'user.email', 'fixture@example.invalid')
        for rel in ('.gitignore', 'skills/alpha/SKILL.md', 'hidden.md'):
            p = self.canonical / rel
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text('sample\n')
        self.git(self.canonical, 'add', '--', '.gitignore', 'skills/alpha/SKILL.md', 'hidden.md')
        self.git(self.canonical, 'commit', '-qm', 'Baseline')
        self.base = self.git(self.canonical, 'rev-parse', 'HEAD').strip()
        self.git(self.canonical, 'worktree', 'add', '-b', 'space/example', str(self.source))
        self.git(self.source, 'sparse-checkout', 'set', '--no-cone', '/.gitignore', '/skills/alpha/')

    def git(self, root, *args, check=True):
        return subprocess.run(['git', '-C', str(root), *args], text=True, capture_output=True,
                              check=check, env=self.env).stdout

    def invoke(self, *args, env=None):
        return subprocess.run(['bash', str(SCRIPT), 'create', *args], cwd=self.space,
                              env=env or self.env, text=True, capture_output=True)

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'baseCommit={self.base}', result.stdout)
        self.assertIn(f'branch={BRANCH}', result.stdout)
        self.assertIn('worktree=.worktrees/ontology-new-work', result.stdout)
        self.assertIn('sparsePatterns=2', result.stdout)

    def test_create_and_conflicts_do_not_write(self):
        self.target.mkdir(parents=True)
        result = self.invoke('new-work')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(self.target.iterdir()), [])
        self.assertEqual(self.git(self.source, 'branch', '--list', BRANCH), '')
        self.target.rmdir()  # This test created the empty directory above.
        result = self.invoke('new-work')
        self.assert_ok(result)
        self.assertIn('baseEvidence=registered-head', result.stdout)
        self.assertEqual(self.git(self.source, 'ls-files', '-t'), self.git(self.target, 'ls-files', '-t'))
        self.assertTrue((self.target / '.gitignore').is_file())
        self.assertTrue((self.target / 'skills/alpha/SKILL.md').is_file())
        self.assertFalse((self.target / 'hidden.md').exists())
        before = self.git(self.source, 'worktree', 'list', '--porcelain')
        for flags in ((), ('--reuse',)):
            self.assertNotEqual(self.invoke('new-work', *flags).returncode, 0)
        self.assertEqual(before, self.git(self.source, 'worktree', 'list', '--porcelain'))

    def test_reuse_reports_original_base_after_partial_fast_forward(self):
        self.assert_ok(self.invoke('new-work'))
        for line in ('one\n', 'two\n'):
            (self.target / 'skills/alpha/SKILL.md').write_text(line)
            self.git(self.target, 'commit', '-qam', line.strip())
        first = self.git(self.target, 'rev-parse', 'HEAD^').strip()
        self.git(self.source, 'merge', '--ff-only', first)
        self.git(self.source, 'worktree', 'remove', str(self.target))
        result = self.invoke('new-work', '--reuse')
        self.assert_ok(result)
        self.assertIn('baseEvidence=creation-reflog', result.stdout)
        self.assertIn(f'mergeBase={first}', result.stdout)
        self.git(self.source, 'worktree', 'remove', str(self.target))
        self.git(self.source, 'reflog', 'expire', '--expire=all', BRANCH)
        no_evidence = self.invoke('new-work', '--reuse')
        self.assertNotEqual(no_evidence.returncode, 0)
        self.assertFalse(self.target.exists())
        result = self.invoke('new-work', '--reuse', '--base-commit', self.base)
        self.assert_ok(result)
        self.assertIn('baseEvidence=flow-node', result.stdout)

    def test_invalid_baseline_and_slug_are_refused(self):
        self.git(self.source, 'branch', BRANCH)
        for slug in ('Bad', 'a' * 25, 'a--b', '/tmp', '-a', 'a-'):
            self.assertNotEqual(self.invoke(slug).returncode, 0, slug)
        result = self.invoke('new-work', '--reuse', '--base-commit', '1' * 40)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.target.exists())

    def test_sparse_failure_preserves_partial_checkout(self):
        real_git = subprocess.run(['which', 'git'], env=self.env, text=True, check=True,
                                  capture_output=True).stdout.strip()
        bin_dir = self.root / 'bin'
        bin_dir.mkdir()
        wrapper = bin_dir / 'git'
        wrapper.write_text(f'#!/bin/sh\nif [ "$3" = sparse-checkout ] && [ "$4" = set ]; then\n'
                           '  echo injected-sparse-failure >&2; exit 42\nfi\n'
                           f'exec "{real_git}" "$@"\n')
        wrapper.chmod(0o755)
        result = self.invoke('new-work', env={**self.env, 'PATH': f'{bin_dir}:{self.env["PATH"]}'})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('injected-sparse-failure', result.stderr)
        self.assertIn('sparse', result.stderr)
        self.assertIn(str(self.target), result.stderr)
        self.assertIn(BRANCH, self.git(self.source, 'worktree', 'list', '--porcelain'))
        self.assertTrue(self.target.exists())
        self.assertNotEqual(self.invoke('new-work', '--reuse').returncode, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
