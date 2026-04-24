import os
import signal
import sys

MAXBYTES = 4096
ALLOWED_VERBS = ["POST", "GET"]


def logging_handler(sig, _):
    global MEMOIRE
    os.write(2, MEMOIRE + b"\n")
    signal.alarm(1)


# Arguments de programme
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} memsize")
    sys.exit(1)

# Arguments optionnels
if "--periodic-log" in sys.argv:
    signal.signal(signal.SIGALRM, logging_handler)
    signal.alarm(1)

# Taille de la mémoire
mem_size = int(sys.argv[1])


MEMOIRE = bytearray(b" " * mem_size)

while True:
    raw_data = os.read(0, MAXBYTES)

    # S'il y un EOF avec Ctrl D
    if not raw_data:
        break

    line = raw_data.decode("utf-8")

    args = line.split()

    try:
        verb = args[0]
    except IndexError:
        os.write(1, b"Usage: GET numeric_idx or POST numeric_idx numeric_value\n")

    if verb not in ALLOWED_VERBS:
        os.write(1, b"Usage: GET numeric_idx or POST numeric_idx numeric_value\n")
        continue

    if verb == "GET":
        # Vérifie l'utilisation correcte de GET
        try:
            idx = int(args[1])
        except (IndexError, ValueError):
            os.write(1, b"Usage: GET numeric_idx\n")
            continue

        # Vérifie que l'index ne dépasse pas la mémoire
        if idx >= mem_size or idx < 0:
            os.write(
                1, b"error: index " + str(idx).encode("utf-8") + b" out of bounds\n"
            )
            continue

        # Afficher ce qu'il y dans la mémoire dans l'index idx
        os.write(1, str(MEMOIRE[idx]).encode("utf-8") + b"\n")

    elif verb == "POST":
        # Vérifie l'utilisation correcte de POST
        try:
            idx = int(args[1])
            value = int(args[2])
        except (IndexError, ValueError):
            os.write(1, b"Usage: POST numeric_idx numeric_value\n")
            continue

        # Vérifie que l'index ne dépasse pas les limites de la mémoire
        if idx >= mem_size or idx < 0:
            os.write(
                1, b"error: index " + str(idx).encode("utf-8") + b" out of bounds\n"
            )
            continue

        if value > 255 or value < 0:
            os.write(
                1,
                b"error: POST instruction requires a byte as a second argument "
                + str(value).encode("utf-8")
                + b" out of byte range (0-255)\n",
            )
            continue

        MEMOIRE[idx] = value


os.write(1, b"bye\n")
