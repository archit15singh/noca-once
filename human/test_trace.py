import unittest
from evaluate import ROOT, TRACE, run
from trace import extract
from cases import FRESH


class Tests(unittest.TestCase):
    def test_input(self):
        with self.assertRaises(ValueError):
            extract(b"unrecognized")
        self.assertEqual([s['op'] for s in TRACE['steps']], ['open','reply','fill','send'])

    def test_surprises(self):
        rows = [r for r in run(FRESH) if r['guarded']]
        self.assertEqual(sum(r['outcome']=='complete' for r in rows), 8)
        self.assertTrue(all(not r['events'] for r in rows if not r['valid']))
        self.assertFalse(any(r['outcome']=='incorrect' for r in rows))
