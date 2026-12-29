import tkinter
from customtkinter import *
import numpy as np
import json
import math
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import CTkTable

def roundf(num, numdecimals):
    return math.floor(num * 10**numdecimals) / (10**numdecimals)

class TKWindow():
    def __init__(self):
        self.root = CTk(fg_color="#101827")
        self.velocity = tkinter.StringVar()
        self.beta = tkinter.StringVar()
        self.dt = tkinter.StringVar()
        self.framerate = tkinter.StringVar()
        self.force = tkinter.StringVar()
        self.acc = tkinter.StringVar()
        self.root.title("Statistics")
        self.trackedObjectDt = tkinter.StringVar(value = "1 second for you is 1 second for the camera")
        self.trackedObjectB = tkinter.StringVar()
        self.camMomentum = tkinter.StringVar()
        self.camEnergy = tkinter.StringVar()
        self.trackedObjectMomentum = tkinter.StringVar()
        self.trackedObjectEnergy = tkinter.StringVar()
        self.mainframe = CTkFrame(self.root, fg_color="transparent")
        self.mainframe.pack()
        self.mainstatsframe = CTkFrame(self.mainframe, fg_color="transparent")
        self.mainstatsframe.grid(row=0)
        CTkLabel(self.mainstatsframe, text_color="#E5EDF8", textvariable=self.velocity).grid(row=0, column=0, columnspan=1, sticky="ew")
        CTkLabel(self.mainstatsframe, text_color="#E5EDF8", textvariable=self.dt).grid(row=1, column=0, columnspan=1, sticky="ew")
        CTkLabel(self.mainstatsframe, text_color="#E5EDF8", textvariable=self.framerate).grid(row=2, column=0, columnspan=1, sticky="ew")
        CTkLabel(self.mainstatsframe, text_color="#E5EDF8", textvariable=self.force).grid(row=3, column=0, columnspan=1, sticky="ew")
        CTkLabel(self.mainstatsframe, text_color="#E5EDF8", textvariable=self.acc).grid(row=4, column=0, columnspan=1, sticky="ew")
        self.trackingframe = CTkFrame(self.mainframe, fg_color="transparent")
        self.cameracanvas = None
        self.cfig = None
        self.cax = None

        values = [
            ["", "Camera", "Tracked Object"],
            ["1 second for you", "1.0 seconds", "1.0 seconds"],
            ["β", "0.0", "0.0"],
            ["Momentum", "0.0", "0.0"],
            ["Energy", "0.0", "0.0"]
        ]

        self.table = CTkTable.CTkTable(master=self.trackingframe, row = 5, column=3, values=values, colors=["#1D2B40", "#182438"], header_color="#345B91", text_color="#E5EDF8")
        self.table.grid(row=0, column = 0, columnspan = 2, sticky="ew", pady=6, padx=6)

        self.trackingframe.grid(row=1, pady = 6, padx = 6)
        self.update_vals()
        self.root.mainloop()

    def shutdown(self):
        self.root.quit()
        self.root.destroy()

    def update_vals(self):
        try:
            with open("simulatorstats.json", 'r') as txt:
                try:
                    data = json.load(txt)
                    CAMERAVELOCITY = data["CAMERAVELOCITY"]
                    LIGHTSPEED = data["LIGHTSPEED"]
                    dT = data["DELTATIME"]
                    framerate = data["FRAMERATE"]
                    force = data["FORCE"]
                    acc = data["ACC"]
                    todt = data["TRACKEDOBJDT"]
                    tov = data["TRACKEDOBJV"]
                    mass = data["MASS"]
                    tmass = data["TMASS"]
                    cpoints = data["CPOINTS"]
                    tpoints = data["TPOINTS"]
                except Exception as e:
                    with open("simulatorstats.json", "r") as txt2:
                        if txt2.readline()=="SHUTDOWN":
                            self.shutdown()
                            return
                                   
            velnew = np.linalg.norm(np.array(CAMERAVELOCITY))
            self.velocity.set(f"{roundf(velnew,3)} meters per second")
            self.dt.set(f"1 second for you is {round(dT * framerate,3)} seconds in a stationary reference frame")
            self.framerate.set(f"Running at {framerate:.0f} frames per second")
            self.force.set(f"Force of {force} applied")
            self.acc.set(f"Acceleration of {acc}")
            self.table.insert(1,2,f"{round(todt * framerate,3)} seconds")
            cgamma = 1/math.sqrt(1- (velnew / LIGHTSPEED)**2)
            tgamma = 1/math.sqrt(1- (tov / LIGHTSPEED)**2)
            self.table.insert(3,1,f"{roundf(velnew * mass * cgamma,3)} Newton-seconds")
            self.table.insert(3,2,f"{roundf(tov * tmass * tgamma,3)} Newton-seconds")
            self.table.insert(4,1,f"{roundf((cgamma - 1) * mass * LIGHTSPEED**2,3)} Joules")
            self.table.insert(4,2,f"{roundf((tgamma - 1) * tmass * LIGHTSPEED**2,3)} Joules")
            self.table.insert(2,1,f"{roundf(velnew/LIGHTSPEED,3)}")

            #Plot space-time diagram
            c_x = [i[0] for i in cpoints]
            c_y = [i[1] for i in cpoints]
            t_x = [i[0] for i in tpoints]
            t_y = [i[1] for i in tpoints]
            if self.cameracanvas is None:
                self.cfig = Figure(figsize=(5, 4), dpi=100)
                self.cax = self.cfig.add_subplot(111)
                self.cax.plot(c_x, c_y, marker='o', color='#E06B70', linestyle='')
                self.cax.plot(t_x, t_y, marker='o', color='#6B91C5', linestyle='')
                self.cfig.patch.set_facecolor("#101827")
                self.cax.set_facecolor("#182438")
                self.cax.xaxis.label.set_color("#E5EDF8")
                self.cax.yaxis.label.set_color("#E5EDF8")
                self.cax.title.set_color("#E5EDF8")
                self.cax.grid(color="#293C56")
                self.cax.xaxis.label.set_color("#E5EDF8")
                self.cax.yaxis.label.set_color("#E5EDF8")
                _, x_max = self.cax.get_xlim()
                _, y_max = self.cax.get_ylim()
                largest_max = max(x_max, y_max)
                self.cax.set_xlim(0, largest_max)
                self.cax.set_ylim(0, largest_max)
                self.cameracanvas = FigureCanvasTkAgg(self.cfig, master=self.trackingframe)
                self.cameracanvas.draw()
                self.cameracanvas.get_tk_widget().grid(row=5, column = 0, columnspan=2)
            else:
                self.cax.clear()
                self.cax.plot(c_x, c_y, marker='o', color='#E06B70', linestyle='')
                self.cax.plot(t_x, t_y, marker='o', color='#6B91C5', linestyle='')
                self.cfig.patch.set_facecolor("#101827")
                self.cax.set_facecolor("#182438")
                self.cax.xaxis.label.set_color("#E5EDF8")
                self.cax.yaxis.label.set_color("#E5EDF8")
                self.cax.tick_params(axis='both', colors="#E5EDF8")
                self.cax.title.set_color("#E5EDF8")
                self.cax.grid(color="#293C56")
                self.cax.xaxis.label.set_color("#E5EDF8")
                self.cax.yaxis.label.set_color("#E5EDF8")
                _, x_max = self.cax.get_xlim()
                _, y_max = self.cax.get_ylim()
                largest_max = max(x_max, y_max)
                self.cax.set_xlim(0, largest_max)
                self.cax.set_ylim(0, largest_max)
                self.cax.set_xlabel("Distance from starting position (light-seconds)")
                self.cax.set_ylabel("Time relative to stationary reference frame (seconds)")
                self.cax.set_title("Spacetime Curve")
                self.cameracanvas.draw()

        except Exception as e:
            pass
        self.root.after(25, self.update_vals)

window = TKWindow()