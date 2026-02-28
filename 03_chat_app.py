# ============================================================
# PROJECT 3: Chat App (Socket-based, LAN)
# Run server.py first, then connect clients
# Usage:
#   python 03_chat_app.py server
#   python 03_chat_app.py client [host]
# ============================================================

import socket
import threading
import sys
import datetime

HOST = "0.0.0.0"
PORT = 5555
BUFFER = 2048

# ── SERVER ──────────────────────────────────────────────────

clients = {}   # {conn: username}
lock = threading.Lock()

def broadcast(message, sender_conn=None):
    """Send message to all connected clients."""
    with lock:
        disconnected = []
        for conn in clients:
            if conn != sender_conn:
                try:
                    conn.send(message.encode())
                except:
                    disconnected.append(conn)
        for conn in disconnected:
            remove_client(conn)

def remove_client(conn):
    username = clients.pop(conn, "Unknown")
    try:
        conn.close()
    except:
        pass
    return username

def handle_client(conn, addr):
    """Handle a single client connection."""
    try:
        conn.send("Enter your username: ".encode())
        username = conn.recv(BUFFER).decode().strip() or f"User_{addr[1]}"
        with lock:
            clients[conn] = username

        timestamp = datetime.datetime.now().strftime("%H:%M")
        join_msg = f"[{timestamp}] 🟢 {username} joined the chat!"
        print(join_msg)
        broadcast(join_msg, conn)
        conn.send(f"[{timestamp}] ✅ Welcome, {username}! Type /quit to leave, /users to see online users.\n".encode())

        while True:
            data = conn.recv(BUFFER)
            if not data:
                break
            message = data.decode().strip()
            timestamp = datetime.datetime.now().strftime("%H:%M")

            if message.lower() == "/quit":
                break
            elif message.lower() == "/users":
                with lock:
                    user_list = ", ".join(clients.values())
                conn.send(f"[{timestamp}] 👥 Online: {user_list}\n".encode())
            elif message.lower().startswith("/dm "):
                # Direct message: /dm username message
                parts = message.split(" ", 2)
                if len(parts) >= 3:
                    target_name = parts[1]
                    dm_text = parts[2]
                    with lock:
                        target_conn = next((c for c, n in clients.items() if n == target_name), None)
                    if target_conn:
                        target_conn.send(f"[{timestamp}] 📩 [DM from {username}]: {dm_text}\n".encode())
                        conn.send(f"[{timestamp}] 📩 [DM to {target_name}]: {dm_text}\n".encode())
                    else:
                        conn.send(f"  User '{target_name}' not found.\n".encode())
            else:
                full_msg = f"[{timestamp}] {username}: {message}"
                print(full_msg)
                broadcast(full_msg + "\n", conn)

    except Exception as e:
        print(f"  Client error: {e}")
    finally:
        username = remove_client(conn)
        timestamp = datetime.datetime.now().strftime("%H:%M")
        leave_msg = f"[{timestamp}] 🔴 {username} left the chat."
        print(leave_msg)
        broadcast(leave_msg)

def run_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(10)
    print(f"=" * 50)
    print(f"  💬 CHAT SERVER")
    print(f"=" * 50)
    print(f"  Listening on port {PORT}...")
    print(f"  Waiting for clients to connect.")
    print(f"  Press Ctrl+C to stop.\n")

    try:
        while True:
            conn, addr = server.accept()
            print(f"  📡 Connection from {addr[0]}:{addr[1]}")
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\n  Server shutting down...")
    finally:
        server.close()

# ── CLIENT ──────────────────────────────────────────────────

def receive_messages(sock):
    """Receive messages from server in background thread."""
    while True:
        try:
            data = sock.recv(BUFFER)
            if not data:
                print("\n  🔴 Disconnected from server.")
                break
            print(data.decode(), end="")
        except:
            break

def run_client(host="127.0.0.1"):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((host, PORT))
    except ConnectionRefusedError:
        print(f"  ❌ Could not connect to {host}:{PORT}")
        print(f"  Make sure the server is running: python 03_chat_app.py server")
        return

    print(f"=" * 50)
    print(f"  💬 CHAT CLIENT")
    print(f"=" * 50)
    print(f"  Connected to {host}:{PORT}")
    print(f"  Commands: /quit  /users  /dm <user> <message>")
    print(f"{'─'*50}\n")

    threading.Thread(target=receive_messages, args=(client,), daemon=True).start()

    try:
        while True:
            msg = input()
            if not msg.strip():
                continue
            client.send(msg.encode())
            if msg.lower() == "/quit":
                print("  👋 Disconnected.")
                break
    except (KeyboardInterrupt, EOFError):
        client.send("/quit".encode())
    finally:
        client.close()

# ── MAIN ────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("server", "client"):
        print("Usage:")
        print("  python 03_chat_app.py server")
        print("  python 03_chat_app.py client [host_ip]")
        print("\nQuick start (same machine):")
        print("  Terminal 1: python 03_chat_app.py server")
        print("  Terminal 2: python 03_chat_app.py client")
        print("  Terminal 3: python 03_chat_app.py client")
        sys.exit(1)

    mode = sys.argv[1]
    if mode == "server":
        run_server()
    elif mode == "client":
        host = sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1"
        run_client(host)
