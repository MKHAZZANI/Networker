import customtkinter
from network_monitor import NetworkMonitor
import time
import tkinter
from pystray import MenuItem as item
import pystray
from PIL import Image
import threading

class App(customtkinter.CTk):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor
        self._start_x = 0
        self._start_y = 0

        self.title("Networker")
        self.geometry("280x300")
        self.attributes("-topmost", True)
        self.overrideredirect(True) # Creates a borderless window

        customtkinter.set_appearance_mode("dark")
        small_font = ("Arial", 10)

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # --- Quality --- #
        self.quality_label = customtkinter.CTkLabel(self, text="Quality:", font=small_font)
        self.quality_label.grid(row=0, column=0, padx=5, pady=2, sticky="w")
        self.quality_value = customtkinter.CTkLabel(self, text="...", text_color="white", font=small_font)
        self.quality_value.grid(row=0, column=1, padx=5, pady=2, sticky="e")

        # --- Ping --- #
        self.ping_label = customtkinter.CTkLabel(self, text="Ping:", font=small_font)
        self.ping_label.grid(row=1, column=0, padx=5, pady=2, sticky="w")
        self.ping_stats = customtkinter.CTkLabel(self, text="...", font=small_font)
        self.ping_stats.grid(row=1, column=1, padx=5, pady=2, sticky="e")

        # --- Download --- #
        self.download_label = customtkinter.CTkLabel(self, text="Down:", font=small_font)
        self.download_label.grid(row=2, column=0, padx=5, pady=2, sticky="w")
        self.download_stats = customtkinter.CTkLabel(self, text="...", font=small_font)
        self.download_stats.grid(row=2, column=1, padx=5, pady=2, sticky="e")
        self.download_progress = customtkinter.CTkProgressBar(self, orientation="horizontal", height=5)
        self.download_progress.grid(row=3, column=0, columnspan=2, padx=5, pady=1, sticky="ew")
        self.download_progress.set(0)

        # --- Upload --- #
        self.upload_label = customtkinter.CTkLabel(self, text="Up:", font=small_font)
        self.upload_label.grid(row=4, column=0, padx=5, pady=2, sticky="w")
        self.upload_stats = customtkinter.CTkLabel(self, text="...", font=small_font)
        self.upload_stats.grid(row=4, column=1, padx=5, pady=2, sticky="e")
        self.upload_progress = customtkinter.CTkProgressBar(self, orientation="horizontal", height=5)
        self.upload_progress.grid(row=5, column=0, columnspan=2, padx=5, pady=1, sticky="ew")
        self.upload_progress.set(0)
        
        # --- Total Data --- #
        self.total_data_label = customtkinter.CTkLabel(self, text="Total D/U:", font=small_font)
        self.total_data_label.grid(row=6, column=0, padx=5, pady=2, sticky="w")
        self.total_data_value = customtkinter.CTkLabel(self, text="...", font=small_font)
        self.total_data_value.grid(row=6, column=1, padx=5, pady=2, sticky="e")

        self.update_ui()
        
        self.bind("<Button-1>", self.on_mouse_press)
        self.bind("<B1-Motion>", self.on_mouse_drag)
        self.bind("<Button-3>", self.show_context_menu)

        self.context_menu = tkinter.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Change Ping Target", command=self.change_ping_target)
        self.context_menu.add_command(label="Toggle Theme", command=self.toggle_theme)
        self.context_menu.add_command(label="Export to CSV", command=self.export_to_csv)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Exit", command=self.exit_app)

    def show_context_menu(self, event):
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def change_ping_target(self):
        dialog = customtkinter.CTkInputDialog(text="Enter new ping target:", title="Ping Target")
        new_target = dialog.get_input()
        if new_target:
            self.monitor.ping_target = new_target
            self.monitor.transmitter.destination = new_target

    def toggle_theme(self):
        if customtkinter.get_appearance_mode() == "Dark":
            customtkinter.set_appearance_mode("light")
        else:
            customtkinter.set_appearance_mode("dark")

    def export_to_csv(self):
        filename = tkinter.filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            self.monitor.export_to_csv(filename)

    def on_mouse_press(self, event):
        self._start_x = event.x
        self._start_y = event.y

    def on_mouse_drag(self, event):
        x = self.winfo_x() + (event.x - self._start_x)
        y = self.winfo_y() + (event.y - self._start_y)
        self.geometry(f"+{x}+{y}")

    def update_ui(self):
        # Quality
        ping = self.monitor.ping_latency
        if ping == 0:
            quality = "Offline"
            color = "red"
        elif ping <= 30:
            quality = "Excellent"
            color = "green"
        elif ping <= 100:
            quality = "Good"
            color = "yellow"
        elif ping <= 250:
            quality = "Fair"
            color = "orange"
        else:
            quality = "Poor"
            color = "red"
        self.quality_value.configure(text=quality, text_color=color)

        # Ping
        ping_text = f"{self.monitor.ping_latency:.0f}ms"
        if self.monitor.min_ping is not None:
            ping_text += f" (Min:{self.monitor.min_ping:.0f} Max:{self.monitor.max_ping:.0f} Avg:{self.monitor.get_avg_ping():.0f})"
        self.ping_stats.configure(text=ping_text)

        # Speeds
        down_speed = self.monitor.download_speed
        up_speed = self.monitor.upload_speed
        down_text = f"{down_speed:.1f} Mbps"
        if self.monitor.min_download is not None:
            down_text += f" (Min:{self.monitor.min_download:.1f} Max:{self.monitor.max_download:.1f} Avg:{self.monitor.get_avg_download():.1f})"
        self.download_stats.configure(text=down_text)
        self.download_progress.set(down_speed / 100) # Assuming max 100Mbps for progress bar

        up_text = f"{up_speed:.1f} Mbps"
        if self.monitor.min_upload is not None:
            up_text += f" (Min:{self.monitor.min_upload:.1f} Max:{self.monitor.max_upload:.1f} Avg:{self.monitor.get_avg_upload():.1f})"
        self.upload_stats.configure(text=up_text)
        self.upload_progress.set(up_speed / 50) # Assuming max 50Mbps for progress bar
        
        # Total Data
        total_down = self.monitor.total_received / (1024*1024*1024) # GB
        total_up = self.monitor.total_sent / (1024*1024*1024) # GB
        self.total_data_value.configure(text=f"{total_down:.2f} GB / {total_up:.2f} GB")

        self.after(1000, self.update_ui)

    def on_closing(self):
        self.withdraw()

    def show_window(self):
        self.deiconify()

    def exit_app(self):
        self.monitor.stop()
        self.icon.stop()
        self.destroy()

    def setup_tray(self):
        image = Image.open("icon.png")
        menu = (item('Show', self.show_window, default=True), item('Exit', self.exit_app))
        self.icon = pystray.Icon("name", image, "Networker", menu)
        tray_thread = threading.Thread(target=self.icon.run)
        tray_thread.daemon = True
        tray_thread.start()

if __name__ == "__main__":
    monitor = NetworkMonitor()
    monitor.start()
    app = App(monitor)
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.setup_tray()
    app.mainloop()