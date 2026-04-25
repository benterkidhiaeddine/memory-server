import os
import sys

MAXBYTES = 4096
ALLOWED_VERBS = ["POST", "GET", "PUT", "DELETE"]


# Programme prend deux arguments : <memsize> et <port>
def write_err(msg):
    os.write(2, msg.encode("utf-8") + b"\n")


def write_out(msg):
    os.write(1, msg.encode("utf-8") + b"\n")


def usage():
    write_err(f"Usage {sys.argv[0]} <memsize> <port> --debug --periodic-log <filename>")


try:
    memsize = int(sys.argv[1])
    port = sys.argv[2]
except (ValueError, IndexError):
    usage()
    sys.exit(1)


# Flags to enable periodic logs and debug
periodic_log_flag = False
debug_flag = False


# Handling of optionnal flags
if "--periodic-log" in sys.argv:
    periodic_log_flag = True
    idx_periodic_log = sys.argv.index("--periodic-log")
    try:
        filename = sys.argv[idx_periodic_log + 1]
    except IndexError:
        usage()
        sys.exit(1)

    log_w_fd = os.open(filename, os.O_CREAT | os.O_APPEND | os.O_WRONLY)

if "--debug" in sys.argv:
    debug_flag = True


# Create the pipes for communication


server_to_frontend_r_fd, server_to_frontend_w_fd = (
    os.pipe()
)  # Pipe from mem_server (father process) to frontend (child_process)


frontend_to_backend_r_fd, frontend_to_backend_w_fd = (
    os.pipe()
)  # Pipe from frontend (child process) to backend (another child process)


frontend_response_r_fd, frontend_response_w_fd = os.pipe()
backend_response_r_fd, backend_response_w_fd = os.pipe()

# Create child process number 1 : for frontend
try:
    pid_frontend = os.fork()
except OSError:
    write_err("Failed to create child process for frontend ,Exiting ...")
    sys.exit(1)

if pid_frontend == 0:  # We are inside the  frontend child process
    # Close unecessary file descriptors to avoid memory leaks , and pipe attacks
    os.close(server_to_frontend_w_fd)
    os.close(frontend_to_backend_r_fd)
    os.close(log_w_fd)
    os.close(frontend_response_r_fd)
    os.close(backend_response_w_fd)
    os.close(backend_response_r_fd)

    # Redirect stdin of this child to be read from server_to_frontend_r_fd
    os.dup2(server_to_frontend_r_fd, 0)
    # Redirect stdout of this child process to write into frontend_to_backend_w_fd
    os.dup2(frontend_to_backend_w_fd, 1)

    # Redirect stderror to write into the response pipe
    os.dup2(frontend_response_w_fd, 2)

    args = ["python3", "server_mem_frontend.py", str(memsize)]

    if debug_flag:
        args.append("--debug")

    # Execute server_mem_frontend
    try:
        os.execvp(args[0], args)
    except OSError:
        write_err(f"Failed to exec {args[1]} in Child process exiting ...")
        sys.exit(1)

# Create child process number 2 : for backend
try:
    pid_backend = os.fork()
except OSError:
    write_err("Failed to create child process for backend ,Exiting ...")
    sys.exit(1)

if pid_backend == 0:  # We are inside the backend child process
    # Close uncessary file descriptors
    os.close(server_to_frontend_r_fd)
    os.close(server_to_frontend_w_fd)
    os.close(frontend_to_backend_w_fd)
    os.close(frontend_response_r_fd)
    os.close(frontend_response_w_fd)
    os.close(backend_response_r_fd)

    # Redirect stdin of this child to be read from frontend_to_backend_r_fd
    os.dup2(frontend_to_backend_r_fd, 0)
    os.dup2(backend_response_w_fd, 1)
    os.dup2(log_w_fd, 2)

    args = ["python3", "server_mem_backend.py", str(memsize)]
    # enable flags
    if debug_flag:
        args.append("--debug")
    if periodic_log_flag:
        args.append("--periodic-log")
        # args.append(filename)

    # Execute server_mem_backend
    try:
        os.execvp(args[0], args)
    except OSError:
        write_err(f"Failed to exec {args[1]} in Child process exiting ...")
        sys.exit(1)


# Close unecessary log fd for parent
os.close(log_w_fd)
os.close(frontend_to_backend_r_fd)
os.close(server_to_frontend_r_fd)
os.close(frontend_to_backend_w_fd)
os.close(backend_response_w_fd)
os.close(frontend_response_w_fd)


# SERVER part
import select
import socket

HOST = "127.0.0.1"  # or 'localhost' or '' - Standard loopback interface address
PORT = int(port)  # Port to listen on (non-privileged ports are > 1023)


# create server socket
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as serversocket:
    # AF_INET: IPv4
    # SOCK_STREAM: TCP
    serversocket.bind((HOST, PORT))  # bind this socket to specific port on host
    serversocket.listen()  # make the socket a listening one

    # We add an infinit while loop here to make sure the server dosen't terminate when the first client disconnects
    while True:
        (
            clientsocket,
            (
                addr,
                port,
            ),
        ) = serversocket.accept()  # blocking; returns if a client connects.
        with clientsocket:
            raw_data = clientsocket.recv(MAXBYTES)
            # Send this data to the pipeline
            if not raw_data:
                continue
            line = raw_data.decode("utf-8").strip()
            write_err(line)

            os.write(server_to_frontend_w_fd, line.encode("utf-8"))

            # Get the response either from the frontend or the backend and send it to the client :
            ready, _, _ = select.select(
                [frontend_response_r_fd, backend_response_r_fd], [], []
            )
            fd = ready[0]
            response = os.read(fd, MAXBYTES)
            clientsocket.sendall(response)

try:
    os.close(server_to_frontend_w_fd)
except OSError:
    pass


# Don't forget to wait for all child processes to avoid zombies
while True:
    try:
        os.wait()
    except ChildProcessError:
        write_out("No more child processes , Exiting ..., Bye")
        sys.exit(0)
