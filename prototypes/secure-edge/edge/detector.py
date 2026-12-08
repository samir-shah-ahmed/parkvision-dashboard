import cv2
import numpy as np

class Detector:
    """YOLOv5 raw ONNX output [1,N,85], COCO classes; fixed 640 input."""
    def __init__(self, model, engine=None):
        self.engine = None
        if engine:
            from edge.trt import Engine
            self.engine = Engine(engine)
        else:
            self.net = cv2.dnn.readNetFromONNX(model)
    def __call__(self, image):
        h,w=image.shape[:2]
        blob=cv2.dnn.blobFromImage(image,1/255.,(640,640),swapRB=True)
        try:
            if self.engine:
                raw=self.engine(blob)
            else:
                self.net.setInput(blob); raw=self.net.forward()
        finally:
            blob.fill(0)
        rows=np.asarray(raw).reshape(-1,85)
        boxes=[]; scores=[]
        for r in rows:
            cls=int(np.argmax(r[5:])); score=float(r[4]*r[5+cls])
            if cls not in (2,3,5,7) or score<.35: continue
            x,y,bw,bh=r[:4]; boxes.append([float((x-bw/2)*w/640),float((y-bh/2)*h/640),float(bw*w/640),float(bh*h/640)]); scores.append(score)
        ids=cv2.dnn.NMSBoxes(boxes,scores,.35,.45) if boxes else []
        return [boxes[int(i)] for i in np.asarray(ids).reshape(-1)]
