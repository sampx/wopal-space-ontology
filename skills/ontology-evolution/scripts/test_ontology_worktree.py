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

    def test_create_and_reuse_preserve_dirty_registered_checkout(self):
        skill = self.source / 'skills/alpha/SKILL.md'
        skill.write_text('staged edit\n')
        self.git(self.source, 'add', '--', 'skills/alpha/SKILL.md')
        skill.write_text('unstaged edit\n')
        staged = self.source / 'skills/alpha/staged.md'
        staged.write_text('staged addition\n')
        self.git(self.source, 'add', '--', 'skills/alpha/staged.md')
        draft = self.source / 'skills/alpha/draft.md'
        draft.write_text('untracked draft\n')
        (self.source / '.gitignore').unlink()
        status = self.git(self.source, 'status', '--porcelain=v1', '--untracked-files=all')
        index = Path(self.git(self.source, 'rev-parse', '--path-format=absolute',
                              '--git-path', 'index').strip())
        patterns = Path(self.git(self.source, 'rev-parse', '--path-format=absolute',
                                 '--git-path', 'info/sparse-checkout').strip())
        index_before = index.read_bytes()
        patterns_before = patterns.read_bytes()

        for flags in ((), ('--reuse',)):
            with self.subTest(flags=flags):
                self.assert_ok(self.invoke('new-work', *flags))
                self.assertEqual(index.read_bytes(), index_before)
                self.assertEqual(patterns.read_bytes(), patterns_before)
                self.assertEqual(skill.read_text(), 'unstaged edit\n')
                self.assertEqual(staged.read_text(), 'staged addition\n')
                self.assertEqual(draft.read_text(), 'untracked draft\n')
                self.assertFalse((self.source / '.gitignore').exists())
                self.assertEqual(self.git(self.source, 'show', ':skills/alpha/SKILL.md'),
                                 'staged edit\n')
                self.assertEqual(self.git(self.source, 'status', '--porcelain=v1',
                                          '--untracked-files=all'), status)
                self.assertEqual(self.git(self.source, 'rev-parse', 'HEAD').strip(), self.base)
                self.assertEqual((self.target / 'skills/alpha/SKILL.md').read_text(), 'sample\n')
                self.assertEqual((self.target / '.gitignore').read_text(), 'sample\n')
                self.assertFalse((self.target / 'skills/alpha/staged.md').exists())
                self.assertFalse((self.target / 'skills/alpha/draft.md').exists())
                self.assertFalse((self.target / 'hidden.md').exists())
                self.assertEqual(self.git(self.target, 'status', '--porcelain=v1'), '')
                self.git(self.source, 'worktree', 'remove', str(self.target))
                index_before = index.read_bytes()

    def test_staged_deletion_does_not_block_creation(self):
        self.git(self.source, 'rm', '--', 'skills/alpha/SKILL.md')
        before = self.git(self.source, 'diff', '--cached', '--name-status')
        self.assertEqual(before, 'D\tskills/alpha/SKILL.md\n')
        self.assert_ok(self.invoke('new-work'))
        self.assertEqual(self.git(self.source, 'diff', '--cached', '--name-status'), before)
        self.assertFalse((self.source / 'skills/alpha/SKILL.md').exists())
        self.assertEqual((self.target / 'skills/alpha/SKILL.md').read_text(), 'sample\n')
        self.assertEqual(self.git(self.target, 'status', '--porcelain=v1'), '')

    def test_unfinished_operation_and_invalid_sparse_config_are_refused(self):
        merge_head = Path(self.git(self.source, 'rev-parse', '--path-format=absolute',
                                   '--git-path', 'MERGE_HEAD').strip())
        merge_head.write_text(self.base + '\n')
        result = self.invoke('new-work')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unfinished Git operation: MERGE_HEAD', result.stderr)
        self.assertEqual(merge_head.read_text(), self.base + '\n')
        self.assertFalse(self.target.exists())
        self.assertEqual(self.git(self.source, 'branch', '--list', BRANCH), '')
        merge_head.unlink()
        self.git(self.source, 'config', '--worktree', 'core.sparseCheckoutCone', 'true')
        result = self.invoke('new-work')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('non-cone sparse checkout', result.stderr)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.git(self.source, 'branch', '--list', BRANCH), '')

    def test_unmerged_index_without_merge_head_is_refused(self):
        path = 'skills/alpha/SKILL.md'
        blob = self.git(self.source, 'rev-parse', f'HEAD:{path}').strip()
        records = f'0 {"0" * 40}\t{path}\n100644 {blob} 2\t{path}\n'
        subprocess.run(['git', '-C', str(self.source), 'update-index', '--index-info'],
                       input=records, text=True, check=True, env=self.env)
        before = self.git(self.source, 'ls-files', '--unmerged')
        self.assertTrue(before)
        result = self.invoke('new-work')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unresolved index conflicts', result.stderr)
        self.assertEqual(self.git(self.source, 'ls-files', '--unmerged'), before)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.git(self.source, 'branch', '--list', BRANCH), '')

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
