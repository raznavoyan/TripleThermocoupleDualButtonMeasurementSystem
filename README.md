# Triple Thermocouple + Dual Button Measurement System
### MAX6675 • Arduino Uno • Python PyQt5 GUI

This project provides a complete laboratory-grade measurement system using:

- **Arduino Uno R3** for real-time sensor acquisition  
- **Three MAX6675 K-type thermocouple amplifiers**  
- **Two physical buttons**  
- **A Python GUI** (PyQt5 + PyQtGraph) for plotting, saving CSV, adding comments, and exporting graphs  

The system is designed for research environments where accurate, timestamped temperature measurements and button event logging are required.

---

## Features
✔ Three thermocouple channels (Temp1/Temp2/Temp3)  
✔ Real-time plotting with selectable X/Y axes  
✔ Automatic serial-port detection  
✔ Button status indicators  
✔ CSV saving of measurement data  
✔ Separate CSV for comments  
✔ PNG graph export  
✔ Rename labels directly in GUI  
✔ Measurement session manager  

---

# 1. Hardware Used

| Component | Model / Notes |
|----------|---------------|
| **Microcontroller** | Arduino Uno R3 |
| **Thermocouple modules** | MAX6675 K-type amplifier modules (3 pcs) |
| **Thermocouples** | Standard stainless-steel K-type probes |
| **Buttons** | 2× momentary push buttons |
| **Wiring** | Breadboard or screw-terminal connections |

---

# 2. Wiring

### MAX6675 connections

Shared pins:  
- SCK → D13  
- SO  → D12  

Chip select (CS):  
- MAX6675 #1 → D9  
- MAX6675 #2 → D7  
- MAX6675 #3 → D8  

### Buttons

- Button 1 → D4  
- Button 2 → D3  

---

# 3. Important Setup & Safety Notes

⚠️ Thermocouples MUST be electrically isolated from button wiring.

- Do **not** let the metal probe or shield touch any wires connected to buttons.
- Keep thermocouple signal wires physically separated.
- Electrical noise from buttons can distort thermocouple readings.
- Avoid grounding thermocouple tips unless required by experiment.

Additional recommendations:

- Keep leads short and twisted.
- Use shielded probes for best stability.
- Add 0.1 μF capacitors to MAX6675 VCC/GND if environment is noisy.
- Do not bend or crush thermocouple probes.

---

# 4. Repository Structure

```
/project
 ├── TemacontrolN3.ino        # Arduino firmware
 ├── TemacontrolN3.py         # Python GUI application
 ├── README.md                # Documentation
```

---

# 5. Software Installation

## 5.1 Install Arduino IDE
Required for uploading firmware.

https://www.arduino.cc/en/software

Board: Arduino Uno  
Baud rate: 9600

---

## 5.2 Install Python

Download Python 3.10+  
https://www.python.org/downloads/

During installation on Windows:  
✔ Add Python to PATH

---

## 5.3 Install required Python packages

Windows:
```
pip install pyqt5 pyserial pyqtgraph
```

Linux:
```
sudo apt install python3-pyqt5
pip3 install pyserial pyqtgraph
```

macOS:
```
pip3 install pyqt5 pyserial pyqtgraph
```

---

# 6. Uploading Arduino Firmware

1. Open Arduino IDE  
2. Load TemacontrolN3.ino  
3. Select:
   - Board: Arduino Uno R3  
   - Port: correct COM port  
4. Upload

Firmware outputs:
```
time,temp1,temp2,temp3,button1,button2
```

Python GUI auto-detects and reads this.

---

# 7. Running the Python GUI

Windows:
```
python TemacontrolN3.py
```

Linux/macOS:
```
python3 TemacontrolN3.py
```

---

# 8. GUI Functions

### Live Plot
- Real-time update  
- Select any column for X and Y  
- Auto-scaling grid  
- 200-point memory buffer  

### Session Management
- Start / End measurement  
- CSV saved to Desktop:
  - temps_YYYY-MM-DD_HH-MM-SS.csv  
  - temps_..._comments.csv  

### Comments
- Add timestamped notes  
- Saved in separate CSV  

### Label Renaming
- Rename Temp1, Temp2, Temp3, Button1, Button2  

### Graph Export
- Save current plot as PNG  

---

# 9. CSV Output Format

### Measurement CSV
| Column | Description |
|--------|-------------|
| Elapsed Seconds | Time since measurement start |
| Temp1 (°C) | Thermocouple #1 |
| Temp2 (°C) | Thermocouple #2 |
| Temp3 (°C) | Thermocouple #3 |
| Button1 | 1 (pressed) / 0 (released) |
| Button2 | 1 (pressed) / 0 (released) |

### Comments CSV
| Elapsed Seconds | Comment |

---

# 10. Troubleshooting

### Serial not detected
- Try another USB cable  
- Install CH340 driver if using clone Arduino  
- Replug Arduino  
- Restart GUI  

### Unstable temperatures
- Thermocouples touching button wires  
- Long or noisy wiring  
- MAX6675 overheating  
- Electrical interference  

### Buttons not working
- Check wiring on D3/D4  
- Verify pull-up/down configuration  

---

# 11. License
Free for research, laboratory, and educational use.
