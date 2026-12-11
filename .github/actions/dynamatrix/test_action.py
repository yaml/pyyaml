"""Local regression checks for the dynamatrix composite action.

Uses only synthetic YAML and a local Bash process; no GitHub token or API.
Run: python -m unittest discover -s .github/actions/dynamatrix -p test_action.py
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

HERE = Path(__file__).resolve().parent
EXPRESSION = '${{ inputs.matrix_yaml }}'


def find_bash():
    if sys.platform == 'win32':
        git = shutil.which('git')
        if git:
            bash = Path(git).parent.parent / 'bin' / 'bash.exe'
            if bash.is_file():
                return str(bash)
    return shutil.which('bash')


class TestMatrixAction(unittest.TestCase):
    def run_action(self, matrix, with_space=False):
        bash = find_bash()
        if not bash:
            self.skipTest('Bash unavailable')
        step = yaml.safe_load((HERE / 'action.yml').read_text(encoding='utf-8'))['runs']['steps'][0]
        with tempfile.TemporaryDirectory(prefix='dynamatrix-') as name:
            root = Path(name)
            action_dir = root / ('action with spaces' if with_space else 'action')
            action_dir.mkdir()
            shutil.copyfile(HERE / 'matrix_yaml_to_json.py', action_dir / 'matrix_yaml_to_json.py')
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            # Git for Windows may not expose python3; use this local test shim.
            shim = bin_dir / 'python3'
            shim.write_text('#!/bin/sh\nexec "$TEST_PYTHON" "$@"\n', encoding='utf-8', newline='\n')
            shim.chmod(0o755)
            output = root / 'output.txt'
            env = dict(os.environ, GITHUB_ACTION_PATH=action_dir.as_posix(),
                       GITHUB_OUTPUT=output.as_posix(), TEST_PYTHON=Path(sys.executable).as_posix(),
                       PATH=str(bin_dir) + os.pathsep + os.environ['PATH'],
                       DYNAMATRIX_LITERAL_MARKER='expanded-not-literal', PYTHONUTF8='1')
            for key, value in step.get('env', {}).items():
                env[key] = value.replace(EXPRESSION, matrix)
            # Model GitHub expression substitution in the step without running a workflow.
            script = step['run'].replace(EXPRESSION, matrix)
            result = subprocess.run([bash, '--noprofile', '--norc', '-e', '-o', 'pipefail', '-c', script], env=env,
                                    capture_output=True, text=True, encoding='utf-8', timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = output.read_text(encoding='utf-8').splitlines()
            return json.loads(lines[1]), json.loads(lines[4])

    def test_literal_dollar_text_is_preserved(self):
        data, skipped = self.run_action('include:\n- name: "$DYNAMATRIX_LITERAL_MARKER"\n')
        self.assertEqual(data, {'include': [{'name': '$DYNAMATRIX_LITERAL_MARKER'}]})
        self.assertEqual(skipped, [])

    def test_matrix_filtering(self):
        data, skipped = self.run_action('include:\n- name: keep\n- name: drop\n  omit: true\n- name: keep-too\n  omit: false\n')
        self.assertEqual(data, {'include': [{'name': 'keep'}, {'name': 'keep-too'}]})
        self.assertEqual(skipped, [{'name': 'drop'}])

    def test_action_path_with_spaces(self):
        data, _ = self.run_action('include: [{name: keep}]\n', with_space=True)
        self.assertEqual(data, {'include': [{'name': 'keep'}]})

    def test_multiline_unicode_and_backslashes(self):
        matrix = "include:\n- name: 'café \\ folder'\n  note: |-\n    first\n    second\n"
        data, _ = self.run_action(matrix)
        self.assertEqual(data, {'include': [{'name': 'café \\ folder', 'note': 'first\nsecond'}]})

    def test_existing_workflow_matrices(self):
        workflow = yaml.safe_load((HERE.parent.parent / 'workflows' / 'ci.yaml').read_text(encoding='utf-8'))
        matrices = [step['with']['matrix_yaml']
                    for job in workflow['jobs'].values()
                    for step in job.get('steps', [])
                    if step.get('uses') == './.github/actions/dynamatrix']
        self.assertEqual(len(matrices), 4)
        for index, raw in enumerate(matrices):
            for skip_redundant, skip_slow in ((False, False), (True, True), (False, True), (True, False)):
                with self.subTest(matrix=index, skip_redundant=skip_redundant, skip_slow=skip_slow):
                    text = raw.replace('${{ env.skip_ci_redundant_jobs || env.skip_slow_jobs }}',
                                       str(skip_redundant or skip_slow).lower())
                    text = text.replace('${{ env.skip_ci_redundant_jobs }}', str(skip_redundant).lower())
                    text = text.replace('${{ env.skip_slow_jobs }}', str(skip_slow).lower())
                    self.assertNotIn('${{', text)
                    entries = yaml.safe_load(text)['include']
                    expected, removed = [], []
                    for original in entries:
                        entry = dict(original)
                        (removed if entry.pop('omit', False) else expected).append(entry)
                    actual, skipped = self.run_action(text)
                    self.assertEqual(actual, {'include': expected})
                    self.assertEqual(skipped, removed)
