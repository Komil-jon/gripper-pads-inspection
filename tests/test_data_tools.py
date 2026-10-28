import importlib.util,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def load(name):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
masks=load('inspect_masks');detection=load('prepare_detection_data')
class DataToolTests(unittest.TestCase):
 def test_ids_are_visualised_without_mutation(self):
  a=np.array([[0,1],[2,6]],dtype=np.uint8);before=a.copy();result=np.asarray(masks.colour_mask(a));self.assertTrue(np.array_equal(a,before));self.assertEqual(result[0,0].tolist(),[0,0,0]);self.assertGreater(result[0,1].max(),100);self.assertFalse(np.array_equal(result[0,1],result[1,0]))
 def test_nested_contact_is_not_a_second_detection(self):
  annotations=[{'category_id':1,'bbox':[10,20,40,60]},{'category_id':2,'bbox':[15,25,20,30]}];rows=detection.rows_for_image(annotations,100,100);self.assertEqual(len(rows),1);self.assertEqual(rows[0],'0 0.30000000 0.50000000 0.40000000 0.60000000')
 def test_negatives_keep_empty_labels(self):self.assertEqual(detection.rows_for_image([],100,100),[])
 def test_invalid_bbox_rejected(self):
  with self.assertRaises(ValueError):detection.rows_for_image([{'category_id':1,'bbox':[80,20,40,60]}],100,100)
if __name__=='__main__':unittest.main()
