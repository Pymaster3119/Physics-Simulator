#region imports
import pygame as pg
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
import numpy as np
import math
import readspheres
import re
import tkinter
import time
import ctypes
import ctypes.util
import wgpu
import os
import collisiondetection
import updatepoints
#endregion

#region CONFIG
SCREEN_SIZE = (500, 500)
HUD_SIZE = (SCREEN_SIZE[0] * 0.5, SCREEN_SIZE[1] * 0.2)

WINDOW_CREATION_FLAGS = pg.OPENGL | pg.DOUBLEBUF
FRAMERATE = 60
DATA_TYPE_COLORED_VERTEX = np.dtype({
    'formats': [np.float32, np.float32, np.float32],
    'offsets': [0, 4, 8],
    'names': ['x','y','z'],
    'itemsize': 12})

CAMERAPOSITION = [0,0,0]
CAMERAROTATION = [0.01,-0.01,0]
FORCE = [0,0,0]
MAX_FORCE = 0
LIGHTSPEED = 299792458
ROTMAT = None
TRACKED_STAR = 0
#endregion

#region Misc nonconstant vars
collisions = []
timeBetweenFrames = 1/FRAMERATE
frameStartTime = time.time_ns()
#endregion

#region Pygame rendering initialization
pg.init()
pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 3)
pg.display.gl_set_attribute(pg.GL_CONTEXT_MINOR_VERSION, 3)
pg.display.gl_set_attribute(pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_CORE)
pg.mouse.set_visible(False)
screen = pg.display.set_mode(SCREEN_SIZE, WINDOW_CREATION_FLAGS)
clock = pg.time.Clock()
pg.font.init()
hud_surface = pg.Surface(HUD_SIZE, pg.SRCALPHA)
font = pg.font.SysFont("Arial", 20, bold=True)
#endregion

#region Pygame shader creation function
def make_shader(vert, frag):
    vert_mod = make_shader_module(vert, GL_VERTEX_SHADER)
    frag_mod = make_shader_module(frag, GL_FRAGMENT_SHADER)
    return compileProgram(vert_mod, frag_mod)

def make_shader_module (filename, module_type):
    with open(filename, "r") as x:
        source = x.readlines()
        return compileShader(source, module_type)
#endregion

#region Screen mesh creation
class Mesh:
    def __init__(self):
        self.VAO = glGenVertexArrays(1)
        self.VBO = glGenBuffers(1)
        self.vertex_count = 0
    def build_colored_triangle(self):
        vertices = np.zeros(3, dtype=DATA_TYPE_COLORED_VERTEX)

        glBindVertexArray(self.VAO)
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO)
        atttribute_index = 0
        size = 3
        offset = 0
        stride = DATA_TYPE_COLORED_VERTEX.itemsize
        glVertexAttribPointer(atttribute_index, size, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(offset))
        glEnableVertexAttribArray(atttribute_index)

        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
        return self
    def draw(self):
        glBindVertexArray(self.VAO)
        glDrawArrays(GL_TRIANGLES, 0, 6)
    def destroy(self):
        glDeleteVertexArrays(1, (self.VAO,))
        glDeleteBuffers(1, (self.VBO,))
#endregion

