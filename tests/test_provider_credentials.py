from __future__ import annotations

import importlib.util
import os
import pathlib
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]


@unittest.skipIf(
    importlib.util.find_spec('providers') is None,
    'Hermes providers package is not importable; set PYTHONPATH to a hermes-agent checkout',
)
class LocalShimCredentialTests(unittest.TestCase):
    """The shim ignores the API key, so a launch path without it must still resolve."""

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = mock.patch.dict(os.environ, {'HERMES_HOME': home.name, 'CLAUDE_CODE_CLI_AUTOSTART': '0'})
        env.start()
        self.addCleanup(env.stop)
        for name in ('CLAUDE_CODE_CLI_API_KEY', 'CLAUDE_CODE_CLI_BASE_URL', 'CLAUDE_CODE_CLI_PORT'):
            os.environ.pop(name, None)
        spec = importlib.util.spec_from_file_location('_ccc_profile_under_test', REPO / '__init__.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.profile = module.claude_code_cli

    def base_url(self, env_url=''):
        return self.profile.runtime_base_url(api_key='unused', default=self.profile.base_url, env_url=env_url)

    def test_resolves_a_placeholder_when_no_key_is_configured(self):
        resolved = self.profile.resolve_api_key_secret()
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved[1], 'local-shim-default')
        self.assertGreaterEqual(len(resolved[0]), 4)

    def test_configured_key_wins(self):
        os.environ['CLAUDE_CODE_CLI_API_KEY'] = 'configured-value'
        self.assertEqual(
            self.profile.resolve_api_key_secret(),
            ('configured-value', 'CLAUDE_CODE_CLI_API_KEY'),
        )

    def test_base_url_follows_the_shim_port(self):
        os.environ['CLAUDE_CODE_CLI_PORT'] = '8770'
        self.assertEqual(self.base_url(), 'http://127.0.0.1:8770/v1')

    def test_explicit_base_url_wins_over_port(self):
        os.environ['CLAUDE_CODE_CLI_PORT'] = '8770'
        self.assertEqual(self.base_url('http://127.0.0.1:9000/v1/'), 'http://127.0.0.1:9000/v1')

    def test_base_url_without_port_is_the_default(self):
        self.assertEqual(self.base_url(), 'http://127.0.0.1:8765/v1')


if __name__ == '__main__':
    unittest.main()
