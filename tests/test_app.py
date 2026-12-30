import unittest
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from predict import load_artifact, prepare_features, score_leads, FEATURES

class PredictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.artifact=load_artifact()
        cls.sample=pd.read_csv(ROOT/'examples'/'sample_leads.csv',dtype=str,keep_default_na=False)
    def test_original_model(self):
        self.assertEqual(self.artifact['model_name'],'CatBoost')
        self.assertAlmostEqual(self.artifact['threshold'],.3)
        f,w=prepare_features(self.sample,self.artifact)
        self.assertEqual(f.columns.tolist(),FEATURES)
        self.assertEqual(f.iloc[0]['created_dayofweek'],0)
        self.assertEqual(f.iloc[7]['is_weekend'],1)
        result=score_leads(self.sample,self.artifact)
        direct=self.artifact['model'].predict_proba(f)[:,1]
        np.testing.assert_allclose(result.lead_score,direct,rtol=1e-10)
        np.testing.assert_allclose(result.lead_score.iloc[:2],[.89308179,.06565366],atol=1e-7)
        self.assertEqual(len(result),10)
        self.assertEqual(result.prediction.tolist(),['High Potential','Low Potential','High Potential','High Potential','High Potential','Low Potential','Low Potential','High Potential','High Potential','Low Potential'])
        self.assertEqual(w.eq('').sum(),10)
    def test_missing_categorical(self):
        result=score_leads(self.sample.tail(1),self.artifact)
        self.assertTrue(np.isfinite(result.lead_score).all())
    def test_outside_period(self):
        row=self.sample.head(1).copy(); row.loc[0,'created']='2026-12-30 09:00'
        self.assertIn('Outside',score_leads(row,self.artifact).warning.iat[0])
    def test_bad_inputs(self):
        for col,val,pattern in [('created','not a date','Invalid created'),('has_mobile','yes','has_mobile must be'),('source','Not in training','unseen source'),('product_id','999','unseen product_id')]:
            with self.subTest(column=col):
                row=self.sample.head(1).copy(); row.loc[0,col]=val
                with self.assertRaisesRegex(ValueError,pattern): score_leads(row,self.artifact)
        with self.assertRaisesRegex(ValueError,'Missing required columns'):
            score_leads(self.sample.drop(columns=['created']),self.artifact)
        with self.assertRaisesRegex(ValueError,'at least one lead'):
            score_leads(self.sample.iloc[:0],self.artifact)
    def test_reports(self):
        for segment in ['source','product','location','monthly']:
            df=pd.read_csv(ROOT/'reports'/f'historical_{segment}.csv')
            self.assertEqual(df.total_leads.sum(),7420)
            self.assertEqual(df.classified_leads.sum(),6694)
            self.assertEqual(df.high_potential.sum(),2203)
        final=pd.read_csv(ROOT/'reports'/'final_model_evaluation.csv').iloc[1]
        self.assertAlmostEqual(final['Recall'],.8355263157894737)

class StreamlitTests(unittest.TestCase):
    def test_pages_and_prediction_buttons(self):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
        self.assertEqual(len(app.exception),0)
        self.assertIn('Lead prediction',app.title[0].value)
        next(b for b in app.button if b.label=='Predict lead potential').click().run()
        self.assertEqual(len(app.exception),0)
        self.assertTrue(any(m.value=='High Potential' for m in app.metric))
        for page in ['Batch prediction','Sales dashboard','Model performance','About project']:
            app.sidebar.radio[0].set_value(page).run()
            self.assertEqual(len(app.exception),0,msg=f'{page}: {app.exception}')
            if page=='Batch prediction':
                next(b for b in app.button if b.label=='Generate batch predictions').click().run()
                self.assertEqual(len(app.exception),0)
                self.assertTrue(any(m.label=='Scored leads' and m.value=='10' for m in app.metric))
            if page=='Sales dashboard':
                for val in ['Product','Location']:
                    app.selectbox[0].set_value(val).run()
                    self.assertEqual(len(app.exception),0)
            if page=='Model performance':
                self.assertTrue(any(m.value=='0.7860' for m in app.metric))
        self.assertIn('About project',app.title[0].value)

if __name__=='__main__': unittest.main()
