# CircuitPython code for driving a subborn box 
# Author: Chen Zhu (Dec 2026)

import time
import board
import digitalio
import analogio

from PicoMotorDriver import KitronikPicoMotor


# ==================================================
# USER SETTINGS
# ==================================================

# Motor speeds: 0 to 100
START_SPEED = 75 # the start speed needs to be at least 65; otherwise the motor will not move
FORWARD_SPEED = 65
REVERSE_SPEED = 65

# Timing in seconds
BOOST_TIME = 0.15
REVERSE_TIME = 1.0
LED_TIME = 1.5

# Button debounce
BUTTON_DEBOUNCE_TIME = 0.03

# Double-clap detection
CLAP_THRESHOLD = 6000
MIN_CLAP_GAP = 0.12
MAX_CLAP_GAP = 0.80
CLAP_LOCKOUT = 0.12

# Microphone measurement
SOUND_SAMPLE_WINDOW = 0.010
LOUDNESS_PRINT_INTERVAL = 0.10

LOOP_DELAY = 0.005


# ==================================================
# HARDWARE SETUP
# ==================================================

# Motor 1 is controlled through PicoMotorDriver.py
motors = KitronikPicoMotor()

# Start button:
# GP1 ---- push button ---- GND
button = digitalio.DigitalInOut(board.GP1)
button.direction = digitalio.Direction.INPUT
button.pull = digitalio.Pull.UP

# Collision switch on GP0
bumper = digitalio.DigitalInOut(board.GP0)
bumper.direction = digitalio.Direction.INPUT
bumper.pull = digitalio.Pull.UP

# Collision LED:
# GP27 ---- 220-330 ohm resistor ---- LED ---- GND
led = digitalio.DigitalInOut(board.GP27)
led.direction = digitalio.Direction.OUTPUT
led.value = False

# Keyestudio microphone:
# AO/S ---- GP26
# VCC  ---- Pico 3V3
# GND  ---- Pico GND
microphone = analogio.AnalogIn(board.GP26)


# ==================================================
# ROBOT STATE
# ==================================================

state = "stopped"
state_start_time = time.monotonic()


# ==================================================
# BUTTON DEBOUNCE STATE
# ==================================================

# Button is active LOW:
# released = True
# pressed  = False
raw_button_pressed = not button.value
stable_button_pressed = raw_button_pressed
button_change_time = time.monotonic()


# ==================================================
# COLLISION STATE
# ==================================================

# Your tested collision behaviour is active HIGH:
# False = no collision
# True  = collision
collision_latched = bumper.value


# ==================================================
# DOUBLE-CLAP STATE
# ==================================================

waiting_for_second_clap = False
first_clap_time = 0.0
last_clap_time = -10.0

sound_was_high = False
last_loudness_print = 0.0


# ==================================================
# FUNCTIONS
# ==================================================

def stop_motor():
    """Stop Motor 1."""
    motors.motorOff(1)


def begin_forward(now, trigger):
    """Start continuous forward movement with a brief boost."""
    global state
    global state_start_time

    motors.motorOn(1, "f", START_SPEED)

    state = "forward_boost"
    state_start_time = now

    print("Forward started by:", trigger)
    print("Motor 1 starting forward at", START_SPEED, "%")


def begin_collision_response(now):
    """Turn on the LED and immediately reverse Motor 1."""
    global state
    global state_start_time

    led.value = True

    # Apply the reverse starting boost immediately.
    motors.motorOn(1, "r", START_SPEED)

    state = "reverse_boost"
    state_start_time = now

    print("========================")
    print("COLLISION DETECTED!")
    print("Motor 1 starting reverse")
    print("========================")


def read_loudness():
    """
    Measure the microphone's peak-to-peak amplitude.

    This is more useful than one ADC reading because the
    microphone signal rapidly changes around its resting level.
    """
    sample_start = time.monotonic()

    lowest = 65535
    highest = 0

    while time.monotonic() - sample_start < SOUND_SAMPLE_WINDOW:
        reading = microphone.value

        if reading < lowest:
            lowest = reading

        if reading > highest:
            highest = reading

    return highest - lowest


# ==================================================
# STARTUP
# ==================================================

print("Robot ready")
print("Press GP1 or double clap to start")
print("Clap threshold:", CLAP_THRESHOLD)

if bumper.value:
    print("Warning: collision switch is active at startup")
else:
    print("Collision switch ready")


# ==================================================
# MAIN PROGRAM
# ==================================================

