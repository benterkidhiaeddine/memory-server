import random
import sys
import time

from controledmemory import ControledMemory
from remotememory import RemoteMemory

# paramètres (modifiables en ligne de commande)
write_rate = 0.1  # 10% d'écritures
sigma = 3  # écart-type de la distribution normale
num_accesses = 1000  # nombre d'accès à la mémoire
debug = False  # afficher les messages de debug
alloc = True

# lecture des arguments de la ligne de commande
try:
    if "--write_rate" in sys.argv:
        write_rate = float(sys.argv[sys.argv.index("--write_rate") + 1])
    if "--sigma" in sys.argv:
        sigma = float(sys.argv[sys.argv.index("--sigma") + 1])
    if "--num_accesses" in sys.argv:
        num_accesses = int(sys.argv[sys.argv.index("--num_accesses") + 1])
    if "--debug" in sys.argv:
        debug = True

    if "--alloc" in sys.argv:
        alloc = bool(int(sys.argv[sys.argv.index("--alloc") + 1]))
    host = sys.argv[1]
    port = int(sys.argv[2])
    segname = sys.argv[3]
    segsize = int(sys.argv[4])
except (ValueError, IndexError):
    print(
        "Usage: python client.py <host> <port> <segname> <segsize> OPTIONS\nOPTIONS:\n --alloc  <int 0 for False , other True>\n --write_rate <float>  taux d'écriture (défaut: 0.1)\n  --sigma <float>       écart-type de la distribution normale (défaut: 3)\n  --num_accesses <int>  nombre d'accès à la mémoire (défaut: 1000)\n  --debug               afficher les messages de debug",
        file=sys.stderr,
    )
    sys.exit(1)

index = 0


t1 = time.time()
# création de la mémoire controlée
with ControledMemory(RemoteMemory(host, port, segname, segsize, debug, alloc)) as mem:
    # boucle de lecture/écriture
    for i in range(num_accesses):
        index = int(random.gauss(index, sigma)) % segsize
        if random.random() < write_rate:
            mem[index] = random.randint(0, 255)
        else:
            _ = mem[index]

t2 = time.time()
print(f"Temps d'exécution: {t2 - t1:.2f} secondes")
