import socket
import threading
import sys

# ---- CONFIG ----
SERVER1_CLIENT = ("127.0.0.1", 9002)
SERVER1_LINK   = ("127.0.0.1", 10002)

SERVER2_CLIENT = ("127.0.0.1", 9003)
SERVER2_LINK   = ("127.0.0.1", 10003)

clients = {}        # conn → {"name": str, "team": str}
server_link = None
is_server1 = None


# ----------- BROADCAST TO LOCAL CLIENTS (TEAM LIMITED) ----------
def broadcast_local(sender_conn, team, msg):
    for c, info in clients.items():
        if c != sender_conn and info["team"] == team:
            try:
                c.send(msg.encode())
            except:
                pass


# ----------- FORWARD TO OTHER SERVER (TEAM LIMITED) ----------
def broadcast_remote(team, msg):
    global server_link
    if server_link:
        try:
            # Send with team info
            formatted = f"__MSG__:{team}:{msg}"
            server_link.send(formatted.encode())
        except:
            pass


# ----------- HANDLE CLIENTS ----------
def handle_client(conn, addr):
    try:
        conn.send("Enter your name: ".encode())
        name = conn.recv(1024).decode().strip()

        conn.send("Enter your Team ID: ".encode())
        team = conn.recv(1024).decode().strip()

        if not name or not team:
            conn.close()
            return

        clients[conn] = {"name": name, "team": team}

        join_msg = f"{name} joined (Team {team})."
        print(join_msg)

        # local broadcast to same team
        broadcast_local(conn, team, join_msg)

        # remote broadcast to same team
        broadcast_remote(team, join_msg)

        # message loop
        while True:
            data = conn.recv(1024).decode()
            if not data:
                break
            if data.lower() == "exit":
                break

            msg = f"{name}: {data}"
            print(f"[Team {team}] {msg}")

            broadcast_local(conn, team, msg)
            broadcast_remote(team, msg)

    except:
        pass

    finally:
        if conn in clients:
            info = clients.pop(conn)
            left_name = info["name"]
            team = info["team"]

            left_msg = f"{left_name} left (Team {team})."
            broadcast_local(conn, team, left_msg)
            broadcast_remote(team, left_msg)
            print(left_msg)

        conn.close()


# ----------- RECEIVE SERVER-TO-SERVER MESSAGES ----------
def handle_server_link(sock):
    while True:
        try:
            data = sock.recv(1024).decode()
            if not data:
                break

            # Format: __MSG__:TEAM:message
            if data.startswith("__MSG__:"):
                _, team, msg = data.split(":", 2)
                broadcast_local(None, team, msg)

        except:
            break


# ----------- CONNECT SERVERS ----------
def setup_link():
    global server_link

    if is_server1:
        # Server 1 initiates connection
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        while True:
            try:
                sock.connect(SERVER2_LINK)
                break
            except:
                pass
        server_link = sock
        threading.Thread(target=handle_server_link, args=(sock,), daemon=True).start()

    else:
        # Server 2 accepts connection
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(SERVER2_LINK)
        sock.listen(1)
        link, _ = sock.accept()
        server_link = link
        threading.Thread(target=handle_server_link, args=(link,), daemon=True).start()


def start_server():
    global is_server1

    if sys.argv[1] == "1":
        is_server1 = True
        client_addr = SERVER1_CLIENT
        print("Starting Server 1...")
    else:
        is_server1 = False
        client_addr = SERVER2_CLIENT
        print("Starting Server 2...")

    threading.Thread(target=setup_link, daemon=True).start()

    serv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serv.bind(client_addr)
    serv.listen(5)

    print("Listening for clients on", client_addr)

    while True:
        conn, addr = serv.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 server.py <1|2>")
        sys.exit(1)
    start_server()
