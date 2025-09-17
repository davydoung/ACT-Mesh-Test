from Phidget22.Devices.BLDCMotor import BLDCMotor
from Phidget22.Phidget import PhidgetException
from tkinter import messagebox
import threading
import time

# Global motor instance and control flag
motor = BLDCMotor()
repeating = False

def brake_motor():
    """Force the motor to brake using deceleration."""
    try:
        for i in range(4):
            motor.setTargetVelocity(0.0)  # Set velocity to 0 to stop
            time.sleep(1)
        print("Emergency stop applied.")
    except PhidgetException as e:
        handle_motor_error(f"Error during emergency stop: {e}")

def setup_motor():
    """Initialize and configure the motor."""
    try:
        motor.setHubPort(0)
        motor.setChannel(0)
        motor.openWaitForAttachment(5000)  # Wait for motor to attach
        motor.setDataInterval(200)  # Update interval in milliseconds
        print("Motor connected successfully!")
    except PhidgetException as e:
        handle_motor_error(f"Error connecting to motor: {e}")
        exit()

def cw_loop():
    """Run the motor repeatedly between full CW and CCW."""
    global repeating
    try:
        repeating = True
        while repeating:
            print("Turning CW (Clockwise)...")
            motor.setTargetVelocity(0.5)  # Full speed CW
            time.sleep(10)  # Run for 10 seconds
    except PhidgetException as e:
        handle_motor_error(f"Error during CW/CCW loop: {e}")
        stop_motor()

def ccw():
    """Set motor to counterclockwise direction."""
    try:
        motor.setTargetVelocity(0.5)  # Full speed CCW
    except PhidgetException as e:
        handle_motor_error(f"Error during CCW: {e}")
        stop_motor()

def cw():
    """Set motor to clockwise direction."""
    try:
        motor.setTargetVelocity(-0.5)  # Full speed CW
    except PhidgetException as e:
        handle_motor_error(f"Error during CW: {e}")
        stop_motor()

def start_cw():
    """Start motor in clockwise direction in a new thread."""
    print("Starting CW...")
    threading.Thread(target=cw, daemon=True).start()

def start_ccw():
    """Start motor in counterclockwise direction in a new thread."""
    print("Starting CCW...")
    threading.Thread(target=ccw, daemon=True).start()

def stop_motor():
    """Stop the motor and halt the CW/CCW loop."""
    global repeating
    repeating = False
    try:
        motor.setTargetVelocity(0.0)
        print("Motor Stopped.")
    except PhidgetException as e:
        handle_motor_error(f"Error stopping motor: {e}")

def close_motor():
    """Close the motor connection safely."""
    global repeating
    stop_motor()
    try:
        motor.close()
        print("Motor connection closed.")
    except PhidgetException as e:
        handle_motor_error(f"Error closing motor: {e}")

def handle_motor_error(message):
    """Handle motor-related errors by logging and showing a messagebox."""
    print(message)  # Log the error to the console
    messagebox.showerror("Motor Error", message)  # Show an error popup
