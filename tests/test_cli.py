import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('gempro_cli', ROOT / 'gempro_cli.py')
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def fixture(code='int answer = 42;\n'):
    return {
        'content/math/main.tex': r'''
% \addtemplate{missing.cpp}
\templateentry{Base de \texttt{XOR}}{}{A {nested} description.}{math/xor.cpp}
\mintedentry{Configuração}{}{}{bash}{content/contest/.bashrc}
\addtemplate{math/other.cpp}
''',
        'content/math/xor.cpp': '#include <vector>\n// begin template //\n' + code
                                + '// end template //\nint main() {}\n',
        'content/math/other.cpp': '// begin template //\nvoid other() {}\n// end template //\n',
        'content/contest/.bashrc': 'c() { g++ "$1.cpp"; }\n',
        'content/math/unused.cpp': 'not a registered template',
    }


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo with spaces'
        self.cache = self.root / 'cache with spaces'
        self.write_source(fixture())

    def write_source(self, files):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

    def sync(self, force=False):
        with contextlib.redirect_stdout(io.StringIO()):
            cli.sync(self.cache, self.repo, 'main', force)

    def test_catalog_matches_printed_code_and_literal_files(self):
        entries = {e['id']: e for e in cli.catalog(fixture())}
        self.assertEqual(set(entries), {'math/xor.cpp', 'math/other.cpp', 'contest/.bashrc'})
        self.assertEqual(entries['math/xor.cpp']['title'], 'Base de XOR')
        self.assertEqual(entries['math/xor.cpp']['code'], 'int answer = 42;\n')
        self.assertEqual(entries['contest/.bashrc']['code'], fixture()['content/contest/.bashrc'])
        self.assertEqual(cli.arguments(r'{a \{b\}}{nested {text}}', 0, 2),
                         [r'a \{b\}', 'nested {text}'])

    def test_real_repository_catalog(self):
        files, _ = cli.local_source(ROOT)
        entries = {e['id']: e for e in cli.catalog(files)}
        self.assertGreater(len(entries), 120)
        for name in ('strings/hashing.cpp', 'dsa/gnu-extensions.cpp', 'contest/.bashrc',
                     'contest/.vimrc', 'contest/template.cpp', 'problems/lis-3d.cpp'):
            self.assertIn(name, entries)
        self.assertIn('struct H', entries['strings/hashing.cpp']['code'])
        self.assertNotIn('#include', entries['strings/hashing.cpp']['code'])
        self.assertNotIn('int main()', entries['graph/dijkstra.cpp']['code'])
        self.assertIn('#include <ext/rope>', entries['dsa/gnu-extensions.cpp']['code'])
        for name in ('problems/lis-3d.cpp', 'dsa/segtree.cpp', 'tree/tree-matching.cpp'):
            self.assertEqual(entries[name]['editions'], ['extended'])
        self.assertEqual(entries['strings/hashing.cpp']['editions'], ['compact', 'extended'])

    def test_edition_selection_and_preview(self):
        files = fixture()
        files['content/math/main.tex'] += r'''
\ifextended
  \ifextended\addtemplate{math/extra.cpp}\fi
\else
  \addtemplate{math/short.cpp}
\fi
'''
        files['content/math/extra.cpp'] = 'extra code\n'
        files['content/math/short.cpp'] = 'short code\n'
        self.write_source(files)
        self.sync()
        base = ['--templates-dir', str(self.cache)]
        for args in ([], ['-e'], ['pick', '--extended']):
            selected, other = ('extra', 'short') if args else ('short', 'extra')
            result = subprocess.CompletedProcess([], 0, f'math/{selected}.cpp\tTitle\n')
            with patch.object(cli.shutil, 'which', return_value='/fake'), \
                 patch.object(cli.subprocess, 'run', return_value=result) as run, \
                 patch.object(cli, 'clipboard') as copy, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(base + args), 0)
                copy.assert_called_once_with(selected + ' code\n')
            self.assertIn(selected + '.cpp', run.call_args.kwargs['input'])
            self.assertNotIn(other + '.cpp', run.call_args.kwargs['input'])
            cmd = run.call_args.args[0]
            preview = cmd[cmd.index('--preview') + 1].replace('{1}', selected)
            self.assertEqual(subprocess.check_output(preview, shell=True, text=True), selected + ' code\n')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(base + ['-e', 'list']), 0)
        self.assertIn('math/extra.cpp', out.getvalue())
        self.assertNotIn('math/short.cpp', out.getvalue())
        with patch.object(cli, 'clipboard') as copy, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(base + ['copy', 'extra']), 1)
            copy.assert_not_called()
            self.assertEqual(cli.main(base + ['copy', 'extra', '-e']), 0)
            copy.assert_called_once_with('extra code\n')

    def test_upgrade_old_index(self):
        self.sync()
        path = self.cache / cli.INDEX
        data = json.loads(path.read_text())
        data['version'] = 1
        for entry in data['templates']:
            del entry['editions']
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(cli.CliError, 'sync'):
            cli.lookup(self.cache, 'xor')
        self.sync()
        self.assertEqual(cli.lookup(self.cache, 'xor')['editions'], ['compact', 'extended'])

    def test_sync_updates_removes_stale_and_preserves_custom_files(self):
        self.sync()
        custom = self.cache / 'custom.cpp'
        custom.write_text('mine')
        self.write_source(fixture('int answer = 7;\n'))
        path = self.repo / 'content/math/main.tex'
        path.write_text(path.read_text().replace(r'\addtemplate{math/other.cpp}', ''))
        self.sync()
        self.assertEqual(cli.read_template(self.cache, 'xor')[1], 'int answer = 7;\n')
        self.assertFalse((self.cache / 'math/other.cpp').exists())
        self.assertEqual(custom.read_text(), 'mine')
        self.sync()  # Idempotent.
        self.assertEqual(len(cli.load_index(self.cache)['templates']), 2)

    def test_edited_templates_require_force_before_any_writes(self):
        self.sync()
        edited = self.cache / 'math/xor.cpp'
        edited.write_text('local changes')
        before = (self.cache / cli.INDEX).read_bytes()
        self.write_source(fixture('new content\n'))
        with self.assertRaisesRegex(cli.CliError, 'Local changes'):
            self.sync()
        self.assertEqual(edited.read_text(), 'local changes')
        self.assertEqual((self.cache / cli.INDEX).read_bytes(), before)
        self.sync(force=True)
        self.assertEqual(edited.read_text(), 'new content\n')

    def test_invalid_source_leaves_cache_intact(self):
        self.sync()
        before = (self.cache / cli.INDEX).read_bytes()
        self.write_source(fixture('// begin template //\n'))
        with self.assertRaisesRegex(cli.CliError, 'markers'):
            self.sync()
        self.assertEqual((self.cache / cli.INDEX).read_bytes(), before)
        self.assertEqual(cli.read_template(self.cache, 'xor')[1], 'int answer = 42;\n')

    def test_cache_symlink_cannot_overwrite_external_file(self):
        self.cache.mkdir()
        external = self.root / 'outside'
        external.mkdir()
        (external / 'xor.cpp').write_text('keep')
        (self.cache / 'math').symlink_to(external, target_is_directory=True)
        with self.assertRaisesRegex(cli.CliError, 'escapes'):
            self.sync(force=True)
        self.assertEqual((external / 'xor.cpp').read_text(), 'keep')

    def test_invalid_index_and_unknown_template_errors(self):
        with self.assertRaisesRegex(cli.CliError, 'sync'):
            cli.lookup(self.cache, 'xor')
        self.sync()
        with self.assertRaisesRegex(cli.CliError, 'Unknown template'):
            cli.lookup(self.cache, 'nope')
        path = self.cache / cli.INDEX
        data = json.loads(path.read_text())
        data['templates'][0]['id'] = '../outside.cpp'
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(cli.CliError, 'Invalid template path'):
            cli.lookup(self.cache, 'xor')

    def test_ambiguous_basename_requires_category(self):
        files = fixture()
        files['content/math/main.tex'] += '\n\\addtemplate{graph/xor.cpp}\n'
        files['content/graph/xor.cpp'] = 'other xor\n'
        self.write_source(files)
        self.sync()
        with self.assertRaisesRegex(cli.CliError, 'Ambiguous'):
            cli.lookup(self.cache, 'xor')
        self.assertEqual(cli.lookup(self.cache, 'math/xor.cpp')['id'], 'math/xor.cpp')

    def archive(self, files, symlink=False):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode='w:gz') as archive:
            for name, text in files.items():
                info = tarfile.TarInfo('repo-main/' + name)
                encoded = text.encode()
                info.size = len(encoded)
                if symlink:
                    info.type = tarfile.SYMTYPE
                    info.linkname = '/etc/passwd'
                archive.addfile(info, io.BytesIO(encoded))
        return data.getvalue()

    def test_remote_sync_uses_archive_without_extracting_files(self):
        with patch.object(cli.urllib.request, 'urlopen', return_value=io.BytesIO(self.archive(fixture()))) as get:
            with contextlib.redirect_stdout(io.StringIO()):
                cli.sync(self.cache, None, 'feature/test')
        self.assertIn('feature%2Ftest', get.call_args.args[0].full_url)
        self.assertEqual(cli.read_template(self.cache, 'xor')[1], 'int answer = 42;\n')
        with self.assertRaises(cli.CliError):
            cli.archive_source(self.archive({'content/../../bad.cpp': 'bad'}))
        with self.assertRaises(cli.CliError):
            cli.archive_source(self.archive({'content/math/a.cpp': 'bad'}, symlink=True))

    def test_clipboard_fallback_preserves_exact_utf8(self):
        text = 'ação\n\tint x;\n'
        results = [subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]
        with patch.dict(os.environ, {'WAYLAND_DISPLAY': 'wayland-0', 'DISPLAY': ':0'}, clear=True), \
             patch.object(cli.sys, 'platform', 'linux'), \
             patch.object(cli.shutil, 'which', return_value='/fake'), \
             patch.object(cli.subprocess, 'run', side_effect=results) as run:
            cli.clipboard(text)
        self.assertEqual(run.call_args_list[0].args[0], ['wl-copy'])
        self.assertEqual(run.call_args.args[0], ['xclip', '-selection', 'clipboard'])
        self.assertEqual(run.call_args.kwargs['input'], text.encode('utf-8'))

    @unittest.skipUnless(hasattr(os, 'fork'), 'forking clipboard owner')
    def test_background_clipboard_owner_does_not_hold_copy_open(self):
        bindir = self.root / 'bin'
        bindir.mkdir()
        for name, display in [('wl-copy', {'WAYLAND_DISPLAY': 'test'}),
                              ('xclip', {'DISPLAY': ':0'})]:
            with self.subTest(backend=name):
                output = self.root / (name + '.copied')
                release = self.root / (name + '.release')
                executable = bindir / name
                executable.write_text(f'''#!{sys.executable}
import os, sys, time
from pathlib import Path
Path({str(output)!r}).write_bytes(sys.stdin.buffer.read())
if os.fork():
    os._exit(0)
# Keep the parent's output descriptors open, like a clipboard daemon.
deadline = time.monotonic() + 15
while not Path({str(release)!r}).exists() and time.monotonic() < deadline:
    time.sleep(0.01)
os._exit(0)
''')
                executable.chmod(0o755)
                try:
                    with patch.dict(os.environ, dict(display, PATH=str(bindir)), clear=True), \
                         patch.object(cli.sys, 'platform', 'linux'):
                        start = time.monotonic()
                        cli.clipboard('ação\n\tint x;\n')
                        self.assertLess(time.monotonic() - start, 2)
                    self.assertEqual(output.read_bytes(), 'ação\n\tint x;\n'.encode())
                finally:
                    release.touch()

    def test_clipboard_error_and_wsl_encoding(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(cli.sys, 'platform', 'linux'):
            with self.assertRaisesRegex(cli.CliError, 'gempro-notebook show'):
                cli.clipboard('code')
        with patch.dict(os.environ, {'WSL_DISTRO_NAME': 'test'}, clear=True), \
             patch.object(cli.shutil, 'which', return_value='/fake'), \
             patch.object(cli.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run:
            cli.clipboard('ação\n')
        self.assertEqual(run.call_args.kwargs['input'], 'ação\n'.encode('utf-16le'))

    @unittest.skipUnless(os.name == "posix", "POSIX clipboard stub")
    def test_copy_command_sends_exact_code_to_clipboard_executable(self):
        self.sync()
        bindir = self.root / 'bin'
        bindir.mkdir()
        for name in ('wl-copy', 'pbcopy', 'xclip', 'xsel'):
            executable = bindir / name
            executable.write_text('#!/bin/sh\n/bin/cat > "$GEMPRO_TEST_CLIPBOARD"\n')
            executable.chmod(0o755)
        output = self.root / 'clipboard'
        env = dict(os.environ, PATH=str(bindir) + os.pathsep + os.environ.get('PATH', ''),
                   WAYLAND_DISPLAY='test', GEMPRO_TEST_CLIPBOARD=str(output))
        result = subprocess.run(
            [sys.executable, str(ROOT / 'gempro_cli.py'), '--templates-dir', str(self.cache),
             'copy', 'xor'], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertIn('Copied math/xor.cpp', result.stderr)
        self.assertEqual(output.read_bytes(), b'int answer = 42;\n')

    def test_picker_preview_quoting_print_and_cancel(self):
        self.sync()
        result = subprocess.CompletedProcess([], 0, 'math/xor.cpp\tBase de XOR\n')
        with patch.object(cli.shutil, 'which', return_value='/fake'), \
             patch.object(cli.subprocess, 'run', return_value=result) as run, \
             patch.object(cli, 'clipboard') as copy, contextlib.redirect_stdout(io.StringIO()) as out:
            cli.pick(self.cache, 'xor', stdout=True)
        self.assertEqual(out.getvalue(), 'int answer = 42;\n')
        copy.assert_not_called()
        args = run.call_args.args[0]
        preview = args[args.index('--preview') + 1].replace('{1}', "'math/xor.cpp'")
        actual = subprocess.run(preview, shell=True, capture_output=True, text=True)
        self.assertEqual(actual.returncode, 0, actual.stderr)
        self.assertEqual(actual.stdout, out.getvalue())
        with patch.object(cli.shutil, 'which', return_value='/fake'), \
             patch.object(cli.subprocess, 'run', return_value=subprocess.CompletedProcess([], 130, '')), \
             patch.object(cli, 'clipboard') as copy:
            cli.pick(self.cache, '')
            copy.assert_not_called()

    def test_cli_sync_list_show_and_error_exit_codes(self):
        command = [sys.executable, str(ROOT / 'gempro_cli.py'), '--templates-dir', str(self.cache)]
        result = subprocess.run(command + ['sync', '--source', str(self.repo)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = subprocess.run(command + ['list', 'configuracao'], capture_output=True, text=True)
        self.assertIn('contest/.bashrc', result.stdout)
        result = subprocess.run(command + ['show', 'xor'], capture_output=True, text=True)
        self.assertEqual(result.stdout, 'int answer = 42;\n')
        result = subprocess.run(command + ['show', 'not-found'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
