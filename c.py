import socket
import threading
import sys

def receive_messages(sock):
    """ Continuously receive messages from server """
    while True:
        try:
            msg = sock.recv(1024).decode()
            if not msg:
                print("Disconnected from server.")
                break
            print(msg)
        except:
            print("Connection lost.")
            break


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 client.py <server_ip> <server_port>")
        sys.exit(1)

    server_ip = sys.argv[1]
    server_port = int(sys.argv[2])

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((server_ip, server_port))

    # Start thread to listen for incoming messages
    threading.Thread(target=receive_messages, args=(sock,), daemon=True).start()

    # First server prompts: name → team ID
    # Simply read from input and send to server
    while True:
        msg = input()

        if msg.lower() == "exit":
            sock.send(msg.encode())
            print("You have left the chat.")
            sock.close()
            break

        try:
            sock.send(msg.encode())
        except:
            print("Failed to send. Connection closed.")
            break


if __name__ == "__main__":
    main()
