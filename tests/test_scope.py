import unittest
from djm.scope import normalize_target, validate_lab_target
class ScopeTests(unittest.TestCase):
    def test_add_scheme(self):
        self.assertEqual(normalize_target("example.com"),"https://example.com")
    def test_reject_scheme(self):
        with self.assertRaises(ValueError): normalize_target("ftp://example.com")
    def test_lab_only_loopback(self):
        validate_lab_target("http://127.0.0.1:8766")
        with self.assertRaises(ValueError): validate_lab_target("https://example.com")
if __name__=="__main__": unittest.main()
