import tkinter as tk
from customtkinter import *

root = CTk(fg_color="#101827")
root.title("Aditya's GSET Physics Simulator - About")
root.minsize(750, 400)
root.maxsize(750, 900)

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

frame = CTkFrame(root, bg_color="#101827", fg_color="#101827")
frame.pack(padx=12, pady=12)
frame.grid_columnconfigure(0,weight=1)

appnameframe = CTkFrame(frame, fg_color="#182438")
appnameframe.grid(row=0, sticky="ew",padx=5, pady=5)
appnameframe.grid_columnconfigure(0,weight=1)
CTkLabel(appnameframe, text="GSET Physics Simulator", text_color="#E5EDF8", anchor="center", font=titlefont).grid(row=0, column=0, sticky="ew", padx=5, pady=5)
CTkLabel(appnameframe, text="By: Aditya Anand", text_color="#E5EDF8", anchor="center", font=normalfont).grid(row=1, column=0, sticky="ew", padx=5, pady=5)

tabview = CTkTabview(
    frame,
    fg_color="#182438",
    segmented_button_fg_color="#101827",
    segmented_button_unselected_color="#1D2B40",
    segmented_button_selected_color="#345B91",
    segmented_button_unselected_hover_color="#293C56",
    segmented_button_selected_hover_color="#416FAE",
    text_color="#E5EDF8",
    text_color_disabled="#64748B",
    corner_radius=8,
    border_width=0
)
tabview.grid(row = 1)

tabview.add("Overview")
tabview.add("Scenarios")
tabview.add("Simulation Window")
tabview.add("Stats Window")
tabview.set("Overview")

tabview._segmented_button.grid(row=0, column=0, columnspan=3, sticky="ew", pady=6)



CTkLabel(tabview.tab("Overview"), text= '''
Welcome to my GSET Physics Simulator! This includes the special relativistic concepts that we looked at in GSET in a space setting, such as:
- Time dialation
- Length contraction
- Relativistic acceleration
- Momentum & energy adjustments
- Relative velocity adjustments
''', justify="left", text_color="#E5EDF8", font=normalfont, wraplength=680).pack()

CTkLabel(tabview.tab("Scenarios"), text= '''
The app comes with many scenarios, each one with many different stars, modelled as perfect spheres, that each have a position and velocity and can collide with each other. When you click on a scenario, two windows will open: the simulation window and statistics window.
''', justify="left", text_color="#E5EDF8", font=normalfont, wraplength=680).pack()

CTkLabel(tabview.tab("Simulation Window"), text= '''
In the simulation window, you can control your camera and see these stars move.
- W and S apply force in the +x and -x axes respectively
- D and A apply force in the +z and -z axes respectively
- Q and E apply force in the +y and -y axes respectively
- The mouse can be used to rotate along pitch and yaw axes.
- To exit, hit escape.
Time and distances shown in the simulation window reflect what a person moving along the camera's path would be expected to see. These stars can collide with each other (all collisions are perfectly elastic).
''', justify="left", text_color="#E5EDF8", font=normalfont, wraplength=680).pack()

CTkLabel(tabview.tab("Stats Window"), text= '''
With the simulation window, the statistics window will open. You will see your velocity, β(v/c), and the framerate. The time experienced in a stationary reference frame relative to the program's coordinate system for every second you experience is shown. Force and acceleration vectors are displayed below that.

There is an object in the simulation shaded in red rather than white. This is your "tracked object" that recieves additional stats. For both the camera and tracked object, the following stats are shown:
1. Time passed for that object in one camera-second
2. Beta for that object
3. The object's momentum
4. The object's energy

Below that, a spacetime curve is shown. Distances here are measured in light-seconds. The blue line represents the camera while the red line is the tracked object.
''', justify="left", text_color="#E5EDF8", font=normalfont,wraplength=680).pack()

CTkLabel(frame, text = "To exit this window, hit escape", justify="center", text_color="#E5EDF8", font=normalfont, wraplength=680).grid(row=2, pady = 6)

root.bind("<Escape>", lambda event: root.destroy())

root.mainloop()