import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import pandas as pd
import serial
import serial.tools.list_ports
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from motor_controller import setup_motor, brake_motor, start_cw, start_ccw, close_motor
from RS485 import monitor_torque, stop_monitoring, close_serial_connection


def min_chunk_variance(data):
    if not data:
        return 0.0
    chunks = np.array_split(data, 3)
    return 100.0 * min(np.var(chunk) for chunk in chunks)


def load_thresholds(config_file="config.txt"):
    # default thresholds
    thresh = {
        "torque_threshold": 0.4,
        "cw_variance_threshold": 0.001,
        "ccw_variance_threshold": 0.001,
        "yaxis_min": 0.0
    }
    try:
        for line in Path(config_file).read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, val = line.split("=", 1)
            thresh[key.strip()] = float(val)
    except Exception as e:
        print(f"[Warning] Could not load thresholds: {e}")
    thresh.setdefault("yaxis_max", thresh["torque_threshold"] * 2)
    return thresh


class MeshTestApp:
    def __init__(self, master):
        # ensure everything is torn down on window close
        

        self.master = master
        master.title("Mesh Test")
        master.state("zoomed")
        self.master.protocol("WM_DELETE_WINDOW", self._on_closing)

        # load thresholds & plotting range
        self.th = load_thresholds()
        self.torque_th = self.th["torque_threshold"]
        self.ymin = self.th["yaxis_min"]
        self.ymax = self.th["yaxis_max"]
        self.cw_var_th = self.th["cw_variance_threshold"]
        self.ccw_var_th = self.th["ccw_variance_threshold"]

        setup_motor()
        self._build_ui()
        self._setup_plot()
    def _on_closing(self):
        # signal everything to stop
        self.emergency_event.set()
        try:
            stop_monitoring(self._last_monitor_event)
        except Exception:
            pass

        # if you kept a reference to your run‐thread, join it:
        if hasattr(self, "_run_thread"):
            self._run_thread.join(timeout=1)

        # now quit the Tk loop and destroy the window
        self.master.quit()
        self.master.destroy()
        import sys
        sys.exit(0)



    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        for w in ("TButton", "TLabel", "TCombobox"):
            style.configure(w, font=("Helvetica", 12), padding=5)

        # Connection frame
        conn = ttk.LabelFrame(self.master, text="Connection & Actuator", padding=10)
        conn.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=20, pady=10)

        ttk.Label(conn, text="Select COM Port:").grid(row=0, column=0, sticky="w")
        ports = self._list_ports()
        self.serial_port = tk.StringVar(value=ports[0] if ports else "")
        ttk.Combobox(conn, textvariable=self.serial_port, values=ports, state="readonly")\
            .grid(row=0, column=1, padx=5)

        self.connect_btn = ttk.Button(conn, text="Connect", command=self._connect)
        self.disconnect_btn = ttk.Button(conn, text="Disconnect",
                                         command=self._disconnect, state="disabled")
        self.connect_btn.grid(row=0, column=2, padx=5)
        self.disconnect_btn.grid(row=0, column=3, padx=5)

        ttk.Label(conn, text="Actuator Serial #:").grid(row=0, column=4, sticky="w")
        self.act_serial = tk.StringVar()
        ttk.Entry(conn, textvariable=self.act_serial).grid(row=0, column=5, padx=5)

        # Control buttons
        ctrl = ttk.LabelFrame(self.master, text="Controls", padding=10)
        ctrl.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        self.start_btn = ttk.Button(ctrl, text="Start Test",
                                    command=self._on_start, state="disabled")
        self.stop_btn = ttk.Button(ctrl, text="Emergency Stop",
                                   command=self._on_stop, state="disabled")
        self.reset_btn = ttk.Button(ctrl, text="Reset Stop",
                                    command=self._on_reset, state="disabled")
        for i, btn in enumerate((self.start_btn, self.stop_btn, self.reset_btn)):
            btn.grid(row=0, column=i, padx=10)

        # Result display
        res = ttk.LabelFrame(self.master, text="Test Result", padding=10)
        res.grid(row=1, column=1, sticky="nsew", padx=20, pady=10)
        self.msg = ttk.Label(res, text="Waiting...", font=("Arial", 20), foreground="blue")
        self.msg.pack(pady=10)

        # Plot area
        plot_frame = ttk.LabelFrame(self.master, text="Torque Data", padding=10)
        plot_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=20, pady=10)
        self.plot_container = plot_frame

        # make the plot area expand
        self.master.grid_rowconfigure(2, weight=1)
        self.master.grid_columnconfigure((0, 1), weight=1)
        plot_frame.grid_rowconfigure(0, weight=1)
        plot_frame.grid_columnconfigure(0, weight=1)

    def _setup_plot(self):
        self.fig, self.ax = plt.subplots()
        self.fig.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.1)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_container)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.emergency_event = threading.Event()

    def _list_ports(self):
        return [p.device for p in serial.tools.list_ports.comports()]

    def _connect(self):
        port = self.serial_port.get()
        if not port:
            return messagebox.showerror("Error", "No COM port selected.")
        try:
            self.conn = serial.Serial(port, 19200, timeout=0.1)
            self.connect_btn.config(state="disabled")
            self.disconnect_btn.config(state="normal")
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="normal")
            self.msg.config(text=f"Connected to {port}", foreground="green")
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))

    def _disconnect(self):
        try:
            if hasattr(self, "conn") and self.conn.is_open:
                self.conn.close()
            self.connect_btn.config(state="normal")
            self.disconnect_btn.config(state="disabled")
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="disabled")
            self.msg.config(text="Disconnected", foreground="blue")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _on_stop(self):
        self.emergency_event.set()
        brake_motor()
        self.stop_btn.config(state="disabled")
        self.reset_btn.config(state="normal")
        self.msg.config(text="Emergency Stop!", foreground="red")

    def _on_reset(self):
        self.emergency_event.clear()
        self.reset_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.start_btn.config(state="normal")
        self.msg.config(text="Ready", foreground="green")

    def _on_start(self):
        if self.emergency_event.is_set():
            return self.msg.config(text="Cannot start while stopped.", foreground="red")
        serial_no = self.act_serial.get().strip()
        if not serial_no:
            return messagebox.showerror("Error", "Enter actuator serial number.")
        self.msg.config(text="Test Running...", foreground="orange")
        self.start_btn.config(state="disabled")
        threading.Thread(target=self._run_sequence, args=(serial_no,), daemon=True).start()

    def _run_sequence(self, serial_no):
        try:
            cw_data = self._collect_torque(start_cw, duration=12)
            time.sleep(2)
            ccw_data = self._collect_torque(start_ccw, duration=12)
            self.torque_data = {"CW": cw_data, "CCW": ccw_data}

            self._save_results(serial_no)
            self._plot_and_show()
        except Exception as e:
            self.msg.config(text=f"Error: {e}", foreground="red")
        finally:
            self.start_btn.config(state="normal")

    def _collect_torque(self, motion_fn, duration):
        log = []
        evt = monitor_torque(
            self.conn, slave_address=0, register=0x00,
            threshold=self.torque_th,
            callback=lambda t: None,
            torque_log=log
        )
        # save it so that _on_closing() can stop it
        self._last_monitor_event = evt

        motion_fn()
        time.sleep(duration)
        brake_motor()
        stop_monitoring(evt)
        return log


    def _save_results(self, serial_no):
        cw = self.torque_data["CW"]
        ccw = self.torque_data["CCW"]
        folder = Path("TorqueData")
        folder.mkdir(exist_ok=True)

        # Use Series to auto‑align lengths and pad with NaN
        df = pd.DataFrame({
            "CW Torque": pd.Series(cw),
            "CCW Torque": pd.Series(ccw),
        })

        idx = self._next_index()
        df.to_excel(folder / f"{serial_no}_test_{idx}.xlsx", index=False)

    def _next_index(self):
        mf = Path("test_results.xlsx")
        return 0 if not mf.exists() else len(pd.read_excel(mf))

    def _plot_and_show(self):
        cw = self.torque_data["CW"]
        ccw = self.torque_data["CCW"]

        self.ax.clear()
        if cw:
            self.ax.plot(cw, marker="o", label="CW")
        if ccw:
            self.ax.plot(ccw, marker="x", label="CCW")

        half_th = self.torque_th / 2
        self.ax.axhline(half_th, linestyle="--", label="Threshold")
        self.ax.set_ylim(self.ymin, self.ymax)

        var_txt = (
            f"CW var: {min_chunk_variance(cw):.4f}\n"
            f"CCW var: {min_chunk_variance(ccw):.4f}"
        )
        self.ax.text(
            0.05, 0.95, var_txt, transform=self.ax.transAxes,
            verticalalignment="top",
            bbox=dict(edgecolor="black", facecolor="white")
        )

        self.ax.set_title("Torque vs Samples")
        self.ax.set_ylabel("Torque")
        self.ax.legend()
        self.canvas.draw()

        fail = (
            any(t > half_th for t in cw + ccw) or
            min_chunk_variance(cw) >= self.cw_var_th or
            min_chunk_variance(ccw) >= self.ccw_var_th
        )
        color = "red" if fail else "green"
        self.msg.config(text=f"Result: {'FAIL' if fail else 'PASS'}", foreground=color)
        self.act_serial.set("")

    def __del__(self):
        try:
            close_motor()
            close_serial_connection()
        except Exception:
            pass


if __name__ == "__main__":
    root = tk.Tk()
    app = MeshTestApp(root)
    root.mainloop()