try:
    while True:
        now = time.monotonic()

        # ------------------------------------------
        # Read collision switch
        # ------------------------------------------

        # IMPORTANT:
        # Your tested switch gives True on collision.
        collision_detected = bumper.value

        # Rearm collision detection only after the
        # collision switch returns to False.
        if not collision_detected:
            collision_latched = False

        # Trigger once when a collision occurs while
        # Motor 1 is moving forward.
        collision_trigger = (
            collision_detected
            and not collision_latched
            and state in ("forward_boost", "forward")
        )

        if collision_trigger:
            collision_latched = True

        # ------------------------------------------
        # Debounce the GP1 start button
        # ------------------------------------------

        current_raw_button = not button.value
        new_button_press = False

        # Restart debounce timing whenever the raw
        # electrical state changes.
        if current_raw_button != raw_button_pressed:
            raw_button_pressed = current_raw_button
            button_change_time = now

        # Accept the new state only when it has
        # remained stable for the debounce period.
        if (
            raw_button_pressed != stable_button_pressed
            and now - button_change_time >= BUTTON_DEBOUNCE_TIME
        ):
            stable_button_pressed = raw_button_pressed

            # Trigger only on the press, not release.
            if stable_button_pressed:
                new_button_press = True
                print("Start button pressed")

        # ------------------------------------------
        # Read microphone loudness
        # ------------------------------------------

        loudness = read_loudness()
        now = time.monotonic()

        if now - last_loudness_print >= LOUDNESS_PRINT_INTERVAL:
            print("Loudness:", loudness)
            last_loudness_print = now

        # ------------------------------------------
        # Detect claps
        # ------------------------------------------

        sound_is_high = loudness >= CLAP_THRESHOLD

        # A clap is counted when loudness changes
        # from below threshold to above threshold.
        new_clap = (
            sound_is_high
            and not sound_was_high
            and now - last_clap_time >= CLAP_LOCKOUT
        )

        double_clap_detected = False

        if new_clap:
            last_clap_time = now

            print("Clap detected. Loudness:", loudness)

            if not waiting_for_second_clap:
                # First clap
                waiting_for_second_clap = True
                first_clap_time = now

                print("Waiting for second clap")

            else:
                # Possible second clap
                clap_gap = now - first_clap_time

                if MIN_CLAP_GAP <= clap_gap <= MAX_CLAP_GAP:
                    double_clap_detected = True
                    waiting_for_second_clap = False

                    print("========================")
                    print("DOUBLE CLAP DETECTED!")
                    print(
                        "Clap interval:",
                        round(clap_gap, 3),
                        "seconds"
                    )
                    print("========================")

                else:
                    # This clap becomes a new first clap.
                    first_clap_time = now
                    waiting_for_second_clap = True

                    print("New first clap detected")

        # Cancel an incomplete double clap.
        if (
            waiting_for_second_clap
            and now - first_clap_time > MAX_CLAP_GAP
        ):
            waiting_for_second_clap = False

        sound_was_high = sound_is_high

        # Button press and double clap perform
        # the same start action.
        start_requested = (
            new_button_press
            or double_clap_detected
        )

        # ------------------------------------------
        # COLLISION HAS HIGHEST PRIORITY
        # ------------------------------------------

        if collision_trigger:
            begin_collision_response(now)

        # ------------------------------------------
        # Stopped: wait for a start command
        # ------------------------------------------

        elif state == "stopped":
            led.value = False

            if start_requested:
                # Do not move forward while the
                # collision switch is active.
                if collision_detected:
                    print(
                        "Start ignored: "
                        "collision switch is active"
                    )

                elif double_clap_detected:
                    begin_forward(now, "double clap")

                else:
                    begin_forward(now, "button")

        # ------------------------------------------
        # Forward starting boost
        # ------------------------------------------

        elif state == "forward_boost":
            if now - state_start_time >= BOOST_TIME:
                motors.motorOn(
                    1,
                    "f",
                    FORWARD_SPEED
                )

                state = "forward"

                print(
                    "Motor 1 moving forward at",
                    FORWARD_SPEED,
                    "%"
                )

        # ------------------------------------------
        # Continue moving forward
        # ------------------------------------------

        elif state == "forward":
            # Motor continues until collision.
            pass

        # ------------------------------------------
        # Reverse starting boost
        # ------------------------------------------

        elif state == "reverse_boost":
            if now - state_start_time >= BOOST_TIME:
                motors.motorOn(
                    1,
                    "r",
                    REVERSE_SPEED
                )

                state = "reversing"

                print(
                    "Motor 1 reversing at",
                    REVERSE_SPEED,
                    "%"
                )

        # ------------------------------------------
        # Reverse for one second total
        # ------------------------------------------

        elif state == "reversing":
            # state_start_time remains the collision
            # time, so the boost is included in the
            # one-second reverse period.
            if now - state_start_time >= REVERSE_TIME:
                stop_motor()

                state = "collision_led"

                print("Reverse complete")
                print("Motor 1 stopped")

        # ------------------------------------------
        # Keep LED on for 1.5 seconds total
        # ------------------------------------------

        elif state == "collision_led":
            # The LED timer also starts at collision.
            if now - state_start_time >= LED_TIME:
                led.value = False

                state = "stopped"

                print("Collision LED off")
                print(
                    "Press GP1 or double clap "
                    "to start again"
                )

        # ------------------------------------------
        # Fail-safe
        # ------------------------------------------

        else:
            stop_motor()
            led.value = False

            state = "stopped"

            print("Unexpected state: motor stopped")

        time.sleep(LOOP_DELAY)


finally:
    # Ensure safe shutdown if an error occurs or
    # the program is stopped from Thonny.
    stop_motor()
    led.value = False

    button.deinit()
    bumper.deinit()
    led.deinit()
    microphone.deinit()
