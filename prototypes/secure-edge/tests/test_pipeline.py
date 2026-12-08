import unittest, tempfile, json, time, os
import numpy as np
import cv2
from edge.main import State,check_jpeg
from edge.occupancy import estimate
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();
        with open('config/edge.json') as f: self.cfg=json.load(f)
        self.cfg['database']=os.path.join(self.tmp.name,'test.db'); self.cam='BEL-CAM-001'; self.cfg['cameras']['BEL-CAM-002']=self.cfg['cameras'][self.cam]; self.state=State(self.cfg,lambda im:[])
    def tearDown(self): self.state.db.close(); self.tmp.cleanup()
    def jpeg(self): return bytearray(cv2.imencode('.jpg',np.zeros((480,640,3),np.uint8))[1].tobytes())
    def payload(self): return json.loads(self.state.db.execute('select payload from pending').fetchone()[0])
    def test_disposal_and_unknown(self):
        data=self.jpeg(); self.state.update(self.cam,data,'a'); self.assertFalse(any(data)); self.assertEqual(self.payload()['estimated_available_spaces'],3); self.assertEqual(self.payload()['unknown_cameras'],['BEL-CAM-002'])
    def test_bad_image_disposal(self):
        data=bytearray(b'invalid'); self.assertRaises(ValueError,self.state.update,self.cam,data,'a'); self.assertFalse(any(data))
    def test_detector_failure_disposal(self):
        def fail(im): raise RuntimeError('failure')
        self.state.detector=fail; data=self.jpeg(); self.assertRaises(RuntimeError,self.state.update,self.cam,data,'a'); self.assertFalse(any(data))
    def test_expiration(self):
        self.state.update(self.cam,self.jpeg(),'a'); self.state.zones[self.cam]=(time.monotonic()-100,{'vehicles':0,'available':3}); self.state._snapshot(); self.assertEqual(self.payload()['estimated_available_spaces'],0); self.assertEqual(len(self.payload()['unknown_cameras']),2)
    def test_bounded_outbox(self):
        for i in range(5): self.state.update(self.cam,self.jpeg(),str(i))
        self.assertEqual(self.state.db.execute('select count(*) from pending').fetchone()[0],1)
    def test_resolution(self): self.assertRaises(ValueError,check_jpeg,self.jpeg(),[100,100])
    def test_occupied(self): self.assertLess(estimate([[20,20,100,100]],self.cfg['cameras'][self.cam],(480,640,3))['available'],3)
if __name__=='__main__': unittest.main()
