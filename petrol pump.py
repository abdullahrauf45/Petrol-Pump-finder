import tkinter as tk
from tkinter import messagebox
import pandas as pd
import numpy as np
import webbrowser
import http.server
import socketserver
import threading
import json
import os
import time

# Load CSV
csv_path = "final_petrol_pumps_isb_lhr.csv"
pump_data = pd.read_csv(csv_path)
pump_data.columns = pump_data.columns.str.strip()

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2)**2
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c

# Location Retrieval (system default browser)
def start_location_server():
    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_POST(self):
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            coords = json.loads(post_data)
            with open("user_location.json", "w") as f:
                json.dump(coords, f)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Location received")

    PORT = 8000
    server = socketserver.TCPServer(("", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    html = """
    <html><body><script>
    navigator.geolocation.getCurrentPosition(pos => {
        fetch('/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lat: pos.coords.latitude, lon: pos.coords.longitude })
        }).then(() => window.close());
    });
    </script><h3 style='font-family:sans-serif;'>Fetching Location...</h3></body></html>
    """
    with open("location.html", "w") as f:
        f.write(html)

    # Use system's default browser instead of forcing Chrome
    webbrowser.open_new_tab("http://localhost:8000/location.html")

    for _ in range(20):
        if os.path.exists("user_location.json"):
            with open("user_location.json") as f:
                data = json.load(f)
                return [data["lat"], data["lon"]]
        time.sleep(1)

    return None

# Nearest pump calculation
def find_nearest_pump(user_location):
    data_copy = pump_data.copy()
    data_copy['Distance_km'] = data_copy.apply(
        lambda row: haversine(user_location[0], user_location[1], row['Latitude'], row['Longitude']), axis=1)
    return data_copy.loc[data_copy['Distance_km'].idxmin()]

# Open Maps
def open_google_maps(user_location, pump_location):
    url = f"https://www.google.com/maps/dir/{user_location[0]},{user_location[1]}/{pump_location['Latitude']},{pump_location['Longitude']}"
    webbrowser.open(url)  # use default browser

def on_hover(event, btn, enter=True):
    btn.config(bg="#00e6b8" if enter else "#00FFAA")

# Locate button action
def locate_and_display():
    global nearest_pump, user_location
    progress_label.config(text="📡 Locating...")
    window.update()
    user_location = start_location_server()

    if not user_location:
        messagebox.showerror("Location Error", "⚠️ Unable to fetch location. Please allow GPS access.")
        return

    progress_label.config(text="⛽ Searching for nearest petrol pump...")
    window.update()
    time.sleep(0.5)

    nearest_pump = find_nearest_pump(user_location)
    result = f"""Nearest Petrol Pump:

🏷 Name: {nearest_pump['Name']}
📍 Address: {nearest_pump['Address']}
📏 Distance: {nearest_pump['Distance_km']:.2f} km
🌐 Location: {nearest_pump['Latitude']:.6f}, {nearest_pump['Longitude']:.6f}"""
    result_label.config(text=result)
    open_button.config(state="normal")
    progress_label.config(text="✅ Tap below to open in Google Maps")

# GUI animation: fade text in/out
def animate_title():
    colors = ["#00FFDD", "#00DDE6", "#00BBFF", "#00DDE6"]
    def cycle(index=0):
        title_label.config(fg=colors[index % len(colors)])
        window.after(400, lambda: cycle(index + 1))
    cycle()

# GUI
def main_gui():
    global window, title_label, progress_label, result_label, open_button

    window = tk.Tk()
    window.title("Petrol Pump Finder")
    window.geometry("600x530")
    window.configure(bg="#10141A")
    window.resizable(False, False)

    title_label = tk.Label(window, text="⛽ PETROL PUMP FINDER ⛽", font=("Segoe UI", 22, "bold"),
                           bg="#10141A", fg="#00FFDD")
    title_label.pack(pady=20)
    animate_title()

    tk.Label(window,
        text="Find the nearest petrol station using your real-time location.",
        font=("Segoe UI", 12), bg="#10141A", fg="#CCCCCC", wraplength=480,
        justify="center").pack(pady=10)

    # Still button, no animation
    locate_button = tk.Button(window, text="🚗 Find Nearest Pump", command=locate_and_display,
                              font=("Segoe UI", 12), bg="#00FFAA", fg="#10141A",
                              padx=30, pady=12, bd=0, activebackground="#00e6b8", cursor="hand2")
    locate_button.pack(pady=25)
    locate_button.bind("<Enter>", lambda e: on_hover(e, locate_button, True))
    locate_button.bind("<Leave>", lambda e: on_hover(e, locate_button, False))

    progress_label = tk.Label(window, text="", font=("Segoe UI", 10), bg="#10141A", fg="#888888")
    progress_label.pack(pady=5)

    result_label = tk.Label(window, text="", font=("Segoe UI", 11), bg="#10141A", fg="#00FFDD", justify="left")
    result_label.pack(pady=10)

    open_button = tk.Button(window, text="🗺 Open in Google Maps", font=("Segoe UI", 12, "bold"),
                            bg="#008CFF", fg="#FFFFFF", padx=20, pady=10, bd=0,
                            activebackground="#0070CC", state="disabled",
                            command=lambda: open_google_maps(user_location, nearest_pump))
    open_button.pack(pady=10)

    tk.Label(window, text="© 2025 PetrolTech • Powered by GPS",
             font=("Segoe UI", 9), bg="#10141A", fg="#444444").pack(side="bottom", pady=10)

    window.mainloop()

# Globals
nearest_pump = None
user_location = None

if __name__ == "__main__":
    main_gui()
