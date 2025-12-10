import sys, os, csv, time, serial, serial.tools.list_ports
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLabel, QPushButton, QGridLayout, QMessageBox,
    QLineEdit, QTextEdit, QInputDialog
)
from PyQt5.QtCore import QTimer, Qt
import pyqtgraph as pg
import pyqtgraph.exporters

# ================= USER SETTINGS =================
BAUD = 9600
SAMPLE_INTERVAL_MS = 200
HEADERS = ["Elapsed Seconds", "Temp1 (°C)", "Temp2 (°C)", "Temp3 (°C)", "Button1", "Button2"]
DESKTOP_PATH = os.path.join(os.path.expanduser("~"), "Desktop")
DATETIME_FORMAT = "%Y-%m-%d_%H-%M-%S"
MAX_POINTS = 200
# =================================================


def find_arduino_port():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        if "Arduino" in p.description or "CH340" in p.description or "USB-SERIAL" in p.description:
            return p.device
    if ports:
        return ports[0].device
    return None


class RealTimePlotter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MAX6675 Triple Thermocouple + 2 Buttons")

        # Serial
        self.ser = None
        self.serial_connected = False
        self.serial_port_name = None

        # Measurement state
        self.start_time = None
        self.data = []
        self.elapsed = []
        self.measuring = False

        # Session files
        self.session_start_dt = None
        self.csv_path = None
        self.csv_file = None
        self.csv_writer = None

        self.comments_path = None
        self.comments_file = None
        self.comments_writer = None

        self.build_ui()

        # Serial auto-connect
        self.scan_timer = QTimer()
        self.scan_timer.timeout.connect(self.try_connect_serial)
        self.try_connect_serial()
        if not self.serial_connected:
            self.scan_timer.start(1000)

        # Read timer
        self.timer = QTimer()
        self.timer.timeout.connect(self.read_and_update)
        self.timer.start(SAMPLE_INTERVAL_MS)

    # ===== SERIAL CONNECT =====
    def try_connect_serial(self):
        if self.ser is not None and self.serial_connected and self.ser.is_open:
            self.status_label.setText(f"Serial: connected to {self.serial_port_name}")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            return

        port = find_arduino_port()
        if port is None:
            self.serial_connected = False
            self.ser = None
            self.status_label.setText("Serial: not connected")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            return

        try:
            self.ser = serial.Serial(port, BAUD, timeout=1)
            time.sleep(2)
            self.serial_connected = True
            self.serial_port_name = port
            self.status_label.setText(f"Serial: connected to {port}")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            if self.scan_timer.isActive():
                self.scan_timer.stop()
        except Exception:
            self.serial_connected = False
            self.ser = None
            self.status_label.setText(f"Serial: failed to open {port}")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")

    # ===== UI BUILD =====
    def build_ui(self):
        main_layout = QHBoxLayout()

        # ----- Left side (plot + controls) -----
        left_layout = QVBoxLayout()

        self.x_select = QComboBox()
        self.x_select.addItems(HEADERS)
        self.x_select.setCurrentIndex(0)

        self.y_select = QComboBox()
        for h in HEADERS[1:]:
            self.y_select.addItem(h)
        self.y_select.setCurrentIndex(0)

        self.x_select.currentIndexChanged.connect(self.reset_plot)
        self.y_select.currentIndexChanged.connect(self.reset_plot)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("X:"))
        controls.addWidget(self.x_select)
        controls.addWidget(QLabel("Y:"))
        controls.addWidget(self.y_select)

        self.start_btn = QPushButton("Start New Measurement")
        self.start_btn.clicked.connect(self.start_measurement)

        self.end_btn = QPushButton("End Measurement")
        self.end_btn.clicked.connect(self.end_measurement)

        save_graph_btn = QPushButton("Save Graph")
        save_graph_btn.clicked.connect(self.save_graph)

        controls.addWidget(self.start_btn)
        controls.addWidget(self.end_btn)
        controls.addWidget(save_graph_btn)

        left_layout.addLayout(controls)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.showGrid(x=True, y=True)
        self.plot_data = self.plot_widget.plot([], [], pen=pg.mkPen('y', width=2))
        left_layout.addWidget(self.plot_widget)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)

        # ----- Right side (values, buttons, comments, status) -----
        outer_right_layout = QVBoxLayout()
        values_layout = QGridLayout()

        self.value_labels = {}
        # Temps only (HEADERS[1:4] = Temp1, Temp2, Temp3)
        temp_headers = HEADERS[1:4]

        # Will store name labels for renaming
        self.temp1_name_label = None
        self.temp2_name_label = None
        self.temp3_name_label = None

        for i, h in enumerate(temp_headers):
            name = QLabel(h)
            val = QLabel("N/A")
            val.setAlignment(Qt.AlignRight)
            val.setStyleSheet("font-size: 28px; font-weight: bold;")
            values_layout.addWidget(name, i, 0)
            values_layout.addWidget(val, i, 1)
            self.value_labels[h] = val

            if i == 0:
                self.temp1_name_label = name
            elif i == 1:
                self.temp2_name_label = name
            elif i == 2:
                self.temp3_name_label = name

        # Two buttons
        # Button1
        self.button1_name_label = QLabel("Button1:")
        self.button1_indicator = QLabel("Released")
        self.button1_indicator.setAlignment(Qt.AlignCenter)
        self.button1_indicator.setStyleSheet(
            "background-color: red; color: white; font-weight: bold; "
            "font-size: 16px; padding: 4px;"
        )
        row_btn1 = len(temp_headers)
        values_layout.addWidget(self.button1_name_label, row_btn1, 0)
        values_layout.addWidget(self.button1_indicator, row_btn1, 1)

        # Button2
        self.button2_name_label = QLabel("Button2:")
        self.button2_indicator = QLabel("Released")
        self.button2_indicator.setAlignment(Qt.AlignCenter)
        self.button2_indicator.setStyleSheet(
            "background-color: red; color: white; font-weight: bold; "
            "font-size: 16px; padding: 4px;"
        )
        row_btn2 = row_btn1 + 1
        values_layout.addWidget(self.button2_name_label, row_btn2, 0)
        values_layout.addWidget(self.button2_indicator, row_btn2, 1)

        outer_right_layout.addLayout(values_layout)

        # Rename labels button
        rename_btn = QPushButton("Rename labels")
        rename_btn.clicked.connect(self.rename_labels)
        outer_right_layout.addWidget(rename_btn)

        # Comment input
        comment_ctrl_layout = QHBoxLayout()
        comment_label = QLabel("Comment:")
        self.comment_edit = QLineEdit()
        self.comment_add_btn = QPushButton("Add Comment (now)")
        self.comment_add_btn.clicked.connect(self.add_comment)

        comment_ctrl_layout.addWidget(comment_label)
        comment_ctrl_layout.addWidget(self.comment_edit)
        comment_ctrl_layout.addWidget(self.comment_add_btn)

        outer_right_layout.addLayout(comment_ctrl_layout)

        # Comment log
        self.comment_log = QTextEdit()
        self.comment_log.setReadOnly(True)
        self.comment_log.setPlaceholderText("Comments with timestamps will appear here...")
        outer_right_layout.addWidget(self.comment_log)

        # Serial status
        self.status_label = QLabel("Serial: connecting...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: orange; font-weight: bold;")
        outer_right_layout.addWidget(self.status_label)

        right_widget = QWidget()
        right_widget.setLayout(outer_right_layout)

        main_layout.addWidget(left_widget, 3)
        main_layout.addWidget(right_widget, 2)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)
        self.update_axis_labels()

    # ===== LABEL RENAMING =====
    def rename_labels(self):
        # Temp1
        if self.temp1_name_label is not None:
            text, ok = QInputDialog.getText(
                self, "Rename", "Name for Temp1:",
                text=self.temp1_name_label.text()
            )
            if ok and text.strip():
                self.temp1_name_label.setText(text.strip())

        # Temp2
        if self.temp2_name_label is not None:
            text, ok = QInputDialog.getText(
                self, "Rename", "Name for Temp2:",
                text=self.temp2_name_label.text()
            )
            if ok and text.strip():
                self.temp2_name_label.setText(text.strip())

        # Temp3
        if self.temp3_name_label is not None:
            text, ok = QInputDialog.getText(
                self, "Rename", "Name for Temp3:",
                text=self.temp3_name_label.text()
            )
            if ok and text.strip():
                self.temp3_name_label.setText(text.strip())

        # Button1
        if self.button1_name_label is not None:
            text, ok = QInputDialog.getText(
                self, "Rename", "Name for Button1:",
                text=self.button1_name_label.text().rstrip(':')
            )
            if ok and text.strip():
                self.button1_name_label.setText(text.strip() + ":")

        # Button2
        if self.button2_name_label is not None:
            text, ok = QInputDialog.getText(
                self, "Rename", "Name for Button2:",
                text=self.button2_name_label.text().rstrip(':')
            )
            if ok and text.strip():
                self.button2_name_label.setText(text.strip() + ":")

    # ===== MEASUREMENT CONTROL =====
    def start_measurement(self):
        if not self.serial_connected:
            QMessageBox.warning(self, "No Serial", "Device not connected yet. Please connect Arduino.")
            return

        self.data = []
        self.elapsed = []
        self.start_time = None
        self.measuring = True

        self.session_start_dt = datetime.now()
        dt_str = self.session_start_dt.strftime(DATETIME_FORMAT)

        # main data CSV
        self.csv_path = os.path.join(DESKTOP_PATH, f"temps_{dt_str}.csv")
        self.csv_file = open(self.csv_path, "w", newline="")
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_writer.writerow(HEADERS)

        # comments CSV
        self.comments_path = os.path.join(DESKTOP_PATH, f"temps_{dt_str}_comments.csv")
        self.comments_file = open(self.comments_path, "w", newline="")
        self.comments_writer = csv.writer(self.comments_file)
        self.comments_writer.writerow(["Elapsed Seconds", "Comment"])

        QMessageBox.information(self, "Measurement", f"New measurement started.\nData file:\n{self.csv_path}")

    def end_measurement(self):
        if not self.measuring:
            return

        self.measuring = False

        if self.csv_file is not None:
            self.csv_file.flush()
            self.csv_file.close()
        if self.comments_file is not None:
            self.comments_file.flush()
            self.comments_file.close()

        default_name = ""
        text, ok = QInputDialog.getText(self, "Save Measurement",
                                        "Enter name for this measurement (without extension):",
                                        text=default_name)
        if ok and text.strip():
            base = text.strip()

            # main CSV
            new_csv_path = os.path.join(DESKTOP_PATH, f"{base}.csv")
            if os.path.exists(new_csv_path) and self.session_start_dt is not None:
                dt_str = self.session_start_dt.strftime(DATETIME_FORMAT)
                new_csv_path = os.path.join(DESKTOP_PATH, f"{base}_{dt_str}.csv")

            try:
                os.rename(self.csv_path, new_csv_path)
                self.csv_path = new_csv_path
            except Exception as e:
                QMessageBox.warning(self, "Rename error",
                                    f"Cannot rename data file:\n{e}")

            # comments CSV
            new_comm_path = os.path.join(DESKTOP_PATH, f"{base}_comments.csv")
            if os.path.exists(new_comm_path) and self.session_start_dt is not None:
                dt_str = self.session_start_dt.strftime(DATETIME_FORMAT)
                new_comm_path = os.path.join(DESKTOP_PATH, f"{base}_comments_{dt_str}.csv")

            try:
                os.rename(self.comments_path, new_comm_path)
                self.comments_path = new_comm_path
            except Exception as e:
                QMessageBox.warning(self, "Rename error",
                                    f"Cannot rename comments file:\n{e}")

            QMessageBox.information(self, "Saved",
                                    f"Measurement saved as:\n{self.csv_path}\nComments:\n{self.comments_path}")
        else:
            QMessageBox.information(self, "Saved",
                                    f"Measurement saved with default names:\n{self.csv_path}\n{self.comments_path}")

        self.csv_file = None
        self.csv_writer = None
        self.comments_file = None
        self.comments_writer = None
        self.session_start_dt = None

    # ===== PLOT =====
    def reset_plot(self):
        self.data = self.data[-MAX_POINTS:]
        self.elapsed = self.elapsed[-MAX_POINTS:]
        self.update_axis_labels()
        self.update_plot()

    def update_axis_labels(self):
        self.plot_widget.setLabel('bottom', self.x_select.currentText())
        self.plot_widget.setLabel('left', self.y_select.currentText())

    def _safe_float(self, s):
        try:
            if not s or s.lower() in ("ovf", "nan"):
                return None
            return float(s)
        except Exception:
            return None

    # ===== MAIN LOOP =====
    def read_and_update(self):
        if not self.serial_connected or self.ser is None or not self.ser.is_open:
            return

        try:
            line = self.ser.readline().decode('utf-8', errors='ignore').strip()
        except Exception:
            self.serial_connected = False
            self.ser = None
            self.status_label.setText("Serial: lost connection")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            if not self.scan_timer.isActive():
                self.scan_timer.start(1000)
            return

        if not line or line.lower().startswith("time"):
            return

        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 6:
            return

        temp1 = self._safe_float(parts[1])
        temp2 = self._safe_float(parts[2])
        temp3 = self._safe_float(parts[3])
        button1_state = 1 if parts[4] == "1" else 0
        button2_state = 1 if parts[5] == "1" else 0

        # Update big temp labels
        self.value_labels["Temp1 (°C)"].setText(f"{temp1:.2f}" if temp1 is not None else "N/A")
        self.value_labels["Temp2 (°C)"].setText(f"{temp2:.2f}" if temp2 is not None else "N/A")
        self.value_labels["Temp3 (°C)"].setText(f"{temp3:.2f}" if temp3 is not None else "N/A")

        # Button1 indicator
        if button1_state:
            self.button1_indicator.setText("PRESSED")
            self.button1_indicator.setStyleSheet(
                "background-color: green; color: white; font-weight: bold; "
                "font-size: 16px; padding: 4px;"
            )
        else:
            self.button1_indicator.setText("Released")
            self.button1_indicator.setStyleSheet(
                "background-color: red; color: white; font-weight: bold; "
                "font-size: 16px; padding: 4px;"
            )

        # Button2 indicator
        if button2_state:
            self.button2_indicator.setText("PRESSED")
            self.button2_indicator.setStyleSheet(
                "background-color: green; color: white; font-weight: bold; "
                "font-size: 16px; padding: 4px;"
            )
        else:
            self.button2_indicator.setText("Released")
            self.button2_indicator.setStyleSheet(
                "background-color: red; color: white; font-weight: bold; "
                "font-size: 16px; padding: 4px;"
            )

        if not self.measuring:
            return

        now = time.time()
        if self.start_time is None:
            self.start_time = now
        elapsed = now - self.start_time

        row = [elapsed, temp1, temp2, temp3, button1_state, button2_state]
        self.elapsed.append(elapsed)
        self.data.append(row)

        # Write to CSV
        if self.csv_writer is not None and self.csv_file is not None:
            self.csv_writer.writerow([
                f"{elapsed:.3f}",
                f"{temp1:.2f}" if temp1 is not None else "",
                f"{temp2:.2f}" if temp2 is not None else "",
                f"{temp3:.2f}" if temp3 is not None else "",
                int(button1_state),
                int(button2_state),
            ])

        if len(self.data) > MAX_POINTS:
            self.data = self.data[-MAX_POINTS:]
            self.elapsed = self.elapsed[-MAX_POINTS:]
        self.update_plot()

    def update_plot(self):
        if not self.data:
            self.plot_data.setData([], [])
            return
        x_name = self.x_select.currentText()
        y_name = self.y_select.currentText()
        x_idx = HEADERS.index(x_name)
        y_idx = HEADERS.index(y_name)
        filtered = [(d[x_idx], d[y_idx]) for d in self.data if d[x_idx] is not None and d[y_idx] is not None]
        if not filtered:
            self.plot_data.setData([], [])
            return
        xs, ys = zip(*filtered)
        self.plot_data.setData(xs, ys)

    # ===== SAVE GRAPH =====
    def save_graph(self):
        now_str = datetime.now().strftime(DATETIME_FORMAT)
        filename = os.path.join(DESKTOP_PATH, f"temps_graph_{now_str}.png")
        exporter = pg.exporters.ImageExporter(self.plot_widget.plotItem)
        exporter.export(filename)
        QMessageBox.information(self, "Saved", f"Graph saved to:\n{filename}")

    # ===== COMMENTS =====
    def add_comment(self):
        text = self.comment_edit.text().strip()
        if not text:
            return

        if self.start_time is None:
            elapsed = 0.0
        else:
            elapsed = time.time() - self.start_time

        line = f"{elapsed:.2f} s: {text}"
        self.comment_log.append(line)
        self.comment_edit.clear()

        if self.comments_writer is not None and self.comments_file is not None:
            self.comments_writer.writerow([
                f"{elapsed:.3f}",
                text
            ])
            self.comments_file.flush()

    # ===== CLOSE EVENT =====
    def closeEvent(self, event):
        try:
            if self.csv_file is not None:
                self.csv_file.flush()
                self.csv_file.close()
        except Exception:
            pass
        try:
            if self.comments_file is not None:
                self.comments_file.flush()
                self.comments_file.close()
        except Exception:
            pass
        try:
            if self.ser is not None and self.ser.is_open:
                self.ser.close()
        except Exception:
            pass
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = RealTimePlotter()
    win.resize(1100, 600)
    win.show()
    sys.exit(app.exec_())


