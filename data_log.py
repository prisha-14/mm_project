import serial
import csv
import time

# ----------------------------
# Configuration
# ----------------------------
ARDUINO_PORT = 'COM5'       # Arduino (Adaptive button system)
ESP32_PORT = 'COM6'         # ESP32 (Blynk + GPS)
BAUD_RATE = 115200

PRE_DATA_FILE = 'press_dataset.csv'
LIVE_DATA_FILE = 'live_data.csv'

# ----------------------------
# Open Serial Connections
# ----------------------------
try:
    arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=0.05)
    time.sleep(2)
    print(f"Connected to Arduino at {ARDUINO_PORT}")
except serial.SerialException:
    print(f"Could not open Arduino port {ARDUINO_PORT}")
    exit()

try:
    esp32 = serial.Serial(ESP32_PORT, BAUD_RATE, timeout=0.05)
    time.sleep(2)
    print(f"Connected to ESP32 at {ESP32_PORT}")
except serial.SerialException:
    print(f"ESP32 not connected at {ESP32_PORT}. Continuing without sending alerts.")
    esp32 = None

# ----------------------------
# Send Pre-existing Data
# ----------------------------
try:
    with open(PRE_DATA_FILE, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader, None)
        data_to_send = [row[0] for row in reader]

    if data_to_send:
        data_string = ",".join(data_to_send)
        arduino.write(data_string.encode())
        arduino.write(b'\n')
        print(f"Sent {len(data_to_send)} pre-existing data entries to Arduino.")
    else:
        print("No pre-existing data found in CSV.")
except FileNotFoundError:
    print(f"File '{PRE_DATA_FILE}' not found. Continuing without pre-data.")

# ----------------------------
# Open CSV for Live Logging
# ----------------------------
with open(LIVE_DATA_FILE, 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['Timestamp', 'Duration_ms', 'Status', 'Threshold'])
    print("Logging started. Press Ctrl+C to stop.\n")

    line_count = 0
    try:
        while True:
            if arduino.in_waiting > 0:
                line = arduino.readline().decode(errors='ignore').strip()
                if not line or line.startswith("HEARTBEAT"):
                    continue

                parts = [p.strip() for p in line.split(',')]
                timestamp = time.strftime('%Y-%m-%d %H:%M:%S')

                if len(parts) == 3:
                    duration, status, threshold = parts
                elif len(parts) == 2:
                    duration, status = parts
                    threshold = ''
                else:
                    duration = parts[0]
                    status = threshold = ''

                # Write to CSV
                writer.writerow([timestamp, duration, status, threshold])
                line_count += 1
                if line_count % 10 == 0:
                    csvfile.flush()

                # Display on console
                print(f"{timestamp} | Duration: {duration} ms | {status} | Threshold: {threshold}")

                # ----------------------------
                # Send SOS Signal to ESP32
                # ----------------------------
                if "SOS Detected" in status or "SOS" in line:
                    if esp32 is not None and esp32.is_open:
                        esp32.write(b"SOS\n")
                        esp32.flush()
                        print("Sent SOS signal to ESP32.\n")
                    else:
                        print("ESP32 not connected — cannot send SOS alert.\n")

    except KeyboardInterrupt:
        print("Logging stopped by user.")
    except Exception as e:
        print(f"Error during logging: {e}")

# ----------------------------
# Close Serial Connections
# ----------------------------
arduino.close()
if esp32:
    esp32.close()
print("Serial connections closed.")