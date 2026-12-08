import numpy as np
class Engine:
    """TensorRT 8 legacy explicit-batch, static input/output, one inference thread."""
    def __init__(self,path):
        import tensorrt as trt
        import pycuda.driver as cuda
        import pycuda.autoinit
        self.cuda=cuda; self.logger=trt.Logger(trt.Logger.WARNING)
        self.runtime=trt.Runtime(self.logger)
        with open(path,'rb') as f: self.engine=self.runtime.deserialize_cuda_engine(f.read())
        if self.engine is None: raise RuntimeError('Engine incompatible')
        self.ctx=self.engine.create_execution_context(); self.buffers=[]; self.ptrs=[]
        for i in range(self.engine.num_bindings):
            shape=tuple(self.engine.get_binding_shape(i)); dtype=trt.nptype(self.engine.get_binding_dtype(i))
            if min(shape)<1: raise ValueError('Static engine required')
            host=np.empty(shape,dtype=dtype); dev=cuda.mem_alloc(host.nbytes)
            self.buffers.append((host,dev,self.engine.binding_is_input(i))); self.ptrs.append(int(dev))
        if len(self.buffers)!=2: raise ValueError('Expected one input and one output')
    def __call__(self,blob):
        try:
            for host,dev,inp in self.buffers:
                if inp: np.copyto(host,blob); self.cuda.memcpy_htod(dev,host)
            if not self.ctx.execute_v2(self.ptrs): raise RuntimeError('Inference failed')
            for host,dev,inp in self.buffers:
                if not inp: self.cuda.memcpy_dtoh(host,dev); return host.copy()
        finally:
            for host,dev,inp in self.buffers:
                host.fill(0); self.cuda.memcpy_htod(dev,host)