class Renderer:
    SCREEN_COLOR = [0,0,0,1]
    def __init__(self):
        global MAX_FORCE
        #region Setiting up rendering shader
        glClearColor(*self.SCREEN_COLOR)
        self.mesh = Mesh().build_colored_triangle()
        self.shader = make_shader("vertex.txt", "fragment.frag")
        self.widthloc = glGetUniformLocation(self.shader, "u_screenWidth")
        self.heightloc = glGetUniformLocation(self.shader, "u_screenHeight")
        self.cameraPosLoc = glGetUniformLocation(self.shader, "u_cameraPos")
        self.cameraAngleLoc = glGetUniformLocation(self.shader, "u_cameraAngle")
        self.matrixLoc = glGetUniformLocation(self.shader, "u_rotation_matrix")
        self.point_count_loc = glGetUniformLocation(self.shader, "u_pointCount")
        self.point_buffer_loc = glGetUniformLocation(self.shader, "u_points_tex")
        self.position_worldlines_buffer_loc = glGetUniformLocation(self.shader, "u_position_worldlines")
        self.velocity_worldlines_buffer_loc = glGetUniformLocation(self.shader, "u_velocity_worldlines")
        self.metadata_worldlines_buffer_loc = glGetUniformLocation(self.shader, "u_metadata_worldlines")
        self.num_worldlines_loc = glGetUniformLocation(self.shader, "u_numSegments")
        self.velocity_buffer_loc = glGetUniformLocation(self.shader, "u_star_velocities")
        self.tracked_star_loc = glGetUniformLocation(self.shader, "u_trackedStar")
        self.lightspeed_loc = glGetUniformLocation(self.shader, "u_lightspeed")
        self.cameravelocity_loc=glGetUniformLocation(self.shader, "u_cameravelocity")
        self.currentTimeLoc = glGetUniformLocation(self.shader, "u_currentTime")
        self.cameramass, self.cameravelocity, self.cameraforce, MAX_FORCE = readspheres.read_cam()
        self.hud_tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        #endregion

        #region Initialize HUD
        self.hud_shader = make_shader("hud.vert", "hud.frag")
        self.hud_texture_loc = glGetUniformLocation(self.hud_shader,"u_hudTexture")

        self.hud_vao = glGenVertexArrays(1)
        self.hud_vbo = glGenBuffers(1)

        hud_vertices = np.array([
            -0.96, -0.96,     0.0, 0.0,
            -0.04, -0.96,     1.0, 0.0,
            -0.04, -0.76,     1.0, 1.0,

            -0.96, -0.96,     0.0, 0.0,
            -0.04, -0.76,     1.0, 1.0,
            -0.96, -0.76,     0.0, 1.0], dtype=np.float32)

        glBindVertexArray(self.hud_vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.hud_vbo)

        glBufferData(GL_ARRAY_BUFFER, hud_vertices.nbytes, hud_vertices, GL_STATIC_DRAW)

        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)

        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)
        #endregion
        #region Simulation constants
        self.points = readspheres.get_full_points()
        match = re.match(r"^\(([^,]+),([^,]+),([^,]+)\)$", self.cameravelocity)
        self.dT = (1/FRAMERATE)
        self.referenceFrameDT = (1/FRAMERATE)
        self.acc = [0,0,0]
        self.trackedDt = 0
        self.trackedV = 0
        self.tmass = 0
        self.cspacetimediagram = []
        self.tstartpostion = None
        self.totaltime = 0
        self.tspacetimediagram = []
        self.referenceFrameTime = 0
        if match:
            vx, vy, vz = match.groups()
            vx = float(vx)
            vy = float(vy)
            vz = float(vz)
            self.cameravelocity = [vx, vy, vz]
        else:
            raise Exception("One of the velocity strings is not correct: " + self.cameravelocity)
        self.collisioncomputeshader = collisiondetection.CollisionDetection(len(self.points))
        self.pointsupdater = updatepoints.PointsUpdater(len(self.points), LIGHTSPEED)
        #endregion
        

    def parseVelocities(self, str):
        match = re.match(r"^\(([^,]+),([^,]+),([^,]+)\)$", str)
        if match:
            vx, vy, vz = match.groups()
        else:
            raise Exception("One of the velocity strings is not correct: " + str)

        return [float(vx), float(vy), float(vz)]

    #region CPU points update (old function)
    def update_point(self, point, pindex):
        if point.tracked and self.tstartpostion is None:
            self.tstartpostion = np.array((x,y,z))

        t = self.referenceFrameDT
        collision = None
        for i in collisions:
            if i[0] == pindex and i[1] < t:
                t = i[1]
                collision = i
        vx, vy, vz = point.velocity
        v = np.linalg.norm(np.array([vx,vy,vz]))
        dt = self.referenceFrameDT * math.sqrt(1 - ((v**2)/(LIGHTSPEED**2)))

        x2 = t * float(vx)
        y2 = t * float(vy)
        z2 = t * float(vz)
        vprimestr = point.velocity

        if collision != None:
            thisv = np.array([vx, vy, vz])
            thisgamma = 1/math.sqrt(1 - (v/LIGHTSPEED)**2)
            v2x, v2y, v2z = self.parseVelocities(self.points[collision[2]][5])
            thismass = point.mass
            thatmass = self.points[collision[2]][4]
            thatv = np.array([v2x, v2y, v2z])
            thatgamma = 1/math.sqrt(1 - (np.linalg.norm(thatv)/LIGHTSPEED)**2)
            thismomentum = thismass * thisgamma * thisv
            thatmomentum = thatmass * thatgamma * thatv
            thisenergy = thisgamma * thismass * LIGHTSPEED**2
            thatenergy = thatgamma * thatmass * LIGHTSPEED**2
            totalenergy = thisenergy + thatenergy
            vref = (thismomentum + thatmomentum) * LIGHTSPEED**2 / totalenergy
            vref_gamma = 1 / np.sqrt(1 - np.linalg.norm(vref)**2 / LIGHTSPEED**2)
            thisvinmovingreferenceframe = None
            if (np.linalg.norm(vref)**2 / LIGHTSPEED**2) < 1e-10:
                thisvinmovingreferenceframe = thisv.copy()
            else:
                vref_hat = vref / np.linalg.norm(vref)
                thisv_par = np.dot(thisv, vref_hat) * vref_hat
                thisv_perp = thisv - thisv_par
                denominator = 1 - np.dot(thisv, vref) / LIGHTSPEED**2
                thisvinmovingreferenceframe = (thisv_par - vref + thisv_perp / vref_gamma) / denominator
            thisvprimeinmovingreferenceframe = -thisvinmovingreferenceframe
            vprime = thisvprimeinmovingreferenceframe.copy()
            if (np.linalg.norm(vref)**2 / LIGHTSPEED**2 > 1e-30):
                vref_hat = vref / np.linalg.norm(vref)
                u_parallel = np.dot(thisvprimeinmovingreferenceframe, vref_hat) * vref_hat
                u_perp = thisvprimeinmovingreferenceframe - u_parallel
                denominator = 1 + np.dot(thisvprimeinmovingreferenceframe, vref) / LIGHTSPEED**2
                vprime=(u_parallel + vref + u_perp / vref_gamma) / denominator
            


            x2 += vprime[0] * (self.referenceFrameDT - t)
            y2 += vprime[1] * (self.referenceFrameDT - t)
            z2 += vprime[2] * (self.referenceFrameDT - t)
            vprimestr = np.array(vprime)

        vxmeasured = x2/self.referenceFrameDT
        vymeasured = y2/self.referenceFrameDT
        vzmeasured = z2/self.referenceFrameDT
        x += x2
        y += y2
        z += z2
        if point.tracked:
            self.trackedDt = dt
            self.trackedV = v
            self.tmass = self.mass
            self.totaltime += self.referenceFrameDT
            self.tspacetimediagram.append((np.linalg.norm(np.array([x,y,z]) - self.tstartpostion) / 299_792_458,self.totaltime))    
        
        point.currentposition = [x,y,z]
        point.radius = r
        point.velocity = vprimestr
        point.measuredvekicuty = [vxmeasured, vymeasured, vzmeasured]
    #endregion
    
    def update_points(self):
        #region Update world deltatime and point positions
        global CAMERAPOSITION, timeBetweenFrames, collisions
        collisions = []
        # CALCULATE WORLD DELTATIME
        self.dT = timeBetweenFrames / 1e9
        v = np.linalg.norm(np.array(self.cameravelocity))
        gamma = 1/ math.sqrt(1 - (v/LIGHTSPEED) ** 2)
        self.referenceFrameDT = self.dT * gamma
        self.referenceFrameTime += self.referenceFrameDT

        #Calculate future collisions
        collisions = self.collisioncomputeshader.calculate_collisions(self.points, self.referenceFrameDT)
        new_points = self.pointsupdater.updatePoints(self.points, self.referenceFrameDT, collisions, self.referenceFrameTime)
        self.trackedDt = self.pointsupdater.trackedDt
        self.trackedV = self.pointsupdater.trackedV
        self.tmass = self.pointsupdater.tmass
        self.totaltime += self.referenceFrameDT
        if self.tstartpostion is None:
            self.tstartpostion = self.pointsupdater.tpos
        self.tspacetimediagram.append((np.linalg.norm(self.pointsupdater.tpos - self.tstartpostion) / 299_792_458,self.totaltime))
        # new_points = []
        # for idx, i in enumerate(self.points):
        #     new_points.append(self.update_point(i, idx))
        self.points = new_points
        #endregion

        #region Update Camera
        cx, cy, cz = CAMERAPOSITION
        vx, vy, vz = self.cameravelocity
        if self.cameraforce:
            f = np.array(FORCE)
            if np.linalg.norm(f) != 0:
                v = np.array(self.cameravelocity)
                funit = f / np.linalg.norm(f)
                v_parallel = np.dot(v, funit) * funit
                v_perp = v - v_parallel
                v_parallel = np.dot(v,funit)
                v_perp = np.linalg.norm(v_perp)
                v_par_vec = np.dot(v, funit) * funit
                v_perp_vec = v - v_par_vec
                norm_v_perp = np.linalg.norm(v_perp_vec)
                u_perp = v_perp_vec / norm_v_perp if norm_v_perp > 1e-10 else None

                #Calculate inital momenta
                pOparallel = self.cameramass * v_parallel / math.sqrt(1 - (np.linalg.norm(v)**2 / LIGHTSPEED ** 2))
                pOperp = self.cameramass * v_perp / math.sqrt(1 - (np.linalg.norm(v)**2 / LIGHTSPEED ** 2))

                #Calculate updated velocities
                vparallel = (LIGHTSPEED * ((pOparallel + np.linalg.norm(f) * self.referenceFrameDT))) / math.sqrt(((self.cameramass**2 * LIGHTSPEED**2) + ((pOparallel + np.linalg.norm(f) * self.referenceFrameDT)** 2) + pOperp ** 2))
                vperp = (pOperp * LIGHTSPEED) / math.sqrt(self.cameramass**2*LIGHTSPEED**2 + (pOparallel +np.linalg.norm(f)*self.referenceFrameDT)**2 + pOperp**2)
                if u_perp is not None:
                    vprime = vparallel * funit + vperp * u_perp
                else:
                    vprime = vparallel * funit
                vx = vprime[0]
                vy = vprime[1]
                vz = vprime[2]

                #Calculate updated accelerations
                aparallel = (LIGHTSPEED * np.linalg.norm(f) * (self.cameramass**2*LIGHTSPEED**2 + pOperp**2))/(self.cameramass**2 * LIGHTSPEED**2 + (pOparallel + np.linalg.norm(f) * self.referenceFrameDT)**2 + pOperp**2)**1.5
                aperp = (-pOperp * LIGHTSPEED * np.linalg.norm(f) * (pOparallel + np.linalg.norm(f) * self.referenceFrameDT)) / ((self.cameramass**2*LIGHTSPEED**2 + (pOparallel+np.linalg.norm(f)*self.referenceFrameDT)**2 + pOperp**2)**1.5)
                if u_perp is not None:
                    aprime = aparallel * funit + aperp * u_perp
                else:
                    aprime = aparallel * funit
                self.acc = [aprime[0], aprime[1], aprime[2]]


                #Calculate updated position
                xparallel = LIGHTSPEED * math.sqrt(self.cameramass**2 * LIGHTSPEED**2 + (pOparallel+np.linalg.norm(f) * self.referenceFrameDT)**2 + pOperp**2) / np.linalg.norm(f)
                xparallel -= LIGHTSPEED * math.sqrt(self.cameramass**2 * LIGHTSPEED**2 + (pOparallel)**2 + pOperp**2) / np.linalg.norm(f)
                xperp = (pOperp * LIGHTSPEED / np.linalg.norm(f)) * math.asinh((pOparallel + np.linalg.norm(f)*self.referenceFrameDT)/(math.sqrt(self.cameramass**2*LIGHTSPEED**2 + pOperp**2)))
                xperp -= (pOperp * LIGHTSPEED / np.linalg.norm(f)) * math.asinh((pOparallel)/(math.sqrt(self.cameramass**2*LIGHTSPEED**2 + pOperp**2)))
                if u_perp is not None:
                    xprime = xparallel * funit + xperp * u_perp
                else:
                    xprime = xparallel * funit
                CAMERAPOSITION = [CAMERAPOSITION[0] + xprime[0], CAMERAPOSITION[1] + xprime[1], CAMERAPOSITION[2] + xprime[2]]

                self.cameravelocity = [vx, vy, vz]

            else:
                self.acc = [0,0,0]
            
                cx += self.referenceFrameDT * float(vx)
                cy += self.referenceFrameDT * float(vy)
                cz += self.referenceFrameDT * float(vz)
                CAMERAPOSITION = (cx, cy, cz)
                self.cameravelocity = [vx, vy, vz]
        else:
            self.acc = [0,0,0]
        
            cx += self.referenceFrameDT * float(vx)
            cy += self.referenceFrameDT * float(vy)
            cz += self.referenceFrameDT * float(vz)
            CAMERAPOSITION = (cx, cy, cz)
            self.cameravelocity = [vx, vy, vz]
        self.cspacetimediagram.append((np.linalg.norm(np.array(CAMERAPOSITION) - np.array([0,0,0])) / 299_792_458,self.totaltime))
        #endregion

    #region Calculate Length Contraction
    def calculate_length_contraction(self, star_point):
        global CAMERAPOSITION
        velocity = star_point.velocity
        cameravel = np.array(self.cameravelocity)
        relative_position = star_point.currentposition - np.array(CAMERAPOSITION)

        #3-D addition of velocity relativistically (starvel w/ respect to camera)
        v = cameravel/np.linalg.norm(cameravel)
        starvelparalel = np.dot(velocity, v)
        relativeparalelvel = (starvelparalel - np.linalg.norm(cameravel)) / (1 - (starvelparalel * np.linalg.norm(cameravel))/(LIGHTSPEED**2))
        starvelperp = velocity - starvelparalel * v
        gammav = 1/math.sqrt(1 - (np.linalg.norm(cameravel) ** 2)/(LIGHTSPEED ** 2))
        relativeperpvel = starvelperp / (gammav * (1 - (starvelparalel * np.linalg.norm(cameravel))/(LIGHTSPEED ** 2)))
        relativevelocity = relativeparalelvel * v + relativeperpvel

        if np.linalg.norm(cameravel) == 0:
            relativevelocity = velocity

        #Calculate length contraction
        relative_speed = np.linalg.norm(relativevelocity)
        gamma = 0
        velocity_hat = 0
        if relative_speed == 0:
            gamma = 1
            velocity_hat = np.array([1.0,0.0,0.0])
        else:
            velocity_hat = relativevelocity / relative_speed
            gamma = 1/math.sqrt(1-((relative_speed**2)/(LIGHTSPEED**2)))
        return velocity_hat[0], velocity_hat[1], velocity_hat[2], gamma
    #endregion

    def write_to_json(self):
        with open("simulatorstats.json", "w") as txt:
            readspheres.json.dump({"CAMERAVELOCITY": self.cameravelocity, "LIGHTSPEED": LIGHTSPEED, "DELTATIME": self.referenceFrameDT, "FRAMERATE": 1/(timeBetweenFrames/1e9), "FORCE": FORCE, "ACC": self.acc, "TRACKEDOBJDT": self.trackedDt, "TRACKEDOBJV": self.trackedV, "MASS": self.cameramass, "TMASS": self.tmass, "CPOINTS": self.cspacetimediagram, "TPOINTS": self.tspacetimediagram}, txt)

    #region Relative position helper function
    def relativeposition(self, point):
        global CAMERAPOSITION
        px = point.currentposition[0]
        py = point.currentposition[1]
        pz = point.currentposition[2]
        pointpos = np.array([px,py,pz])

        cx = CAMERAPOSITION[0]
        cy = CAMERAPOSITION[1]
        cz = CAMERAPOSITION[2]
        campos = np.array([cx,cy,cz])

        relative_vector = pointpos - campos

        camvel = np.array(self.cameravelocity)
        if np.linalg.norm(camvel) > 1e-10:
            camvhat = camvel / np.linalg.norm(camvel)
        else:
            camvhat = np.array([1,0,0])
        gammacam = 1 / math.sqrt(1 - (np.linalg.norm(camvel)**2)/LIGHTSPEED**2)

        r_parallel = np.dot(relative_vector, camvhat) * camvhat
        r_perp = relative_vector - r_parallel
        r_parallel = r_parallel / gammacam
        transformed = r_parallel + r_perp
        return [transformed[0], transformed[1], transformed[2], point.radius]
    #endregion

    #region Interface with raytracer to draw output
    def upload_texture_buffer(self, data, texture_unit):
        buf2 = glGenBuffers(1)
        glBindBuffer(GL_TEXTURE_BUFFER, buf2)
        glBufferData(GL_TEXTURE_BUFFER, data.nbytes, data, GL_STATIC_DRAW)
        tex2 = glGenTextures(1)
        glActiveTexture(GL_TEXTURE0 + texture_unit)
        glBindTexture(GL_TEXTURE_BUFFER, tex2)
        glTexBuffer(GL_TEXTURE_BUFFER, GL_RGBA32F, buf2)
        return buf2, tex2
    
    def draw(self):
        global timeBetweenFrames, frameStartTime, ROTMAT, TRACKED_STAR, CAMERAPOSITION
        #Update framerate and points
        currentTime = time.time_ns()
        timeBetweenFrames = currentTime - frameStartTime
        frameStartTime = currentTime
        self.update_points()

        #Populate points matrix & upload to GPU
        N = len(self.points)
        points = [self.relativeposition(i) for i in self.points]
        data = np.array(points, dtype=np.float64)
        data = data
        data = data.astype(np.float32)
        buf = glGenBuffers(1)
        glBindBuffer(GL_TEXTURE_BUFFER, buf)
        glBufferData(GL_TEXTURE_BUFFER, data.nbytes, data, GL_STATIC_DRAW)
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_BUFFER, tex)
        glTexBuffer(GL_TEXTURE_BUFFER, GL_RGBA32F, buf)
        texture_unit = 0
        glActiveTexture(GL_TEXTURE0 + texture_unit)
        glBindTexture(GL_TEXTURE_BUFFER, tex)

        #Populate the distances matrix & upload to GPU
        distances = [self.calculate_length_contraction(i) for i in self.points]
        # Upload distances (vx, vy, vz, gamma) as a texture buffer
        dist_data = np.array(distances, dtype=np.float32)
        dist_data = dist_data.reshape((-1,4))

        #Populate worldline matrices and upload to GPU
        positions = []
        velocities = []
        metadata = []

        for idx1, i in enumerate(self.points):
            if idx1 == 0:
                print(i.history)
            for idx2 in range(len(i.history)):
                j = i.history[idx2]
                positions.append((j["position"][0].item(),j["position"][1].item(),j["position"][2].item(),j["start_time"]))
                velocities.append((j["velocity"][0].item(),j["velocity"][1].item(),j["velocity"][2].item(),j["end_time"]))
                metadata.append((idx1,idx2,len(i.history),i.radius))
        pos_data = np.array(positions, dtype=np.float32)
        pos_data = pos_data.reshape((-1,4))
        vel_data = np.array(velocities, dtype=np.float32)
        vel_data = vel_data.reshape((-1,4))
        meta_data = np.array(metadata, dtype=np.float32)
        meta_data = meta_data.reshape((-1,4))
        print(vel_data)

        buf2 = glGenBuffers(1)
        glBindBuffer(GL_TEXTURE_BUFFER, buf2)
        glBufferData(GL_TEXTURE_BUFFER, dist_data.nbytes, dist_data, GL_STATIC_DRAW)

        tex2 = glGenTextures(1)
        texture_unit2 = 1
        glActiveTexture(GL_TEXTURE0 + texture_unit2)
        glBindTexture(GL_TEXTURE_BUFFER, tex2)
        glTexBuffer(GL_TEXTURE_BUFFER, GL_RGBA32F, buf2)

        pos_buffer, pos_texture = self.upload_texture_buffer(pos_data, 2)
        vel_buffer, vel_texture = self.upload_texture_buffer(vel_data, 3)
        meta_buffer, meta_texture = self.upload_texture_buffer(meta_data, 4)

        glClear(GL_COLOR_BUFFER_BIT)
        glUseProgram(self.shader)

        # Now that the program is active, set sampler and other uniforms
        glUniform1i(self.point_buffer_loc, texture_unit)
        glUniform1i(self.velocity_buffer_loc, texture_unit2)
        glUniform1i(self.point_count_loc, N)
        glUniform1f(self.widthloc, SCREEN_SIZE[0])
        glUniform1f(self.heightloc, SCREEN_SIZE[1])
        glUniform3fv(self.cameraPosLoc, 1, np.array(CAMERAPOSITION))
        glUniform3fv(self.cameraAngleLoc, 1, CAMERAROTATION)
        glUniformMatrix3fv(self.matrixLoc, 1, True, ROTMAT)
        glUniform1i(self.tracked_star_loc, TRACKED_STAR)
        glUniform1i(self.position_worldlines_buffer_loc, 2)
        glUniform1i(self.velocity_worldlines_buffer_loc, 3)
        glUniform1i(self.metadata_worldlines_buffer_loc, 4)
        glUniform1i(self.num_worldlines_loc, pos_data.shape[0])
        glUniform1f(self.lightspeed_loc, LIGHTSPEED)
        glUniform3fv(self.cameravelocity_loc, 1, np.array(self.cameravelocity))
        glUniform1f(self.currentTimeLoc, self.totaltime)
        self.mesh.draw()
        self.write_to_json()

        #region Generate HUD
        self.update_HUD()

        raw_data = pg.image.tostring(hud_surface, "RGBA", True)
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            HUD_SIZE[0],
            HUD_SIZE[1],
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            raw_data,
        )
        glUseProgram(self.hud_shader)

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)

        glUniform1i(self.hud_texture_loc, 0)

        glBindVertexArray(self.hud_vao)
        glDrawArrays(GL_TRIANGLES, 0, 6)

        glBindVertexArray(0)
        glUseProgram(0)

        #glDisable(GL_BLEND)
        #glEnable(GL_DEPTH_TEST)
        
        #endregion

    def destroy(self):
        self.mesh.destroy()
        glDeleteProgram(self.shader)
        glDeleteVertexArrays(1, [self.hud_vao])
        glDeleteBuffers(1, [self.hud_vbo])
        glDeleteProgram(self.hud_shader)
        glDeleteTextures(1, [self.hud_tex])
    #endregion
    def update_HUD(self):
        hud_surface.fill((0, 0, 0, 0))

        text_surf = font.render(f"Speed: {math.floor(np.linalg.norm(np.array(self.cameravelocity)) / LIGHTSPEED * 1000) / 1000}c", True, (255, 255, 255))
        hud_surface.blit(text_surf, (10, 5))

        bar_x, bar_y, bar_w, bar_h = 10, 35, 230, 20
        pg.draw.rect(hud_surface, (50, 50, 50, 200), (bar_x, bar_y, bar_w, bar_h))
        pg.draw.rect(hud_surface, (0, 0, 100, 255), (bar_x + 2, bar_y+2, int((bar_w-4) * np.linalg.norm(np.array(self.cameravelocity)) / LIGHTSPEED), bar_h - 4)) 

