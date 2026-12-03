
try:
    import hal_pico as hw
except ImportError:
    import hal_pc as hw

import morse_code

SAMPLE_MS = 10


# Calibrate the photoresistor
def calibrate():

    print("\nStarting calibration")

    hw.set_led(False)

    input("Turn transmitter LED OFF and press Enter: ")
    hw.sleep_ms(500)

    dark_total = 0

    for i in range(20):
        dark_total = dark_total + hw.read_u16()
        hw.sleep_ms(10)

    dark = dark_total // 20

    input("Turn transmitter LED ON and press Enter: ")
    hw.sleep_ms(500)

    light_total = 0

    for i in range(20):
        light_total = light_total + hw.read_u16()
        hw.sleep_ms(10)

    light = light_total // 20

    print("Dark reading:", dark)
    print("Light reading:", light)

    if light - dark < 100:
        print("Not enough difference in light.")
        return False

    threshold = (dark + light) // 2
    margin = (light - dark) // 8

    low = threshold - margin
    high = threshold + margin

    hw.set_band(low, high)

    print("Threshold:", threshold)
    print("Low threshold:", low)
    print("High threshold:", high)

    input("Turn transmitter LED OFF and press Enter: ")

    hw.sleep_ms(500)

    print("Calibration successful!")

    return True


# Send a Morse code message
def send_message(message):

    message = message.upper()
    words = message.split()

    for w in range(len(words)):

        if w > 0:
            hw.set_led_timed(
                False, morse_code.WORD_GAP_MS
            )

        patterns = morse_code.encode_message(words[w])

        for p in range(len(patterns)):

            if p > 0:
                hw.set_led_timed(
                    False, morse_code.LETTER_GAP_MS
                )

            pattern = patterns[p]

            for s in range(len(pattern)):

                if s > 0:
                    hw.set_led_timed(
                        False, morse_code.SYMBOL_GAP_MS
                    )

                if pattern[s] == ".":
                    hw.set_led_timed(
                        True, morse_code.DOT_MS
                    )

                elif pattern[s] == "-":
                    hw.set_led_timed(
                        True, morse_code.DASH_MS
                    )

    hw.set_led(False)

    print("Message sent:", message)


# Receive a Morse code message
def receive():

    message = ""
    pattern = ""

    previous_on = hw.is_lit()
    start = hw.now_ms()

    started = previous_on

    dot = morse_code.DOT_MS

    while True:

        light_on = hw.is_lit()
        duration = hw.elapsed_ms(start)

        if light_on != previous_on:

            if previous_on:

                # Classify a dot or dash
                if duration < dot * 2:
                    pattern = pattern + "."
                else:
                    pattern = pattern + "-"

                started = True

            elif started:

                # Check for a word gap
                if duration >= dot * 5:

                    if pattern != "":
                        message = message + morse_code.decode_pattern(pattern)
                        pattern = ""

                    message = message + " "

                # Check for a letter gap
                elif duration >= dot * 2:

                    if pattern != "":
                        message = message + morse_code.decode_pattern(pattern)
                        pattern = ""

            previous_on = light_on
            start = hw.now_ms()

        # Stop after a long period of darkness
        if started and light_on == False:

            if hw.elapsed_ms(start) >= dot * 12:

                if pattern != "":
                    message = message + morse_code.decode_pattern(pattern)

                break

        hw.sleep_ms(SAMPLE_MS)

    return message.strip()


# Main program
print("Board:", hw.board_info())
print("Morse code station")

calibrated = False

hw.set_led(False)

while True:

    print("\nOptions:")
    print("s - Send message")
    print("r - Receive message")
    print("c - Recalibrate sensor")
    print("l - Manual LED control")
    print("Press Enter to quit")

    mode = input("Select mode: ")
    mode = mode.strip().lower()

    if mode == "":
        break

    # Sender mode
    elif mode == "s" or mode == "send":

        message = input("Enter message: ")
        message = message.strip().upper()

        if message != "":
            send_message(message)

    # Receiver mode
    elif mode == "r" or mode == "receive":

        hw.set_led(False)

        # Only calibrate once per session
        if calibrated == False:

            while calibrate() == False:
                print("Please try again.")

            calibrated = True

        else:
            print("Using previous calibration.")

        print("Waiting for message...")

        decoded = receive()

        print("Received:", decoded)

    # Manual recalibration
    elif mode == "c":

        calibrated = False

        while calibrate() == False:
            print("Please try again.")

        calibrated = True

    # Manual LED control for calibration
    elif mode == "l":

        hw.set_led(False)

        input("LED is OFF. Press Enter to turn ON.")

        hw.set_led(True)

        input("LED is ON. Press Enter to turn OFF.")

        hw.set_led(False)

        print("LED is OFF.")

    else:
        print("Invalid selection.")

hw.set_led(False)

print("Done.")
