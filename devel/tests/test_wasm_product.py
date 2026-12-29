from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wasm_product


class ProductTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bundle = Path(tmp.name)
        (self.bundle / 'receipt.json').write_text('{}')
        self.cache = Mock(PACKAGE_FILES=('rhwp.js', 'rhwp_bg.wasm'))
        self.cache.identity.return_value = {'tree': 'inputs'}
        self.cache.key_for.return_value = 'expected'
        self.cache.files_in.return_value = {'build.json': 'a', 'pkg/rhwp.js': 'b', 'pkg/rhwp_bg.wasm': 'c'}
        self.data = dict(ref='refs/heads/main', event='push', source_sha='a' * 40, run_id='1',
                         key='expected', identity={'tree': 'inputs'}, files=dict(self.cache.files_in.return_value))
        self.cache.read_json.return_value = self.data

    def test_production_events_require_release_verification(self):
        for event in ('schedule', 'push', 'workflow_dispatch'):
            self.data['event'] = event
            self.assertEqual(wasm_product.validate(self.cache, self.bundle), ('a' * 40, '1'))
            self.cache.verify_wasm.assert_called_with(self.bundle / 'build.json', [self.bundle / 'pkg'], 'a' * 40)

    def test_reject_wrong_producer_or_inputs(self):
        for change in (dict(event='pull_request'), dict(ref='refs/heads/dev'), dict(pr_number=42),
                       dict(source_sha='bad'), dict(identity={'tree': 'other'}), dict(key='different')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.cache.read_json.return_value = {**self.data, **change}
                wasm_product.validate(self.cache, self.bundle)

    def test_reject_tampered_and_unexpected_files(self):
        self.data['files']['pkg/rhwp.js'] = 'changed'
        with self.assertRaises(ValueError):
            wasm_product.validate(self.cache, self.bundle)
        self.cache.files_in.return_value = self.data['files']
        self.data['files']['pkg/unexpected'] = 'extra'
        with self.assertRaises(ValueError):
            wasm_product.validate(self.cache, self.bundle)
