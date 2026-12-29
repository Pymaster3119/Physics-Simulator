#region Imports
import wgpu
import numpy as np
import math
import re
#endregion
class PointsUpdater:
    def __init__(self, pointslength, LIGHTSPEED):
        self.pointslength = pointslength
        self.LIGHTSPEED = LIGHTSPEED
        self.trackedDt = 0
        self.trackedV = 0
        self.tmass = 0

        with open("updatepoint.txt", "r") as txt:
            self.shader = txt.read()

        #region Datatypes
        self.star_dtype = np.dtype([
            ("pos_hi", "<f4", (3,)),
            ("radius", "<f4"),
            ("pos_lo", "<f4", (3,)),
            ("mass", "<f4"),
            ("vel", "<f4", (3,)),
            ("_pad", "<f4"),
        ])

        self.collision_dtype = np.dtype([
            ("index1", "<u4"),
            ("time", "<f4"),
            ("index2", "<u4"),
        ])

        self.vec4_dtype = np.dtype(("<f4", (4,)))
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
        self.lighspeedBuf = self.device.create_buffer(
            size = 16,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        self.stars_in_buf = self.device.create_buffer(
            size = self.pointslength * self.star_dtype.itemsize,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST,
        )
        self.collisions_in_buf = self.device.create_buffer(
            size = self.collision_dtype.itemsize * self.pointslength * self.pointslength,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST,
        )
        self.numcollisionsbuf = self.device.create_buffer(
            size = 16,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        self.stars_out_buf = self.device.create_buffer(
            size = self.pointslength * self.star_dtype.itemsize,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC,
        )
        self.measuredvelocitiesbuf = self.device.create_buffer(
            size=self.pointslength * 16,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
        )
        self.collisionsbuf = self.device.create_buffer(
            size=self.pointslength * 4,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
        )
        
        #endregion
        #region Module and Pipeline
        self.shader_module = self.device.create_shader_module(code=self.shader)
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
                {"binding": 2, "resource": {"buffer": self.lighspeedBuf}},
                {"binding": 3, "resource": {"buffer": self.stars_in_buf}},
                {"binding": 4, "resource": {"buffer": self.collisions_in_buf}},
                {"binding": 5, "resource": {"buffer": self.numcollisionsbuf}},
                {"binding": 6, "resource": {"buffer": self.stars_out_buf}},
                {"binding": 7, "resource": {"buffer": self.measuredvelocitiesbuf}},
                {"binding": 8, "resource": {"buffer": self.collisionsbuf}},
            ]
        )

        self.device.queue.write_buffer(
            self.numParticlesBuf, 0, np.array([self.pointslength, 0, 0, 0], dtype=np.uint32)
        )
        self.device.queue.write_buffer(
            self.lighspeedBuf, 0, np.array([self.LIGHTSPEED, 0, 0, 0], dtype=np.float32)
        )
        #endregion

    def parseVelocities(self, str):
            match = re.match(r"^\(([^,]+),([^,]+),([^,]+)\)$", str)
            if match:
                vx, vy, vz = match.groups()
            else:
                raise Exception("One of the velocity strings is not correct: " + str)
    
            return [float(vx), float(vy), float(vz)]

    def updatePoints(self, points, referenceFrameDT, collisions, currentTime):
        #region Parse Star Data
        star_data = np.zeros(len(points), dtype = self.star_dtype)
        for idx, i in enumerate(points):
            pos_64 = np.array([i.currentposition[0], i.currentposition[1], i.currentposition[2]], dtype=np.float64)
            pos_hi = pos_64.astype(np.float32)
            pos_lo = (pos_64 - pos_hi.astype(np.float64)).astype(np.float32)
            star_data[idx] = (pos_hi, i.radius, pos_lo, i.mass, i.velocity, 0.0)
        #endregion
        #region Update Buffers
        self.device.queue.write_buffer(
            self.deltaTimeBuf, 0, np.array([referenceFrameDT, 0.0, 0.0, 0.0], dtype=np.float32)
        )
        self.device.queue.write_buffer(self.stars_in_buf, 0, star_data)
        if len(collisions) > 0:
            self.device.queue.write_buffer(self.collisions_in_buf, 0, collisions)
        self.device.queue.write_buffer(self.numcollisionsbuf, 0, np.array([len(collisions), 0, 0, 0], dtype=np.uint32))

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

        #region Read Data
        stars = []
        measuredvelocities = []
        collisionsindeces = []
        if self.pointslength > 0:
            out_bytes = self.device.queue.read_buffer(
                self.stars_out_buf,
                buffer_offset=0,
                size=self.pointslength * self.star_dtype.itemsize,
            )
            stars = np.frombuffer(out_bytes, dtype=self.star_dtype)

            out_bytes = self.device.queue.read_buffer(
                self.measuredvelocitiesbuf,
                buffer_offset=0,
                size=self.pointslength * 16,
            )
            measuredvelocities = np.frombuffer(out_bytes, dtype=self.vec4_dtype)

            out_bytes = self.device.queue.read_buffer(
                self.collisionsbuf,
                buffer_offset=0,
                size=self.pointslength * 4,
            )
            collisionsindeces = np.frombuffer(out_bytes, dtype=np.int32)
        #endregion
        #region Reparse and Return Data
        starsout = []
        for idx, i in enumerate(points):
            pos_out = stars[idx]["pos_hi"].astype(np.float64) + stars[idx]["pos_lo"].astype(np.float64)
            x = pos_out[0].item()
            y = pos_out[1].item()
            z = pos_out[2].item()

            i.currentposition = np.array([x,y,z])
            i.velocity = np.array(stars[idx]['vel'])
            i.measuredvelocity = np.array(measuredvelocities[idx])
            starsout.append(i)

            if collisionsindeces[idx] != -1:
                #end current collision and move onto the next
                i.history[len(i.history) - 1]["end_time"] = currentTime - referenceFrameDT + collisions[collisionsindeces[idx]][1]
                i.history.append({"position": np.array([x,y,z]) - i.velocity * (referenceFrameDT - collisions[collisionsindeces[idx]][1]), "velocity": np.array(stars[idx]['vel']), "start_time": currentTime - referenceFrameDT + collisions[collisionsindeces[idx]][1], "end_time": -1})
                print("Previous segment:", i.history[-2])
                print("New segment:", i.history[-1])
                print("Radius:", i.radius)
            if i.tracked:
                self.trackedDt = measuredvelocities[idx][3].item()
                self.trackedV = np.linalg.norm(stars[idx]["vel"]).item()
                self.tmass = i.mass
                self.tpos = np.array([x,y,z])

        return starsout
        #endregion