#region Pygame interface
running = True
r = Renderer()
pg.mouse.set_pos(SCREEN_SIZE[0]/2,SCREEN_SIZE[1]/2)
for idx, i in enumerate(r.points):
    if i.tracked:
        TRACKED_STAR = idx

while running:
    pg.event.set_grab(True)
    rot = pg.mouse.get_rel()
    CAMERAROTATION = [(CAMERAROTATION[0] + 0.05 * rot[1]), (CAMERAROTATION[1] + 0.05 * rot[0]),0]
    for i in pg.event.get():
        if i.type == pg.QUIT:
            running = False
    keys = pg.key.get_pressed()
    FORCE = [0,0,0]
    if keys[pg.K_w]:
        FORCE[2] = MAX_FORCE
    if keys[pg.K_s]:
        FORCE[2] = -MAX_FORCE

    if keys[pg.K_d]:
        FORCE[0] = MAX_FORCE
    if keys[pg.K_a]:
        FORCE[0] = -MAX_FORCE

    if keys[pg.K_q]:
        FORCE[1] = MAX_FORCE
    if keys[pg.K_e]:
        FORCE[1] = -MAX_FORCE

    if keys[pg.K_UP]:
        CAMERAROTATION[0] -= 0.3
    if keys[pg.K_DOWN]:
        CAMERAROTATION[0] += 0.3
    if keys[pg.K_LEFT]:
        CAMERAROTATION[1] -= 0.3
    if keys[pg.K_RIGHT]:
        CAMERAROTATION[1] += 0.3

    if keys[pg.K_ESCAPE]:
        pg.quit()
        r.destroy()
        break

    #Calculate rotation matrices
    matx = np.array([
        [1.0, 0.0, 0.0],
        [0.0, math.cos(math.radians(CAMERAROTATION[0])), -math.sin(math.radians(CAMERAROTATION[0]))],
        [0.0, math.sin(math.radians(CAMERAROTATION[0])),  math.cos(math.radians(CAMERAROTATION[0]))],
    ], dtype=np.float32)

    maty = np.array([
        [math.cos(math.radians(CAMERAROTATION[1])),  0.0, math.sin(math.radians(CAMERAROTATION[1]))],
        [0.0, 1.0, 0.0],
        [-math.sin(math.radians(CAMERAROTATION[1])), 0.0, math.cos(math.radians(CAMERAROTATION[1]))]
    ], dtype=np.float32)

    ROTMAT = maty @ matx
    r.draw()
    pg.display.flip()
    clock.tick(FRAMERATE)
    pg.mouse.set_pos(SCREEN_SIZE[0]/2,SCREEN_SIZE[1]/2)


pg.quit()
r.destroy()
#endregion