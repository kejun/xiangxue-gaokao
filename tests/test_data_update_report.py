import importlib.util
import unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location('report', Path(__file__).parents[1] / 'scripts/data-update-report.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class ReportTests(unittest.TestCase):
    def test_identifies_removed_and_changed_records(self):
        self.assertEqual(m.changes([{'id':'a','name':'旧'},{'id':'b'}],
            [{'id':'a','name':'新'},{'id':'c'}], lambda r:r['id']),
            {'added':['c'],'removed':['b'],'changed':[{'id':'a','fields':['name']}]})

    def test_duplicate_identity_is_not_silently_collapsed(self):
        with self.assertRaises(ValueError):
            m.changes([], [{'id':'a'},{'id':'a'}], lambda r:r['id'])

    def test_extended_range_gap_is_reported(self):
        d = {'years':[2026], 'schools':[], 'groups':[],
             'ranks':[{'year':2026,'score':s} for s in range(500,651) if s != 650]}
        self.assertEqual(m.inventory(d)['missing_scores_500_650'], {'2026':[650]})

if __name__ == '__main__':
    unittest.main()
