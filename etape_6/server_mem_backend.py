import os
import signal
import sys

MAXBYTES = 4096
ALLOWED_VERBS = ["POST", "GET"]


def write_out(msg):
    os.write(1, msg.encode("utf-8") + b"\n")


def write_err(msg):
    os.write(2, msg.encode("utf-8") + b"\n")


def logging_handler(sig, _):
    global MEMOIRE
    write_err(f"{MEMOIRE}")
    signal.alarm(1)


# Arguments de programme
if len(sys.argv) < 2:
    write_err(f"Usage: python {sys.argv[0]} memsize")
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

    line = raw_data.decode("utf-8").strip()

    args = line.split()

    try:
        verb = args[0]
    except IndexError:
        write_err("Usage: GET|POST|PUT|DELETE ...")
        continue

    if verb not in ALLOWED_VERBS:
        write_err("Usage: GET|POST|PUT|DELETE ...")
        continue

    if verb == "GET":
        # Vérifie l'utilisation correcte de GET
        try:
            idx = int(args[1])
        except (IndexError, ValueError):
            write_err("Usage: GET numeric_idx")
            continue

        # Vérifie que l'index ne dépasse pas la mémoire
        if idx >= mem_size or idx < 0:
            write_err("error: index out of bounds")
            continue

        # Afficher ce qu'il y dans la mémoire dans l'index idx
        write_out(f"{MEMOIRE[idx]}")

    elif verb == "POST":
        # Vérifie l'utilisation correcte de POST
        try:
            idx = int(args[1])
            value = int(args[2])
        except (IndexError, ValueError):
            write_err("Usage: POST numeric_idx numeric_value")
            continue

        # Vérifie que l'index ne dépasse pas les limites de la mémoire
        if idx >= mem_size or idx < 0:
            write_err("error: index out of bounds")
            continue

        if value > 255 or value < 0:
            write_err(
                f"error: POST instruction requires a byte as a second argument "
                f"{value} out of byte range (0-255)\n"
            )
            continue

        MEMOIRE[idx] = value
        write_out("ok")


write_out("Closing backend")
