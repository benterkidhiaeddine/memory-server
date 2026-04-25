import os
import sys


def debug(msg):
    if "--debug" in sys.argv:
        print("[debug]", msg, file=sys.stderr)


segments_table = {}

MAXBYTES = 4096
ALLOWED_VERBS = ["POST", "GET", "PUT", "DELETE"]


def write_out(msg):
    os.write(1, msg.encode("utf-8"))


def write_err(msg):
    os.write(2, msg.encode("utf-8") + b"\n")


# Arguments de programme
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} memsize")
    sys.exit(1)


# Taille de la mémoire
mem_size = int(sys.argv[1])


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
        write_err("from frontend Usage: GET|POST|PUT|DELETE ...")
        continue

    if verb not in ALLOWED_VERBS:
        write_err("from frontend Usage: GET|POST|PUT|DELETE ...")
        continue

    if verb == "GET":  # Vérifie l'utilisation correcte de GET
        try:
            segment = args[1]
            idx = int(args[2])

        except (IndexError, ValueError):
            write_err("Usage: GET segment numeric_idx")
            continue

        # Vérifie que le segment existe
        if segment not in segments_table.keys():
            write_err("error: no such segment")
            continue

        # Vérifie que l'index ne dépasse pas le size du segment
        segment_size = segments_table[segment]["size"]
        if idx >= segment_size or idx < 0:
            write_err(
                f"error: index {idx} out of bonds {segment} size is {segment_size}"
            )
            continue

        # Faire la traduction de l'adresse virtuelle à l'adresse absolue
        absolute_adress = segments_table[segment]["base"] + idx

        write_out(f"GET {absolute_adress}")

    # POST seg1 40 97
    elif verb == "POST":
        # Vérifie l'utilisation correcte de POST
        try:
            segment = args[1]
            idx = int(args[2])
            value = int(args[3])
        except (IndexError, ValueError):
            write_err("Usage: POST segment numeric_idx numeric_value")
            continue

        # Vérifie que le segment existe
        if segment not in segments_table.keys():
            write_err("error: no such segment")
            continue

        segment_size = segments_table[segment]["size"]
        # Vérifie que l'index ne dépasse pas les limites du segment
        if idx >= segment_size or idx < 0:
            write_err(
                f"error: index {idx} out of bound {segment} size is {segment_size}"
            )
            continue

        # Vérifier que le deuxième argument est un octet
        if value > 255 or value < 0:
            write_err(f"error: value {value} out of btye range (0-255) ")
            continue

        # Faire la traduction de l'adresse virtuelle à l'adresse absolue
        absolute_adress = segments_table[segment]["base"] + idx

        write_out(f"POST {absolute_adress} {value}")

    elif verb == "PUT":
        try:
            segment_name = args[1]
            size = int(args[2])
        except (IndexError, ValueError):
            write_err("Usage: PUT segment_name segment_size")
            continue
        # Check if the segment name is taken already
        if segment_name in segments_table.keys():
            write_err("error: segment name already taken")
            continue

        #  On vérifie si c'est le nouveau segment a sa place dans la mémoire avec une approche fit first

        # Construire la liste qui continent 0 et l'adresse de fin de tous les segments
        L = [0] + [s["base"] + s["size"] for s in segments_table.values()]
        found = False
        for adress in L:
            # Si l'adresse acutel + size dépasse la limite de la mémoire
            if adress + size > mem_size:
                continue

            # Flag pour voir s'il y a une intersection ou pas
            intersection = False

            for segment in segments_table.values():
                segment_start = segment["base"]
                segment_end = segment["base"] + segment["size"] - 1

                # on a l'intervalle : [adress ; adress + size - 1]

                # Il y a intersection entre cette intervale et le segment si
                if segment_start <= adress + size - 1 and adress <= segment_end:
                    intersection = True
                    break

            #   If we finish the loop and we don't find a match and the segment_list is not empty
            if not intersection:
                segments_table[segment_name] = {"base": adress, "size": size}
                write_err("ok")
                found = True
                break

        # Si on vérifie tous les places et il y a pas de place on renvoie une erreur
        if not found:
            write_err(
                f"error: not enough memory to create segment {segment_name} of size {size}"
            )

    elif verb == "DELETE":
        try:
            segment_name = args[1]
        except IndexError:
            write_out("Usage: DELETE segment_name")
            continue

        # Vérifie que le segment existe
        if segment_name not in segments_table.keys():
            write_err("error: no such segment")
            continue

        # delete the segment
        del segments_table[segment_name]
        write_err("ok")

    debug(segments_table)

# Ca c'est entrain de fermer les tubes de communication entre server to frontend = 0
# et frontend to backend = 1
try:
    os.close(0)
    os.close(1)
except OSError:
    write_err("Failed to close stdin or stdout in frontend process, exiting ...")
    sys.exit(1)


write_err("Closing frontend")
