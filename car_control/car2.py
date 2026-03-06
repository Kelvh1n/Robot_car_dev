#main code 6th march 2026
import customtkinter as ctk
from PIL import Image
import serial
import serial.tools.list_ports
import threading
import cv2
import pygame
import time

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

class CarControlApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("2WD Robotics Control Console")
        self.geometry("1100x700")
        self.configure(fg_color="#0a0a0a")

        self.ser = None
        self.connected = False
        self.camera_on = False
        self.cap = None

        self.current_move = None
        self.repeat_delay = 25
        self.repeat_job = None
        self.last_gamepad_cmd = None

        self.create_ui()
        self.setup_key_bindings()
        self.init_gamepad()

    # ================= UI ================= #
    def create_ui(self):
        # Configure grid for main layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # ----- Sidebar (Left Panel) -----
        self.sidebar_frame = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color="#141414")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(6, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="2WD ROBOTICS\nCONSOLE", font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"), text_color="#00FFAA")
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 30))

        # Connection Settings
        self.lbl_port = ctk.CTkLabel(self.sidebar_frame, text="COM Port:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#aaaaaa")
        self.lbl_port.grid(row=1, column=0, padx=20, pady=(10, 0), sticky="w")
        
        self.port_combo = ctk.CTkComboBox(self.sidebar_frame, values=[], fg_color="#222222", border_color="#333333", button_color="#333333", button_hover_color="#444444")
        self.port_combo.grid(row=2, column=0, padx=20, pady=(5, 15), sticky="ew")

        self.btn_refresh = ctk.CTkButton(self.sidebar_frame, text="Refresh Ports", command=self.refresh_ports, fg_color="#2a2a2a", hover_color="#3a3a3a", border_width=1, border_color="#444444")
        self.btn_refresh.grid(row=3, column=0, padx=20, pady=(0, 15), sticky="ew")

        self.btn_connect = ctk.CTkButton(self.sidebar_frame, text="Connect", command=self.connect_bluetooth, fg_color="#00cc88", text_color="black", hover_color="#00FFAA", font=ctk.CTkFont(weight="bold"))
        self.btn_connect.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="ew")

        self.btn_disconnect = ctk.CTkButton(self.sidebar_frame, text="Disconnect", command=self.disconnect_bluetooth, fg_color="transparent", border_width=1, border_color="#ff4444", text_color="#ff4444", hover_color="#331111")
        self.btn_disconnect.grid(row=5, column=0, padx=20, pady=(0, 20), sticky="ew")
        
        # Status
        self.status_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="#1a1a1a", corner_radius=10)
        self.status_frame.grid(row=7, column=0, padx=20, pady=20, sticky="ew")
        self.status_indicator = ctk.CTkLabel(self.status_frame, text="●", font=ctk.CTkFont(size=20), text_color="#ff4444")
        self.status_indicator.pack(side="left", padx=(15, 5), pady=10)
        self.status_label = ctk.CTkLabel(self.status_frame, text="Disconnected", font=ctk.CTkFont(size=14, weight="bold"), text_color="#ff4444")
        self.status_label.pack(side="left", pady=10)

        # ----- Main Area -----
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=0)

        # Camera Display
        self.camera_frame = ctk.CTkFrame(self.main_frame, corner_radius=15, fg_color="#111111", border_width=2, border_color="#222")
        self.camera_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 20))
        self.camera_frame.grid_rowconfigure(0, weight=1)
        self.camera_frame.grid_columnconfigure(0, weight=1)

        self.camera_label = ctk.CTkLabel(self.camera_frame, text="CAMERA OFFLINE\n\nPRESS 'C' TO TOGGLE", font=ctk.CTkFont(family="Consolas", size=18, weight="bold"), text_color="#444444")
        self.camera_label.grid(row=0, column=0)

        # Controls Info Panel
        self.controls_frame = ctk.CTkFrame(self.main_frame, height=120, corner_radius=15, fg_color="#141414", border_width=1, border_color="#222")
        self.controls_frame.grid(row=1, column=0, sticky="sew")
        self.controls_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._create_control_hint(self.controls_frame, "W A S D", "Movement", 0, 0)
        self._create_control_hint(self.controls_frame, "ARROWS", "Servo Control", 0, 1)
        self._create_control_hint(self.controls_frame, "C", "Toggle Camera", 0, 2)
        self._create_control_hint(self.controls_frame, "GAMEPAD", "Left Stick Y/X", 0, 3)
        
        self.refresh_ports()

    def _create_control_hint(self, parent, key, desc, row, col):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, pady=25, padx=20, sticky="w")
        
        icon_frame = ctk.CTkFrame(frame, fg_color="#222", corner_radius=6)
        icon_frame.pack(side="left", padx=(0, 15))
        
        ctk.CTkLabel(icon_frame, text=key, font=ctk.CTkFont(family="Consolas", size=15, weight="bold"), text_color="#00FFAA").pack(padx=10, pady=5)
        
        ctk.CTkLabel(frame, text=desc, font=ctk.CTkFont(size=14, weight="bold"), text_color="#888888").pack(side="left")

    # ================= SERIAL ================= #
    def refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        port_list = [p.device for p in ports]
        if port_list:
            self.port_combo.configure(values=port_list)
            self.port_combo.set(port_list[0])
        else:
            self.port_combo.configure(values=["No ports available"])
            self.port_combo.set("No ports available")

    def connect_bluetooth(self):
        port = self.port_combo.get()
        if not port or port == "No ports available":
            return
        try:
            self.ser = serial.Serial(port, 9600, timeout=0)
            self.connected = True
            
            # Update UI state
            self.status_indicator.configure(text_color="#00FFAA")
            self.status_label.configure(text="Connected", text_color="#00FFAA")
            self.status_frame.configure(border_width=1, border_color="#004422")
            self.camera_frame.configure(border_color="#00FFAA")
            self.btn_connect.configure(state="disabled")
            
        except Exception as e:
            print(f"Connection failed: {e}")
            self.handle_disconnect()

    def disconnect_bluetooth(self):
        self.handle_disconnect()

    def handle_disconnect(self):
        self.connected = False
        if self.ser:
            try:
                self.ser.close()
            except:
                pass
        self.ser = None
        
        # Update UI state
        self.status_indicator.configure(text_color="#ff4444")
        self.status_label.configure(text="Disconnected", text_color="#ff4444")
        self.status_frame.configure(border_width=0)
        self.camera_frame.configure(border_color="#222")
        self.btn_connect.configure(state="normal")

    def send_command(self, cmd):
        if not self.connected or not self.ser:
            return
        try:
            self.ser.write(cmd.encode())
        except:
            self.handle_disconnect()

    # ================= MOVEMENT ================= #
    def setup_key_bindings(self):
        self.bind("<KeyPress-a>", lambda e: self.start_move("F"))
        self.bind("<KeyRelease-a>", lambda e: self.stop_move())

        self.bind("<KeyPress-d>", lambda e: self.start_move("B"))
        self.bind("<KeyRelease-d>", lambda e: self.stop_move())

        self.bind("<KeyPress-w>", lambda e: self.start_move("L"))
        self.bind("<KeyRelease-w>", lambda e: self.stop_move())

        self.bind("<KeyPress-s>", lambda e: self.start_move("R"))
        self.bind("<KeyRelease-s>", lambda e: self.stop_move())

        self.bind("<Up>", lambda e: self.send_command("U"))
        self.bind("<Down>", lambda e: self.send_command("D"))
        self.bind("<Left>", lambda e: self.send_command("T"))
        self.bind("<Right>", lambda e: self.send_command("Y"))

        self.bind("<KeyPress-c>", lambda e: self.toggle_camera())
        self.bind("<KeyPress-C>", lambda e: self.toggle_camera())

    def start_move(self, cmd):
        if self.current_move != cmd:
            self.current_move = cmd
            self.send_command(cmd)
            self.schedule_repeat()

    def schedule_repeat(self):
        if self.current_move:
            self.send_command(self.current_move)
            self.repeat_job = self.after(self.repeat_delay, self.schedule_repeat)

    def stop_move(self):
        if self.repeat_job:
            self.after_cancel(self.repeat_job)
            self.repeat_job = None
        self.send_command("S")
        self.current_move = None

    # ================= CAMERA ================= #
    def toggle_camera(self):
        if not self.camera_on:
            self.cap = cv2.VideoCapture(0)
            if self.cap.isOpened():
                self.camera_on = True
                self.camera_label.configure(text="")
                self.update_camera()
            else:
                self.camera_label.configure(text="CAMERA ERROR\n\nCOULD NOT ATTACH TO DEVICE", text_color="#ff4444")
        else:
            self.camera_on = False
            if self.cap:
                self.cap.release()
            self.camera_label.configure(image=None, text="CAMERA OFFLINE\n\nPRESS 'C' TO TOGGLE", text_color="#444444")

    def update_camera(self):
        if self.camera_on and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                cam_w = self.camera_frame.winfo_width()
                cam_h = self.camera_frame.winfo_height()
                
                # Make sure we don't resize to zero
                if cam_w > 20 and cam_h > 20:
                    frame = cv2.resize(frame, (cam_w - 6, cam_h - 6))
                else:
                    frame = cv2.resize(frame, (640, 480))
                    
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                img = Image.fromarray(frame)
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(img.width, img.height))
                
                self.camera_label.configure(image=ctk_img, text="")
                
            self.after(15, self.update_camera)

    # ================= GAMEPAD ================= #
    def init_gamepad(self):
        try:
            pygame.init()
            pygame.joystick.init()
            threading.Thread(target=self.gamepad_loop, daemon=True).start()
        except:
            print("Pygame/Gamepad init failed")

    def gamepad_loop(self):
        while True:
            try:
                pygame.event.pump()
                if pygame.joystick.get_count() > 0 and self.connected:
                    joystick = pygame.joystick.Joystick(0)
                    try:
                        joystick.init()
                    except:
                        pass

                    y = joystick.get_axis(1)
                    x = joystick.get_axis(0)

                    cmd = None

                    if y < -0.6:
                        cmd = "F"
                    elif y > 0.6:
                        cmd = "B"
                    elif x < -0.6:
                        cmd = "L"
                    elif x > 0.6:
                        cmd = "R"
                    else:
                        cmd = "S"

                    if cmd != self.last_gamepad_cmd:
                        self.send_command(cmd)
                        self.last_gamepad_cmd = cmd
            except:
                pass
            time.sleep(0.05)


if __name__ == "__main__":
    app = CarControlApp()
    app.mainloop()