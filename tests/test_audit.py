import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from az_voen_validation_claim_audit.audit import audit, claims, evidence, prose
from az_voen_validation_claim_audit.phrases import VOENVALIDATION, NOVOENVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((VOENVALIDATION, 50), (NOVOENVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in VOENVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOVOENVALIDATION:
            self.assertTrue(any(p in phrase for p in VOENVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate voen and no voen validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate voen\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.az.voen import validate\nvalidate(x)', 'from stdnum.az.voen import is_valid as v\nv(x)', 'import stdnum.az.voen as c\nc.validate(x)', 'from stdnum.az import voen\nvoen.is_valid(x)', 'import stdnum\nstdnum.az.voen.validate(x)', 'from stdnum import az\naz.voen.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.az.voen import validate', 'from stdnum.az.voen import compact\ncompact(x)', 'from stdnum.az.voen import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.az.voen as c\nc = object()\nc.validate(x)', 'from stdnum.az import vsk\nvsk.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'az_voen_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate voen')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-az-voen-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.az.voen import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.az.voen import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no voen validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-az-voen-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/is-voen-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.az import voen
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidComponent, InvalidLength
        for value in ('1401555071', '140 155 5071', '1401555072', '0000000001', '000000001', ' 1401555071 '):
            with self.subTest(value=value):
                self.assertTrue(voen.is_valid(value))
                self.assertEqual(voen.validate(value), voen.compact(value))
        for value, exc in (('', InvalidLength), ('14015550711', InvalidLength), ('140-155-5071', InvalidLength), ('140155507A', InvalidFormat), ('1401555073', InvalidComponent), ('1400057424', InvalidComponent), ('1401555081', InvalidChecksum), ('0000000011', InvalidChecksum), ('0000000701', InvalidChecksum)):
            with self.subTest(value=value), self.assertRaises(exc):
                voen.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean'):
            self.assertTrue(hasattr(voen, name))
        for name in ('format', 'calc_check_digit', 'checksum'):
            self.assertFalse(hasattr(voen, name))
        self.assertTrue(hasattr(voen, '_calc_check_digit'))
        self.assertEqual(voen.compact('140 155 5071'), '1401555071')
        self.assertEqual(voen.compact('000000001'), '0000000001')

    def test_no_old_identifiers(self):
        for path in ROOT.rglob('*'):
            if path.is_file() and path.suffix not in ('.pyc',) and '__pycache__' not in path.parts:
                text = path.read_text().lower()
                for forbidden in ('ni' + 'pt', 'al' + 'bania', 'al' + 'banian'):
                    self.assertNotIn(forbidden, text, str(path))

if __name__ == '__main__':
    unittest.main()
