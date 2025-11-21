# Hacked Roomba - Tank Robot Control System

A web-based tank robot control system with live camera streaming, ultrasonic obstacle detection, autonomous mode, and computer vision capabilities. Control via dual joysticks from any device with a web browser.

## Features

- **Dual Joystick Control**: Independent control of left and right motors for tank-style steering
- **Live Camera Stream**: Real-time video feed from USB camera (Raspberry Pi only)
- **Ultrasonic Distance Sensor**: Obstacle detection with visual warnings
- **Autonomous Mode**: Toggle automatic 180-degree turns when obstacles detected
- **Auto-Stop Safety**: Motors automatically stop when joysticks are released
- **Motor Calibration**: Built-in calibration for balancing motor speeds
- **WiFi Control**: Access from any phone, tablet, or computer
- **Computer Vision Ready**: Architecture prepared for YOLO object detection integration

## Hardware Requirements

### Core Components
- ESP32 or Raspberry Pi 5/4
- L298N Motor Driver Module
- 2x DC Motors
- HC-SR04 Ultrasonic Distance Sensor
- LiPo Battery (7.4V - 11.1V recommended)
- USB Power Bank (for ESP32) or USB-C Power (for Raspberry Pi)

### Optional (Raspberry Pi only)
- USB Webcam (required for computer vision)

## Quick Start - Raspberry Pi

```bash
git clone https://github.com/ammarjmahmood/hackedroomba.git
cd hackedroomba
chmod +x setup_raspi.sh
./setup_raspi.sh
python3 raspi_robot_control.py
```

Access at: `http://YOUR_RASPI_IP:5000`

## Pin Connections

See [WIRING.txt](WIRING.txt) for complete pin reference.

## Motor Calibration

Edit in `raspi_robot_control.py`:

```python
LEFT_MOTOR_CALIBRATION = 1.0
RIGHT_MOTOR_CALIBRATION = 0.85
```

Adjust values between 0.5-1.0 until motors run at same speed.

## Computer Vision & Object Detection

### Adding YOLO

1. **Install Dependencies**
   ```bash
   pip3 install ultralytics torch torchvision --break-system-packages
   ```

2. **Update generate_frames() function**
   ```python
   from ultralytics import YOLO
   
   model = YOLO('yolov8n.pt')
   
   def generate_frames():
       while True:
           success, frame = camera.read()
           if not success:
               break
           
           results = model(frame)
           annotated_frame = results[0].plot()
           
           ret, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
           frame_bytes = buffer.tobytes()
           
           yield (b'--frame\r\n'
                  b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
   ```

3. **Add Object-Based Actions**
   ```python
   for result in results[0].boxes.data.tolist():
       x1, y1, x2, y2, confidence, class_id = result
       class_name = model.names[int(class_id)]
       
       if class_name == 'person' and confidence > 0.5:
           print("Person detected - following mode activated")
       elif class_name == 'cat' and confidence > 0.5:
           print("Cat detected - avoiding")
   ```

### Recommended Models
- **YOLOv8n**: Best for Raspberry Pi (fast, real-time)
- **YOLOv8s**: More accurate, slightly slower
- **YOLOv8m**: High accuracy, may be too slow

## Full Documentation

For complete setup instructions, troubleshooting, and ESP32 setup, see the detailed sections below.

---

## Detailed Setup

### ESP32 Setup

1. **Install Arduino IDE** from https://www.arduino.cc/en/software

2. **Add ESP32 Board Support**
   - File → Preferences
   - Add to "Additional Board Manager URLs":
     ```
     https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
     ```
   - Tools → Board → Boards Manager → Install "esp32"

3. **Configure & Upload**
   - Tools → Board → ESP32 Dev Module
   - Tools → Upload Speed → 115200
   - Open `esp32_robot_control.ino`
   - Upload (hold BOOT when you see "Connecting...")

4. **Connect**
   - WiFi: **ESP32_Robot**
   - Password: **12345678**
   - URL: **192.168.4.1**

## Pin Reference

### Raspberry Pi Pins

```
L298N:
  ENA  → GPIO 13 (Pin 33)
  IN1  → GPIO 19 (Pin 35)
  IN2  → GPIO 26 (Pin 37)
  IN3  → GPIO 20 (Pin 38)
  IN4  → GPIO 21 (Pin 40)
  ENB  → GPIO 12 (Pin 32)

Ultrasonic:
  TRIG → GPIO 23 (Pin 16)
  ECHO → GPIO 24 (Pin 18)
```

### ESP32 Pins

```
L298N:
  ENA  → GPIO 13
  IN1  → GPIO 12
  IN2  → GPIO 14
  IN3  → GPIO 26
  IN4  → GPIO 25
  ENB  → GPIO 27

Ultrasonic:
  TRIG → GPIO 32
  ECHO → GPIO 33
```

## Troubleshooting

**Motors spin on boot**
- Remove ENA/ENB jumpers from L298N
- Power controller first, wait 5 seconds, then connect battery

**Can't connect to WiFi (ESP32)**
- Check Serial Monitor for IP
- Ensure phone connected to "ESP32_Robot"
- Turn off mobile data

**Camera not working**
```bash
ls /dev/video*
sudo apt install v4l-utils
```

**YOLO too slow**
- Use YOLOv8n model
- Reduce resolution:
  ```python
  camera.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
  camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
  ```

## Project Structure

```
hackedroomba/
├── README.md
├── WIRING.txt
├── esp32_robot_control.ino
├── raspi_robot_control.py
└── setup_raspi.sh
```

## Future Features

- [ ] YOLO object detection
- [ ] Person following mode
- [ ] Pet detection/avoidance
- [ ] Custom model training
- [ ] Waypoint navigation
- [ ] Route recording/playback

## License

MIT License

## Author

Ammar Mahmood
Toronto Metropolitan University - Mechatronics Engineering

## Acknowledgments

- Last Minute Engineers (L298N reference)
- Ultralytics (YOLO)
- ESP32 & Raspberry Pi communities