from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase, main
from format_test import compare, GROUPS

class Comparison(TestCase):
    def setUp(self):
        self.ids=dict(enumerate(sum(GROUPS.values(),())))
        self.rows={i:(0,dict(reach='2000',shares=str(i),likes='12',views='3000',avg_watch_ms='13200',skip='22')) for i in self.ids}
    def test_rates(self):
        with redirect_stdout(StringIO()):
            scores=compare(self.rows,self.ids)
        self.assertEqual(scores['Play the Odds'],[3000,1.25,6,13.2,22])
        self.assertEqual(scores['Pip'][1],.25)
    def test_no_early_winner(self):
        for field,value in [('shares',''),('reach','0')]:
            with self.subTest(field=field), redirect_stdout(StringIO()) as out:
                self.rows[3][1][field]=value
                self.assertNotIn('Play the Odds',compare(self.rows,self.ids))
                self.assertNotIn('Odds minus Pip',out.getvalue())
                self.setUp()
if __name__=='__main__': main()
