import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import cv2
import pygame
import time

class CarControlApp:
    def __init__(self, root):
        self.root = root
        self.root.title("2WD Smart Car Control Panel")
        self.root.geometry("900x600")
        self.root.configure(bg="#1e1e1e")

        self.ser = None
        self.camera_on = False
        self.cap = None
        self.gamepad_connected = False

        self.create_ui()
        self.setup_key_bindings()
        self.init_gamepad()
        self.current_move = None
        self.repeat_delay = 150   # milliseconds
        self.repeat_job = None
        self.last_gamepad_cmd = None

    # ---------------- UI ---------------- #
    def create_ui(self):
        title = tk.Label(self.root, text="2WD ROBOT CONTROL SYSTEM",
                         font=("Arial", 18, "bold"),
                         bg="#1e1e1e", fg="white")
        title.pack(pady=10)

        # Top frame (connection)
        top_frame = tk.Frame(self.root, bg="#1e1e1e")
        top_frame.pack()

        self.port_combo = ttk.Combobox(top_frame, width=20)
        self.port_combo.pack(side=tk.LEFT, padx=5)

        refresh_btn = ttk.Button(top_frame, text="Refresh Ports",
                                 command=self.refresh_ports)
        refresh_btn.pack(side=tk.LEFT, padx=5)

        connect_btn = ttk.Button(top_frame, text="Connect",
                                 command=self.connect_bluetooth)
        connect_btn.pack(side=tk.LEFT, padx=5)

        disconnect_btn = ttk.Button(top_frame, text="Disconnect",
                                    command=self.disconnect_bluetooth)
        disconnect_btn.pack(side=tk.LEFT, padx=5)

        # Main frame
        main_frame = tk.Frame(self.root, bg="#1e1e1e")
        main_frame.pack(pady=20)

        # Control Frame
        control_frame = tk.Frame(main_frame, bg="#2d2d2d", padx=20, pady=20)
        control_frame.pack(side=tk.LEFT, padx=20)

        tk.Label(control_frame, text="Movement (WASD)",
                 bg="#2d2d2d", fg="white",
                 font=("Arial", 12)).pack(pady=5)

        tk.Label(control_frame, text="""
W - Forward
S - Backward
A - Left
D - Right

Arrow Keys - Servo Control
C - Toggle Camera
""", bg="#2d2d2d", fg="white",
                 justify="left").pack()

        # Camera Frame
        self.camera_frame = tk.Frame(main_frame, bg="black",
                                     width=400, height=300)
        self.camera_frame.pack(side=tk.RIGHT)
        self.camera_label = tk.Label(self.camera_frame)
        self.camera_label.pack()

        self.refresh_ports()

    # ---------------- Serial ---------------- #
    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        port_list = [port.device for port in ports]
        self.port_combo['values'] = port_list

    def connect_bluetooth(self):
        try:
            port = self.port_combo.get()
            self.ser = serial.Serial(port, 9600, timeout=1)
            messagebox.showinfo("Success", "Connected to HC-05")
        except:
            messagebox.showerror("Error", "Connection Failed")

    def disconnect_bluetooth(self):
        if self.ser:
            self.ser.close()
            self.ser = None
            messagebox.showinfo("Disconnected", "Bluetooth Disconnected")

    def send_command(self, cmd):
        if self.ser:
            try:
                self.ser.write(cmd.encode())
            except:
                pass
    def start_move(self, cmd):
        if self.current_move != cmd:
            self.current_move = cmd
            self.send_command(cmd)
            self.schedule_repeat()

    def schedule_repeat(self):
        if self.current_move is not None:
            self.send_command(self.current_move)
            self.repeat_job = self.root.after(self.repeat_delay, self.schedule_repeat)

    def stop_move(self):
        if self.repeat_job:
            self.root.after_cancel(self.repeat_job)
            self.repeat_job = None

        self.send_command("S")
        self.current_move = None
    # ---------------- Keyboard Controls ---------------- #
    def setup_key_bindings(self):

        # --- Movement Keys ---
        self.root.bind("<KeyPress-w>", lambda e: self.start_move("F"))
        self.root.bind("<KeyRelease-w>", lambda e: self.stop_move())

        self.root.bind("<KeyPress-s>", lambda e: self.start_move("B"))
        self.root.bind("<KeyRelease-s>", lambda e: self.stop_move())

        self.root.bind("<KeyPress-a>", lambda e: self.start_move("L"))
        self.root.bind("<KeyRelease-a>", lambda e: self.stop_move())

        self.root.bind("<KeyPress-d>", lambda e: self.start_move("R"))
        self.root.bind("<KeyRelease-d>", lambda e: self.stop_move())

        # --- Servo Controls (single step per press) ---
        self.root.bind("<Up>", lambda e: self.send_command("U"))
        self.root.bind("<Down>", lambda e: self.send_command("D"))
        self.root.bind("<Left>", lambda e: self.send_command("T"))
        self.root.bind("<Right>", lambda e: self.send_command("Y"))

        self.root.bind("<KeyPress-c>", lambda e: self.toggle_camera())

    # ---------------- Camera ---------------- #
    def toggle_camera(self):
        if not self.camera_on:
            self.cap = cv2.VideoCapture(0)
            self.camera_on = True
            self.update_camera()
        else:
            self.camera_on = False
            if self.cap:
                self.cap.release()
            self.camera_label.config(image="")

    def update_camera(self):
        if self.camera_on:
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.resize(frame, (400, 300))
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                img = cv2.imencode('.png', img)[1].tobytes()
                photo = tk.PhotoImage(data=img)
                self.camera_label.configure(image=photo)
                self.camera_label.image = photo
            self.root.after(10, self.update_camera)

    # ---------------- Gamepad ---------------- #
    def init_gamepad(self):
        pygame.init()
        pygame.joystick.init()
        threading.Thread(target=self.gamepad_loop, daemon=True).start()

    def gamepad_loop(self):
        while True:
            pygame.event.pump()

            if pygame.joystick.get_count() > 0:
                joystick = pygame.joystick.Joystick(0)
                joystick.init()

                y_axis = joystick.get_axis(1)
                x_axis = joystick.get_axis(0)

                cmd = None

                if y_axis < -0.6:
                    cmd = "F"
                elif y_axis > 0.6:
                    cmd = "B"
                elif x_axis < -0.6:
                    cmd = "L"
                elif x_axis > 0.6:
                    cmd = "R"
                else:
                    cmd = "S"

                # Send only if command changed
                if cmd != self.last_gamepad_cmd:
                    self.send_command(cmd)
                    self.last_gamepad_cmd = cmd

            time.sleep(0.05)  # Small delay for stability


# ---------------- Run App ---------------- #
if __name__ == "__main__":
    root = tk.Tk()
    app = CarControlApp(root)
    root.mainloop()