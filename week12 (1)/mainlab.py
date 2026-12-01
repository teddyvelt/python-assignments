
try:
    import hal_pico as hw
except ImportError:
    import hal_pc as hw

import morse_code

SAMPLE_MS = 5


# =============================================================================
# CALIBRATION
# =============================================================================

def calibrate():

    print("\nStarting calibration")

    # Measure dark level
    input("Turn the transmitter LED OFF and press Enter: ")
    hw.sleep_ms(500)

    dark_total = 0

    for i in range(20):
        dark_total = dark_total + hw.read_u16()
        hw.sleep_ms(10)

    dark = dark_total // 20

    # Measure lit level
    input("Turn the transmitter LED ON and press Enter: ")
    hw.sleep_ms(500)

    lit_total = 0

    for i in range(20):
        lit_total = lit_total + hw.read_u16()
        hw.sleep_ms(10)

    lit = lit_total // 20

    # Check for enough difference
    if lit - dark < 100:
        print("Calibration failed.")
        print("Not enough difference between dark and lit.")
        return False

    # Calculate threshold band
    midpoint = (dark + lit) // 2
    margin = (lit - dark) // 8

    low = midpoint - margin
    high = midpoint + margin

    # Install threshold band
    hw.set_band(low, high)

    print("Dark level:", dark)
    print("Lit level:", lit)
    print("Low threshold:", low)
    print("High threshold:", high)

    input("Turn the transmitter LED OFF and press Enter: ")
    hw.sleep_ms(500)

    print("Calibration complete!")

    return True


# =============================================================================
# SENDING MORSE CODE
# =============================================================================

def send_message(message):

    words = message.split()

    for w in range(len(words)):

        if w > 0:
            hw.set_led_timed(False, morse_code.WORD_GAP_MS)

        patterns = morse_code.encode_message(words[w])

        for p in range(len(patterns)):

            if p > 0:
                hw.set_led_timed(False, morse_code.LETTER_GAP_MS)

            pattern = patterns[p]

            for s in range(len(pattern)):

                if s > 0:
                    hw.set_led_timed(False, morse_code.SYMBOL_GAP_MS)

                if pattern[s] == ".":
                    hw.set_led_timed(True, morse_code.DOT_MS)

                elif pattern[s] == "-":
                    hw.set_led_timed(True, morse_code.DASH_MS)

    hw.set_led(False)

    print("Message sent!")


# =============================================================================
# RECEIVING MORSE CODE
# =============================================================================

def receive():

    message = ""
    pattern = ""
    dot = morse_code.DOT_MS

    previous_on = None
    start = 0
    started = False

    while True:

        # Read the calibrated sensor
        light_on = hw.is_lit()

        if previous_on is None:
            previous_on = light_on
            start = hw.now_ms()

        elif light_on != previous_on:

            length = hw.elapsed_ms(start)

            # An ON pulse ended
            if previous_on:

                if length < dot * 2:
                    pattern = pattern + "."

                else:
                    pattern = pattern + "-"

                started = True

            # An OFF period ended
            elif started:

                # Word gap
                if length >= dot * 5:

                    if pattern != "":
                        message = message + morse_code.decode_pattern(pattern)
                        pattern = ""

                    message = message + " "

                # Letter gap
                elif length >= dot * 2:

                    if pattern != "":
                        message = message + morse_code.decode_pattern(pattern)
                        pattern = ""

            previous_on = light_on
            start = hw.now_ms()

        # Check if the message has ended
        if started and not light_on and hw.elapsed_ms(start) >= dot * 12:

            if pattern != "":
                message = message + morse_code.decode_pattern(pattern)

            break

        hw.sleep_ms(SAMPLE_MS)

    return message


# =============================================================================
# THE MORSE CODE STATION
# =============================================================================

print("Board:", hw.board_info())
print("Morse code station")

hw.set_led(False)

while True:

    mode = input("\n[s]end or [r]eceive? (blank to quit) ")
    mode = mode.strip().lower()

    if mode == "":
        break

    # SENDER MODE
    if mode == "s" or mode == "send":

        print("\nSender mode selected")

        # Help the other person calibrate
        hw.set_led(False)
        input("LED is OFF. Press Enter when dark calibration is complete: ")

        hw.set_led(True)
        input("LED is ON. Press Enter when light calibration is complete: ")

        hw.set_led(False)
        input("LED is OFF. Press Enter when the receiver is ready: ")

        # Enter and send a message
        message = input("Message to send: ")
        message = message.strip().upper()

        if message != "":
            send_message(message)

    # RECEIVER MODE
    elif mode == "r" or mode == "receive":

        print("\nReceiver mode selected")

        # Calibrate until successful
        while calibrate() == False:
            print("Please try calibration again.")

        print("Waiting for incoming Morse code...")

        decoded = receive()

        print("You received:", decoded)

    else:
        print("Please type s or r.")

hw.set_led(False)
print("done.")
