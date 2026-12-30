import json
import numpy as np
import re

class Point:
    def __init__(self, x, y, z, radius, velocity, mass, tracked):
        self.currentposition = np.array([x,y,z])
        self.radius = radius
        self.velocity = np.array(self.parseVelocities(velocity))
        self.mass = mass
        self.force_controlled_by_keyboard = False #may update later
        self.tracked = tracked
        self.measuredvelocity = np.array([0,0,0])
        v = np.array(self.parseVelocities(velocity))
        st = -10000
        self.history = [{"position": np.array([x,y,z]) + v*st, "velocity": v, "start_time": st, "end_time": -1}]
        #if end time is -1, that means the segment is ongoing

    def parseVelocities(self, str):
        match = re.match(r"^\(([^,]+),([^,]+),([^,]+)\)$", str)
        if match:
            vx, vy, vz = match.groups()
        else:
            raise Exception("One of the velocity strings is not correct: " + str)

        return [float(vx), float(vy), float(vz)]

def read_num_spheres():
    with open("spheres.json", "r") as txt:
        spheres = json.load(txt)["spheres"]
    points_tot = np.zeros((len(spheres), 4), dtype=np.float32)
    num_points = 0
    for i in spheres:
        radius = i[0]
        cx = i[1]
        cy = i[2]
        cz = i[3]
        

        points_tot[num_points] = np.array([cx, cy, cz, radius])

    return points_tot

def get_full_points():
    with open("spheres.json", "r") as txt:
        spheres = json.load(txt)["spheres"]
    points_tot = []
    num_points = 0
    for i in spheres:
        radius = i[0]
        cx = i[1]
        cy = i[2]
        cz = i[3]
        mass = i[4]
        velocity = i[5]
        force = i[6]
        tracked = i[7]
        
        points_tot.append(Point(cx, cy, cz, radius, velocity, mass, tracked))

    return points_tot

def read_cam():
    with open("spheres.json", "r") as txt:
            cam = json.load(txt)["camera"]
    mass = cam["mass"]
    velocity = cam["velocity"]
    force = cam["forcecontrol"]
    forcemag = int(cam["forcemag"])

    return (mass, velocity, force, forcemag)

if __name__ == "__main__":
    print(read_num_spheres().shape)
    print(read_cam())