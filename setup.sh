#!/bin/bash

echo "====================================="
echo "Tank Robot Setup Script"
echo "====================================="
echo ""

echo "Updating system packages..."
sudo apt update
sudo apt upgrade -y

echo ""
echo "Installing required packages..."
sudo apt install python3-flask python3-opencv python3-rpi.gpio -y

echo ""
echo "Testing camera..."
if ls /dev/video* 1> /dev/null 2>&1; then
    echo "Camera detected!"
else
    echo "WARNING: No camera detected. Please connect a USB camera."
fi

echo ""
echo "====================================="
echo "Setup Complete!"
echo "====================================="
echo ""
echo "To run the robot control:"
echo "  python3 raspi_robot_control.py"
echo ""
echo "Then access from your phone at:"
echo "  http://$(hostname -I | awk '{print $1}'):5000"
echo ""
echo "To run on boot, add to /etc/rc.local:"
echo "  python3 $(pwd)/raspi_robot_control.py &"
echo ""