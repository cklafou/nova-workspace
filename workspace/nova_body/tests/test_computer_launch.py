# Last updated: 2026-10-05 21:27:11
# @nova: Isolated regression tests for guest desktop routing and honest process/window launch verification.
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

BODY = Path(__file__).resolve().parents[1]
if str(BODY) not in sys.path:
    sys.path.insert(0, str(BODY))
from nova.acting.computer.backends import nova_desktop_command
from nova.acting.computer.hands import Hands; from nova.acting.computer.hands import _launch_probe
from nova.acting.computer import tools


class LaunchProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'logs').mkdir()

    def run_probe(self, *, code=None, window_pid=None, before=False, process_name='firefox', display_ok=True, executable=None, before_error=False):
        owner = window_pid or 321
        proc_dir = self.root / str(owner)
        proc_dir.mkdir()
        (proc_dir / 'status').write_text('Name:\t'+process_name+'\nPPid:\t1\n')
        application = self.root / 'application'
        application.mkdir()
        for name in ('firefox', 'firefox-bin', 'unrelated'):
            (application / name).write_text('fixture executable: ' + name)
        executable = executable or (process_name if process_name in {'firefox', 'firefox-bin'} else 'unrelated')
        if executable != 'unreadable':
            os.link(application / executable, proc_dir / 'exe')
        count = 0
        def run(argv, **kwargs):
            nonlocal count
            out, err, rc = '', '', 0
            if argv[1] == 'getdisplaygeometry':
                out = '1600 900' if display_ok else ''
                err = '' if display_ok else 'Authorization required; cannot open display :1'
                rc = 0 if display_ok else 1
            elif argv[1] == 'search':
                count += 1
                visible = window_pid is not None and (before or count > 1)
                out, rc = ('900', 0) if visible else ('', 1)
                if count == 1 and before_error:
                    out, err, rc = '', 'Cannot enumerate windows', 2
            elif argv[1] == 'getwindowname':
                out = 'Example browser window'
            elif argv[1] == 'getwindowpid':
                out = str(window_pid)
            return types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)
        process = types.SimpleNamespace(pid=321, returncode=code, poll=lambda:code)
        def popen(argv, **kwargs):
            kwargs['stdout'].write(b'launcher output\n');kwargs['stdout'].flush()
            kwargs['stderr'].write(b'Snap diagnostic preserved\n');kwargs['stderr'].flush()
            return process
        original_stat = Path.stat
        def fixture_stat(path, *a, **kw):
            if path == Path('/proc') / str(owner) / 'exe':
                path = proc_dir / 'exe'
            return original_stat(path, *a, **kw)
        with patch('subprocess.run', side_effect=run), patch('subprocess.Popen', side_effect=popen) as spawn, \
             patch('tempfile.mkdtemp', return_value=str(self.root/'logs')), \
             patch.object(Path, 'iterdir', return_value=iter([proc_dir])), \
             patch('shutil.which', return_value=str(application / 'firefox')), \
             patch.object(Path, 'stat', fixture_stat), \
             patch('signal.signal'):
            result = _launch_probe(['firefox', '--new-window', 'https://example.com'], 0)
        return result, spawn

    def test_display_authentication_failure_never_launches(self):
        result, spawn = self.run_probe(display_ok=False)
        self.assertEqual(result['status'], 'failed')
        self.assertIn('Authorization required', result['stderr'])
        spawn.assert_not_called()

    def test_browser_error_retains_stderr_and_nonzero_exit(self):
        result, _ = self.run_probe(code=1)
        self.assertEqual((result['status'], result['exit_code']), ('failed', 1))
        self.assertIn('Snap diagnostic', result['stderr'])
        self.assertTrue(Path(result['log_paths']['stderr']).is_file())

    def test_exit_zero_echo_without_window_is_unknown(self):
        result, _ = self.run_probe(code=0)
        self.assertEqual(result['status'], 'unknown')
        self.assertFalse(result['page_verified'])

    def test_running_process_without_window_is_unknown(self):
        result, _ = self.run_probe(code=None)
        self.assertEqual(result['status'], 'unknown')
        self.assertTrue(result['process_running'])

    def test_own_live_window_confirms_only_window_not_page_or_playback(self):
        result, _ = self.run_probe(code=None, window_pid=321)
        self.assertEqual(result['status'], 'succeeded')
        self.assertEqual(result['windows'][0]['pid'], 321)
        self.assertFalse(result['page_verified'])
        self.assertFalse(result['playback_verified'])

    def test_unrelated_window_is_not_launch_success(self):
        result, _ = self.run_probe(code=None, window_pid=999, process_name='other-app')
        self.assertEqual(result['status'], 'unknown')

    def test_snap_mount_process_is_not_browser_success(self):
        result, _ = self.run_probe(code=0, window_pid=999, process_name='snapfuse')
        self.assertEqual(result['status'], 'unknown')

    def test_new_window_owned_by_existing_browser_accepts_handoff(self):
        result, _ = self.run_probe(code=0, window_pid=999)
        self.assertEqual(result['status'], 'succeeded')
        self.assertFalse(result['process_running'])
        self.assertTrue(result['window_processes_running'])

    def test_firefox_bin_handoff_matches_exact_adjacent_binary(self):
        result, _ = self.run_probe(code=0, window_pid=999, process_name='firefox-bin')
        self.assertEqual(result['status'], 'succeeded')
        self.assertFalse(result['page_verified'])

    def test_mutable_process_name_does_not_prevent_exact_binary_handoff(self):
        result, _ = self.run_probe(code=0, window_pid=999, process_name='MainThread', executable='firefox-bin')
        self.assertEqual(result['status'], 'succeeded')

    def test_matching_process_name_with_different_binary_is_not_accepted(self):
        result, _ = self.run_probe(code=0, window_pid=999, process_name='firefox', executable='unrelated')
        self.assertEqual(result['status'], 'unknown')

    def test_unreadable_executable_identity_does_not_guess_from_name(self):
        result, _ = self.run_probe(code=0, window_pid=999, process_name='firefox-bin', executable='unreadable')
        self.assertEqual(result['status'], 'unknown')

    def test_preexisting_browser_window_cannot_prove_new_launch(self):
        result, _ = self.run_probe(code=0, window_pid=999, before=True)
        self.assertEqual(result['status'], 'unknown')


    def test_failed_initial_window_probe_cannot_certify_an_existing_browser(self):
        result, _ = self.run_probe(code=0, window_pid=999, before=True, before_error=True)
        self.assertEqual(result['status'], 'unknown')
        self.assertIn('Cannot enumerate', result['window_probe_error'])

    def test_warning_lines_do_not_discard_the_verifier_result(self):
        h = Hands.__new__(Hands)
        h.display = ':1'
        result = {'status':'succeeded','windows':[{'id':'123'}],'stderr':''}
        h._run = Mock(return_value=(0, 'profile warning\nNOVA_LAUNCH_RESULT:'+json.dumps(result)+'\ninterop warning'))
        answer = h.launch('firefox', wait=0)
        self.assertEqual(answer['status'], 'succeeded')
        self.assertIn('profile warning', answer['verifier_diagnostics'])
        self.assertIn('interop warning', answer['verifier_diagnostics'])


