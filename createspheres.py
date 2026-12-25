import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import json
from customtkinter import *

class SphereApp:
    def __init__(self, root):
        self.root = root
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.spheres = []

        control = CTkFrame(root, fg_color="transparent")
        control.pack(side=tk.LEFT)
        titlefont = CTkFont(
            family="Inter",
            size=28,
            weight="bold",
            slant="roman",
            underline=False,
            overstrike=False
        )
        normalfont = CTkFont(
            family="Inter",
            size=15,
            weight="normal",
            slant="roman",
            underline=False,
            overstrike=False
        )

        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Radius").grid(padx = 6, pady = 6, row=0, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Center X").grid(padx = 6, pady = 6, row=1, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Center Y").grid(padx = 6, pady = 6, row=2, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Center Z").grid(padx = 6, pady = 6, row=3, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Mass").grid(padx = 6, pady = 6, row = 4, column = 0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Initial Velocity - format (vx, vy, vz)").grid(padx = 6, pady = 6, row = 5, column = 0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Force Controlled by Keyboard?").grid(padx = 6, pady = 6, row = 6, column = 0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Tracked object?").grid(padx = 6, pady = 6, row=7, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Camera mass (camera is at (0,0,0))").grid(padx = 6, pady = 6, row=8, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Camera Velocity - format (vx, vy, vz)").grid(padx = 6, pady = 6, row=9, column=0)
        CTkLabel(control, text_color="#E5EDF8", anchor="center", font=normalfont, text="Camera Force Control").grid(padx = 6, pady = 6, row=10, column=0)

        self.radius = tk.StringVar(value="1200000000")
        self.cx = tk.StringVar(value="0")
        self.cy = tk.StringVar(value="0")
        self.cz = tk.StringVar(value="0")
        self.mass = tk.StringVar(value="0.1")
        self.velocity = tk.StringVar(value="(0, 0, 0)")
        self.force = tk.BooleanVar(value = False)
        self.tracked = tk.BooleanVar(value = False)
        self.cammass = tk.StringVar(value="0.1")
        self.camvel = tk.StringVar(value="(0, 0, 0)")
        self.camforce = tk.BooleanVar(value = True)


        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.radius).grid(padx = 6, pady = 6, row=0, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.cx).grid(padx = 6, pady = 6, row=1, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.cy).grid(padx = 6, pady = 6, row=2, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.cz).grid(padx = 6, pady = 6, row=3, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.mass).grid(padx = 6, pady = 6, row=4, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.velocity).grid(padx = 6, pady = 6, row=5, column=1)
        CTkCheckBox(control, variable=self.force, width=10, text="").grid(padx = 6, pady = 6, row=6, column=1)
        CTkCheckBox(control, variable=self.tracked, width=10, text="").grid(padx = 6, pady = 6, row=7, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.cammass).grid(padx = 6, pady = 6, row=8, column=1)
        CTkEntry(control, fg_color="#1D2B40", text_color="#E5EDF8", border_color="#536780", border_width=1, textvariable=self.camvel).grid(padx = 6, pady = 6, row=9, column=1)
        CTkCheckBox(control, variable=self.camforce, width=10, text="").grid(padx = 6, pady = 6, row=10, column=1)

        CTkButton(control, text="Add Sphere", fg_color="#1D2B40", text_color="#E5EDF8", font=normalfont, command=self.add_sphere).grid(padx = 6, pady = (10, 6), 
            row=11, column=0, columnspan=3, sticky="ew"
        )

        CTkButton(control, text="Clear All", fg_color="#1D2B40", text_color="#E5EDF8", font=normalfont, command=self.clear).grid(padx = 6, pady = 6, 
            row=12, column=0, columnspan=3, sticky="ew"
        )
        CTkButton(control, text="Remove Last Object", fg_color="#1D2B40", text_color="#E5EDF8", font=normalfont, command=self.remove_sphere).grid(padx = 6, pady = 6, 
            row=13, column=0, columnspan=3, sticky="ew"
        )


        self.fig = plt.Figure(figsize=(6, 6))
        self.ax = self.fig.add_subplot(111, projection="3d")
        
        self.ax.set_xlim(-25920000000, 25920000000)
        self.ax.set_ylim(-25920000000, 25920000000)
        self.ax.set_zlim(-25920000000, 25920000000)
        self.fig.patch.set_facecolor("#101827")
        self.ax.set_facecolor("#182438")
        self.ax.xaxis.label.set_color("#E5EDF8")
        self.ax.yaxis.label.set_color("#E5EDF8")
        self.ax.tick_params(axis="x", colors="#E5EDF8")
        self.ax.tick_params(axis="y", colors="#E5EDF8")
        self.ax.tick_params(axis="z", colors="#E5EDF8")
        self.ax.xaxis.label.set_color("#E5EDF8")
        self.ax.yaxis.label.set_color("#E5EDF8")
        self.ax.zaxis.label.set_color("#E5EDF8")
        self.ax.title.set_color("#E5EDF8")
        self.ax.grid(color="#293C56")

        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.redraw()

    def sphere_mesh(self, radius, cx, cy, cz):
        u = np.linspace(0, 2 * np.pi, 40)
        v = np.linspace(0, np.pi, 40)

        x = radius * np.outer(np.cos(u), np.sin(v)) + cx
        y = radius * np.outer(np.sin(u), np.sin(v)) + cy
        z = radius * np.outer(np.ones_like(u), np.cos(v)) + cz

        return x, y, z

    def add_sphere(self):
        try:
            r = float(self.radius.get())
            cx = float(self.cx.get())
            cy = float(self.cy.get())
            cz = float(self.cz.get())
            mass = float(self.mass.get())
            velocity = self.velocity.get()
            force = self.force.get()
            tracked = self.tracked.get()
        except ValueError:
            return

        self.spheres.append((r, cx, cy, cz, mass, velocity, force, tracked))
        self.redraw()

    def remove_sphere(self):
        self.spheres.pop()
        self.redraw()

    def clear(self):
        self.spheres.clear()
        self.ax.set_xlim(-25920000000, 25920000000)
        self.ax.set_ylim(-25920000000, 25920000000)
        self.ax.set_zlim(-25920000000, 25920000000)
        self.redraw()

    def redraw(self):
        self.ax.clear()

        colors = plt.cm.tab10(np.linspace(0, 1, max(len(self.spheres), 1)))

        for i, (r, cx, cy, cz, mass, velocity, force, tracked) in enumerate(self.spheres):
            x, y, z = self.sphere_mesh(r, cx, cy, cz)
            self.ax.plot_surface(
                x,
                y,
                z,
                color=colors[i % len(colors)],
                edgecolor="k",
                linewidth=0.2,
                alpha=0.7,
            )

        self.ax.set_xlabel("X", color="#E5EDF8")
        self.ax.set_ylabel("Y", color="#E5EDF8")
        self.ax.set_zlabel("Z", color="#E5EDF8")
        self.ax.xaxis.get_offset_text().set_color("#E5EDF8")
        self.ax.yaxis.get_offset_text().set_color("#E5EDF8")
        self.ax.zaxis.get_offset_text().set_color("#E5EDF8")
        self.ax.set_box_aspect([1, 1, 1])

        if self.spheres:
            pts = []
            for r, cx, cy, cz, _, _2, _3, _4 in self.spheres:
                pts.extend([
                    (cx - r, cy - r, cz - r),
                    (cx + r, cy + r, cz + r),
                ])
            pts = np.array(pts)

            self.ax.set_xlim(-25920000000, 25920000000)
            self.ax.set_ylim(-25920000000, 25920000000)
            self.ax.set_zlim(-25920000000, 25920000000)
        else:
            self.ax.set_xlim(-25920000000, 25920000000)
            self.ax.set_ylim(-25920000000, 25920000000)
            self.ax.set_zlim(-25920000000, 25920000000)

        self.canvas.draw()

    def on_close(self):
        with open("spheres.json", "w") as txt:
            json.dump({"spheres":self.spheres, "camera": {"mass": float(self.cammass.get()),"velocity": self.camvel.get(), "forcecontrol": self.camforce.get()}}, txt)
        self.root.destroy()

root = CTk(fg_color="#101827")
root.title("Aditya's GSET Physics Simulator - Create Night Sky")
app = SphereApp(root)
root.mainloop()