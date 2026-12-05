import unittest,copy
from validate import load,validate
class HistoryIntegrity(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.data=load()
 def changed(self):return copy.deepcopy(self.data)
 def test_current_dataset(self):self.assertEqual(validate(self.data)['chapters'],37)
 def test_missing_chapter(self):
  d=self.changed();d['chapters'].pop()
  with self.assertRaises(AssertionError):validate(d)
 def test_duplicate_node(self):
  d=self.changed();d['entities'][1]['id']=d['entities'][0]['id']
  with self.assertRaises(AssertionError):validate(d)
 def test_source_not_registered(self):
  d=self.changed();d['knowledge_units'][0]['source_ids']='FAKE'
  with self.assertRaises(AssertionError):validate(d)
 def test_page_outside_source(self):
  d=self.changed();d['knowledge_units'][0]['locator']='PDF第99999页'
  with self.assertRaises(AssertionError):validate(d)
 def test_edge_points_to_wrong_claim(self):
  d=self.changed();d['relations'][0]['knowledge_id']=d['relations'][-1]['knowledge_id']
  with self.assertRaises(AssertionError):validate(d)
 def test_index_cannot_be_verified_fact(self):
  d=self.changed();d['knowledge_units'][0]['epistemic_status']='已核实史实'
  with self.assertRaises(AssertionError):validate(d)
 def test_inflated_count(self):
  d=self.changed();d['statistics']['index_relations']+=1
  with self.assertRaises(AssertionError):validate(d)
if __name__=='__main__':unittest.main(verbosity=2)
