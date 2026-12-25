import multiprocessing
from pathlib import Path
from customtkinter import *
import os
import sys

if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

os.chdir(application_path)


def simworker():
    import simulation
def statsworker():
    import Statswindow
def starworker():
    import createstars
def loadtutorial():
    import about


def start_simulation(filename):
    with open("Scenarios/" + filename + ".json", "r") as txt1:
        text = txt1.readlines()
        with open("spheres.json", "w") as txt2:
            txt2.writelines(text)
    with open("simulatorstats.json", "w") as txt:
        txt.write("GO!")
    global root

    if root is not None:
        root.quit()
        root.destroy()
        root.update()

    p1 = multiprocessing.Process(target=simworker)
    p2 = multiprocessing.Process(target=statsworker)

    p1.start()
    p2.start()

    p1.join()
    with open("simulatorstats.json", "w") as txt:
        txt.write("SHUTDOWN")
    load_file_selector()

def start_starcreation():
    global root

    if root is not None:
        root.quit()
        root.destroy()
        root.update()

    p1 = multiprocessing.Process(target=starworker)

    p1.start()

    p1.join()
    load_file_selector()

def start_tutorial():
    global root

    if root is not None:
        root.quit()
        root.destroy()
        root.update()

    p1 = multiprocessing.Process(target=loadtutorial)

    p1.start()

    p1.join()
    load_file_selector()

root = None


def load_file_selector():
    global root

    
    root = CTk(fg_color="#101827")
    root.title("Aditya's GSET Physics Simulator - Main Menu")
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
    appnameframe = CTkFrame(frame, fg_color="#182438")
    appnameframe.grid(row=0, sticky="ew",padx=5, pady=5)
    appnameframe.grid_columnconfigure(0,weight=1)
    CTkLabel(appnameframe, text="GSET Physics Simulator", text_color="#E5EDF8", anchor="center", font=titlefont).grid(row=0, column=0, sticky="ew", padx=5, pady=5)
    CTkLabel(appnameframe, text="By: Aditya Anand", text_color="#E5EDF8", anchor="center", font=normalfont).grid(row=1, column=0, sticky="ew", padx=5, pady=5)

    scenesframe = CTkFrame(frame, fg_color="transparent")
    
    scenesframe.grid(row=1)
    scenesframe.grid_columnconfigure(0, weight=1)
    scenesframe.grid_columnconfigure(1, weight=1)

    dir_path = Path("Scenarios")

    CTkLabel(scenesframe, text="Scenarios", text_color="#E5EDF8", anchor="w", font=normalfont).grid(row=0, column=0, columnspan = 1, sticky="ew", padx=5, pady=5)

    for idx, file_path in enumerate(sorted(dir_path.iterdir())):
        if file_path.is_file():
            filename = file_path.name.replace(".json", "")
            CTkButton(
                scenesframe,
                text=filename, 
                command=lambda name=filename: start_simulation(name),
                fg_color="#1D2B40", text_color="#E5EDF8", anchor = "w", font=normalfont
            ).grid(row=int(idx / 2) + 1, column=int(idx % 2), sticky="ew", padx=5, pady=5)

    CTkButton(frame, text="Generate New Night Sky Scene", command=start_starcreation, fg_color="#345B91", font=normalfont).grid(row = 10, column=0, sticky="ew", padx=5, pady=5)
    CTkButton(frame, text="About", command=loadtutorial, fg_color="#1D2B40", font=normalfont).grid(row = 11, column=0, sticky="ew", padx=5, pady=5)

    root.mainloop()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    load_file_selector()
    