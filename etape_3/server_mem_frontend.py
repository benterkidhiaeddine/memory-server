import os
import sys


def debug(msg):
    if "--debug" in sys.argv:
        print("[debug]", msg, file=sys.stderr)


segments_table = {}

MAXBYTES = 4096
ALLOWED_VERBS = ["POST", "GET", "PUT", "DELETE"]


# Arguments de programme
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} memsize")
    sys.exit(1)


def put_segment(name, size, mem_size):
    if name in segments_table:
        return "error: name already taken"

    # Step 2: L = {0} ∪ {end addresses of existing segments}
    L = [0] + [s["base"] + s["size"] for s in segments_table.values()]

    # Step 3: try each candidate
    for a in L:
        # Candidate range is [a, a + size - 1]; reject if it overflows memory
        if a + size > mem_size:
            continue

        # Does [a, a+size-1] intersect any existing segment?
        conflict = False
        for s in segments_table.values():
            seg_start = s["base"]
            seg_end = s["base"] + s["size"] - 1  # inclusive
            # Two intervals [a, a+size-1] and [seg_start, seg_end] overlap iff
            # a <= seg_end AND seg_start <= a+size-1
            if a <= seg_end and seg_start <= a + size - 1:
                conflict = True
                break

        if not conflict:
            segments_table[name] = {"base": a, "size": size}
            return "ok"

    # Step 4: no candidate worked
    return f"error: not enough memory to create segment {name} of size {size}"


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
        os.write(1, b"Usage: GET numeric_idx or POST numeric_idx numeric_value\n")

    if verb not in ALLOWED_VERBS:
        os.write(1, b"Usage: GET numeric_idx or POST numeric_idx numeric_value\n")
        continue

    if verb == "GET":  # Vérifie l'utilisation correcte de GET
        try:
            segment = args[1]
            idx = int(args[2])

        except (IndexError, ValueError):
            os.write(1, b"Usage: GET segment numeric_idx\n")
            continue

        # Vérifie que le segment existe
        if segment not in segments_table.keys():
            os.write(2, b"error: no such segment\n")
            continue

        # Vérifie que l'index ne dépasse pas le size du segment
        segment_size = segments_table[segment]["size"]
        if idx >= segment_size or idx < 0:
            os.write(
                1,
                b"error: index "
                + str(idx).encode("utf-8")
                + b" out of bounds\n"
                + segment.encode("utf-8")
                + b" size is "
                + segment_size.encode("utf-8"),
            )
            continue

        # Faire la traduction de l'adresse virtuelle à l'adresse absolue
        absolute_adress = segments_table[segment]["base"] + idx
        os.write(1, b"GET " + str(absolute_adress).encode("utf-8") + b"\n")
    # POST seg1 40 97
    elif verb == "POST":
        # Vérifie l'utilisation correcte de POST
        try:
            segment = args[1]
            idx = int(args[2])
            value = int(args[3])
        except (IndexError, ValueError):
            os.write(1, b"Usage: POST segment numeric_idx numeric_value\n")
            continue

        # Vérifie que le segment existe
        if segment not in segments_table.keys():
            os.write(2, b"error: no such segment\n")
            continue

        segment_size = segments_table[segment]["size"]
        # Vérifie que l'index ne dépasse pas les limites du segment
        if idx >= segment_size or idx < 0:
            os.write(
                1,
                b"error: index "
                + str(idx).encode("utf-8")
                + b" out of bounds, "
                + segment.encode("utf-8")
                + b" size is "
                + str(segment_size).encode("utf-8")
                + b"\n",
            )
            continue

        # Vérifier que le deuxième argument est un octet
        if value > 255 or value < 0:
            os.write(
                1,
                b"error: POST instruction requires a byte as a second argument "
                + str(value).encode("utf-8")
                + b" out of byte range (0-255)\n",
            )
            continue

        # Faire la traduction de l'adresse virtuelle à l'adresse absolue
        absolute_adress = segments_table[segment]["base"] + idx
        os.write(
            1,
            b"POST "
            + str(absolute_adress).encode("utf-8")
            + b" "
            + str(value).encode("utf-8")
            + b"\n",
        )

    elif verb == "PUT":
        try:
            segment_name = args[1]
            size = int(args[2])
        except (IndexError, ValueError):
            os.write(1, b"Usage: PUT segment_name segment_size\n")
            continue
        # Check if the segment name is taken already
        if segment_name in segments_table.keys():
            os.write(2, b"error: name already taken\n")
            continue

        #  On vérifie si c'est le nouveau segment a sa place dans la mémoire avec une approche fit first

        # Construire la liste qui continent 0 et l'adresse de fin de tous les segments
        L = [0] + [s["base"] + s["size"] for s in segments_table.values()]
        found = False
        print("the liste L: is ", L)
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
                os.write(1, b"ok\n")
                found = True
                break

        # Si on vérifie tous les places et il y a pas de place on renvoie une erreur
        if not found:
            os.write(
                2,
                b"error: "
                + b"not enough memory to create segment "
                + segment_name.encode("utf-8")
                + b" of size "
                + str(size).encode("utf-8")
                + b"\n",
            )

    elif verb == "DELETE":
        try:
            segment_name = args[1]
        except IndexError:
            os.write(2, b"Usage: DELETE segment_name\n")

        # Vérifie que le segment existe
        if segment_name not in segments_table.keys():
            os.write(2, b"error: no such segment\n")
            continue

        # delete the segment
        del segments_table[segment_name]
        os.write(1, b"ok\n")

    print(segments_table)

os.write(1, b"bye\n")
