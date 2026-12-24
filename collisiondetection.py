#region Imports
import wgpu
import numpy as np
import math
import re
#endregion
class CollisionDetection:
    def __init__(self, pointslength):
        self.pointslength = pointslength

        with open("collisionshader.txt", "r") as txt:
            self.collisionshader = txt.read()
            print(self.collisionshader)

        #region Datatypes
        self.star_dtype = np.dtype([
            ("pos", "<f4", (3,)),
            ("radius", "<f4"),
            ("vel", "<f4", (3,)),
            ("mass", "<f4"),
        ])

        self.collision_dtype = np.dtype([
            ("index1", "<u4"),
            ("time", "<f4"),
            ("index2", "<u4"),
        ])
        #endregion
        
        self.adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        self.device = self.adapter.request_device_sync()

        #region Buffers
        self.numParticlesBuf = self.device.create_buffer(
            size = 16,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        self.deltaTimeBuf = self.device.create_buffer(
            size = 16,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        self.stars_in_buf = self.device.create_buffer(
            size = self.pointslength * self.star_dtype.itemsize,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST,
        )
        self.collisions_out_buf = self.device.create_buffer(
            size = self.collision_dtype.itemsize * self.pointslength * self.pointslength,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC,
        )
        self.collisions_count_buf = self.device.create_buffer(
            size=4,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST,
        )
        #endregion
        #region Module and Pipeline
        self.shader_module = self.device.create_shader_module(code=self.collisionshader)
        self.pipeline = self.device.create_compute_pipeline(
            layout="auto",
            compute={"module": self.shader_module, "entry_point": "main"}
        )
        #endregion
        #region Write bindings
        self.bind_group = self.device.create_bind_group(
            layout=self.pipeline.get_bind_group_layout(0),
            entries=[
                {"binding": 0, "resource": {"buffer": self.numParticlesBuf}},
                {"binding": 1, "resource": {"buffer": self.deltaTimeBuf}},
                {"binding": 2, "resource": {"buffer": self.stars_in_buf}},
                {"binding": 3, "resource": {"buffer": self.collisions_out_buf}},
                {"binding": 4, "resource": {"buffer": self.collisions_count_buf}},
            ]
        )

        self.device.queue.write_buffer(
            self.numParticlesBuf, 0, np.array([self.pointslength, 0, 0, 0], dtype=np.uint32)
        )
        #endregion

    def parseVelocities(self, str):
            match = re.match(r"^\(([^,]+),([^,]+),([^,]+)\)$", str)
            if match:
                vx, vy, vz = match.groups()
            else:
                raise Exception("One of the velocity strings is not correct: " + str)
    
            return [float(vx), float(vy), float(vz)]

    def calculate_collisions(self, points, referenceFrameDT):
        #region Parse Star Data
        star_data = np.zeros(len(points), dtype = self.star_dtype)
        for idx, i in enumerate(points):
            x,y,z,r,mass,velocity, force_controlled_by_keyboard, tracked, vxmeasured, vymeasured, vzmeasured = i
            vx, vy, vz = self.parseVelocities(velocity.strip())
            star_data[idx] = ([x,y,z], r, [vx,vy,vz], mass)
        #endregion
        #region Update Buffers
        self.device.queue.write_buffer(
            self.deltaTimeBuf, 0, np.array([referenceFrameDT, 0.0, 0.0, 0.0], dtype=np.float32)
        )
        self.device.queue.write_buffer(self.stars_in_buf, 0, star_data)
        self.device.queue.write_buffer(
            self.collisions_count_buf, 0, np.array([0], dtype=np.uint32)  # Reset atomic counter to 0!
        )
        #endregion
        
        #region Submit Compute Request
        command_encoder = self.device.create_command_encoder()
        compute_pass = command_encoder.begin_compute_pass()
        compute_pass.set_pipeline(self.pipeline)
        compute_pass.set_bind_group(0, self.bind_group)
        compute_pass.dispatch_workgroups(math.ceil(len(points) / 64))
        compute_pass.end()
        self.device.queue.submit([command_encoder.finish()])
        #endregion

        #region Read and Return Data
        count_bytes = self.device.queue.read_buffer(self.collisions_count_buf)
        num_detected = int(np.frombuffer(count_bytes, dtype=np.uint32)[0])

        collisions = []
        if num_detected > 0:
            read_count = num_detected
            out_bytes = self.device.queue.read_buffer(
                self.collisions_out_buf,
                buffer_offset=0,
                size=read_count * self.collision_dtype.itemsize,
            )
            collisions = np.frombuffer(out_bytes, dtype=self.collision_dtype)
        return collisions
        #endregion