class DesktopContractTests(unittest.TestCase):
    def setUp(self):
        self.pc = types.SimpleNamespace(bash=Mock(), backend=types.SimpleNamespace(name='fixture'))
        self.hands = Hands(self.pc)

    def test_invalid_launch_inputs_do_not_execute(self):
        for command, wait in [(None, 3), ('', 3), ('firefox', float('nan')), ('firefox', 21),
                              ('cmd.exe /c start anything', 3), ('firefox ; echo launched', 3)]:
            with self.subTest(command=command, wait=wait):
                self.assertEqual(self.hands.launch(command, wait)['status'], 'failed')
        self.pc.bash.assert_not_called()

    def test_bad_url_and_browser_do_not_execute(self):
        for url, browser in [('file:///tmp/private', 'firefox'), ('https://example.com', 'cmd.exe')]:
            self.assertEqual(self.hands.open_url(url, browser)['status'], 'failed')
        self.pc.bash.assert_not_called()

    def test_backend_transport_failure_does_not_become_launch_success(self):
        self.pc.bash.return_value = (124, 'guest command timed out')
        result = self.hands.launch('firefox')
        self.assertEqual(result['status'], 'timed_out')
        self.assertIn('timed out', result['stderr'])

    def test_browser_url_is_passed_as_one_literal_argument(self):
        with patch.object(self.hands, 'launch', return_value={'status':'unknown'}) as launch:
            url = 'https://example.com/?q=a&value=$(oops)'
            result = self.hands.open_url(url, wait=1)
        import shlex
        self.assertEqual(shlex.split(launch.call_args.args[0]), ['firefox', '--new-window', url])
        self.assertFalse(result['page_verified'])

    def test_real_shell_defaults_align_with_hands_and_explicit_override_survives(self):
        bash = shutil.which('bash')
        if os.name == 'nt':
            candidate = Path('C:/Program Files/Git/bin/bash.exe')
            bash = str(candidate) if candidate.is_file() else None
        if not bash:
            self.skipTest('Disposable shell interpreter unavailable')
        env = dict(os.environ, DISPLAY=':0', WAYLAND_DISPLAY='wayland-0', XAUTHORITY='/wrong')
        script = nova_desktop_command("printf '%s|%s|%s' \"$DISPLAY\" \"$XAUTHORITY\" \"${WAYLAND_DISPLAY-unset}\"")
        result = subprocess.run([bash, '-c', script], env=env, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, ':1|/home/nova/.Xauthority|unset')
        explicit = subprocess.run([bash, '-c', nova_desktop_command('export DISPLAY=:0; printf %s "$DISPLAY"')],
                                  env=env, capture_output=True, text=True, timeout=5)
        self.assertEqual(explicit.stdout, ':0')
        with tempfile.TemporaryDirectory() as td:
            local_bin = Path(td) / '.local/bin'
            local_bin.mkdir(parents=True)
            executable = local_bin / 'nova-browser-fixture'
            executable.write_text('#!/bin/sh\nprintf local-browser', encoding='utf-8')
            if os.name != 'nt':
                executable.chmod(0o755)
            home_env = dict(env, HOME=Path(td).as_posix())
            command = nova_desktop_command(nova_desktop_command('nova-browser-fixture'))
            resolved = subprocess.run([bash, '-c', command], env=home_env,
                                      capture_output=True, text=True, timeout=5)
            self.assertEqual(resolved.returncode, 0, resolved.stderr)
            self.assertEqual(resolved.stdout, 'local-browser')

    def test_tool_preserves_unknown_launch_and_diagnostics(self):
        probe = {'status':'unknown','exit_code':0,'stdout':'wrapper exited','stderr':'diagnostic',
                 'message':'no matching window'}
        fake_router = types.SimpleNamespace(_catastrophic=lambda _:None, _sealed_cmd=lambda _:None)
        with patch.object(tools, 'NovaComputer', return_value=self.pc), \
             patch.object(tools, 'Hands', return_value=self.hands), \
             patch.object(tools, 'handoff', return_value={'owner':'nova'}), \
             patch('nova.acting.computer.session.ensure', return_value=None), \
             patch.object(self.hands, 'launch', return_value=probe), \
             patch.dict(sys.modules, {'nova.acting.tool_router':fake_router}):
            result = tools.call('computer_action', {'action':'launch','parameters':{'command':'firefox'}})
        self.assertIsNone(result.ok)
        self.assertEqual(result.stderr, 'diagnostic')
        self.assertEqual(result.environment['display'], ':1')

    def test_human_handoff_blocks_launch_without_running_it(self):
        with patch.object(tools, 'NovaComputer', return_value=self.pc), \
             patch.object(tools, 'Hands', return_value=self.hands), \
             patch.object(tools, 'handoff', return_value={'owner':'human'}), \
             patch('nova.acting.computer.session.ensure', return_value=None), \
             patch.object(self.hands, 'launch') as launch:
            result = tools.call('computer_action', {'action':'launch','parameters':{'command':'firefox'}})
        self.assertEqual(result.status, 'refused')
        launch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
