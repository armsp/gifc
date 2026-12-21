import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from gifc import __main__ as cli


class CreateGistFilenameTests(unittest.TestCase):
    def invoke(self, *args):
        with patch.object(sys, 'argv', ['gifc', 'create', *args]):
            with self.assertRaises(SystemExit) as exit_status:
                cli.main()
        return exit_status.exception.code

    def test_create_from_file_uses_basename_unless_overridden(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'release notes.md'
            source.write_text('Changes for this release.', encoding='utf-8')
            for options, name in [
                ([], 'release notes.md'),
                (['--gh_file', 'renamed.md'], 'renamed.md'),
            ]:
                with self.subTest(options=options):
                    with patch.object(
                        cli, 'get_config_details', return_value='fixture'
                    ):
                        with patch.object(cli.requests, 'Session') as session:
                            post = session.return_value.post
                            post.return_value.status_code = 201
                            post.return_value.json.return_value = {'id': 'test-gist'}
                            with contextlib.redirect_stdout(io.StringIO()):
                                result = self.invoke('-f', str(source), *options)
                            self.assertIsNone(result)
                            post.assert_called_once_with(
                                'https://api.github.com/gists',
                                json={'files': {
                                    name: {'content': 'Changes for this release.'}
                                }},
                            )

    def test_create_without_a_local_file_still_requires_a_name(self):
        for options in [('-m', 'Notes'), ('-i',), ()]:
            with self.subTest(options=options):
                errors = io.StringIO()
                with patch.object(cli.requests, 'Session') as session:
                    with contextlib.redirect_stderr(errors):
                        self.assertEqual(self.invoke(*options), 2)
                    session.assert_not_called()
                self.assertIn('--gh_file', errors.getvalue())
