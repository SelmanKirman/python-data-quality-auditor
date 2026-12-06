import tempfile
import unittest
from pathlib import Path
import pandas as pd
from audit import analyze

class TestAudit(unittest.TestCase):
    def test_detects_duplicate_missing_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            rows=[
                {'order_id':'A','order_date':'2026-01-02','customer':'One','region':'North','category':'Software','quantity':'2','unit_price':'10','total_amount':'20','status':'completed'},
                {'order_id':'B','order_date':'2026-01-03','customer':'','region':'North','category':'Software','quantity':'2','unit_price':'10','total_amount':'50','status':'completed'},
                {'order_id':'A','order_date':'2026-01-04','customer':'Three','region':'North','category':'Software','quantity':'3','unit_price':'10','total_amount':'30','status':'completed'},
            ]
            source=root/'test.csv'
            pd.DataFrame(rows).to_csv(source,index=False)
            result=analyze(source,root/'out')
            self.assertEqual(result['rows_checked'],3)
            self.assertEqual(result['rows_with_issues'],3)
            self.assertEqual(result['issue_counts']['Duplicate order ID'],2)
            self.assertEqual(result['issue_counts']['Missing customer'],1)
            self.assertEqual(result['issue_counts']['Total does not match quantity × unit price'],1)
            self.assertTrue((root/'out'/'report.html').exists())
    def test_clean_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            df=pd.DataFrame([{'order_id':'A','order_date':'2026-01-02','customer':'One','region':'North','category':'Software','quantity':'2','unit_price':'10','total_amount':'20','status':'completed'}])
            source=root/'test.csv'; df.to_csv(source,index=False)
            result=analyze(source,root/'out')
            self.assertEqual(result['rows_with_issues'],0)
            self.assertEqual(result['completed_order_revenue_clean_eur'],20)
    def test_missing_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/'bad.csv'; source.write_text('foo\na\n')
            with self.assertRaisesRegex(ValueError,'Missing required columns'):
                analyze(source,root/'out')
if __name__=='__main__': unittest.main()
