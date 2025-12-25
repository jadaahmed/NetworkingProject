import socket
import threading
import time
import psutil
import csv
import os
from collections import deque
import protocol as proto
from game import Grid, Player, acquire_cell, check_game_over


# Server Configuration
SERVER_PORT = 4000
GRID_SIZE = 10
SNAPSHOT_RATE = 20  # Hz
REDUNDANT_K = 3

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("", SERVER_PORT))
print(f"Server listening on port {SERVER_PORT}")


#CSV metrics
packets_sent = 0
packets_received = 0
cpu_percent = 0.0


out_dir = os.getenv("OUT_DIR", ".")  # fallback to current folder

server_csv_path = os.path.join(out_dir, "server_metrics.csv")
server_csv_file = open(server_csv_path, "w", newline="")

server_csv_writer = csv.writer(server_csv_file)
server_csv_writer.writerow(["time_ms", "packets_sent", "packets_received", "cpu_percent", "updates_per_second"])


def metrics_logger():
    global packets_received, cpu_percent
    start_time = time.time()
    last_received_count = 0

    while True:
        time.sleep(1)
        cpu_percent = psutil.cpu_percent(interval=None)

        # Calculate updates per second
        updates_per_second = packets_received - last_received_count
        last_received_count = packets_received

        server_time_ms = time.monotonic_ns() / 1e6
        server_csv_writer.writerow([
            server_time_ms,
            packets_sent,
            packets_received,
            cpu_percent,
            updates_per_second
        ])
        server_csv_file.flush()



grid = Grid(GRID_SIZE)
clients = {}  # addr -> {"player": Player, "seq_num": int}
scoreboard = {}
last_K_snapshots = deque(maxlen=REDUNDANT_K)
last_timestamp_dict = {}  # for conflict resolution
snapshot_id = 0


def send_packet(addr, msg_type, payload, server_timestamp=None):
    client = clients[addr]
    global snapshot_id, packets_sent
    if server_timestamp is None:
        server_timestamp = time.monotonic_ns()
    header = proto.build_header(msg_type, snapshot_id, client["seq_num"], len(payload), server_timestamp)
    sock.sendto(header + payload, addr)
    client["seq_num"] += 1
    packets_sent += 1

def broadcast_snapshot():
    global snapshot_id
    snapshot_id += 1
    snapshots = list(last_K_snapshots)
    if snapshots:
        payload = proto.pack_snapshot(snapshots)
        timestamp = time.monotonic_ns()
        for addr in clients:
            send_packet(addr, proto.MSG_SNAPSHOT, payload, timestamp)



# Message Handlers
def handle_join_request(addr, payload):
    player_name = proto.unpack_join_request(payload)
    player_id = len(clients) + 1
    clients[addr] = {"player": Player(player_id, player_name), "seq_num": 0}
    full_grid = [(cell.id, cell.state, cell.owner) for cell in grid.cells]
    snapshot_payload = proto.pack_join_accept(player_id, full_grid)
    send_packet(addr, proto.MSG_JOIN_ACCEPT, snapshot_payload)
    print(f"Player {player_name} joined with ID {player_id}")

def handle_acquire_request(addr, payload):
    cell_id, player_id, timestamp = proto.unpack_acquire_request(payload)
    success = acquire_cell(grid, cell_id, player_id, timestamp, last_timestamp_dict)
    if success:
        last_K_snapshots.append({
            "snapshot_id": snapshot_id+1,
            "changed_cells": [(cell_id, grid.cells[cell_id].state, player_id)]
        })
        scoreboard[player_id] = scoreboard.get(player_id, 0) + 1
        print(f"Player {player_id} acquired cell {cell_id}")
        is_over, winner_id = check_game_over(grid, scoreboard)
        if is_over:
            payload = proto.pack_game_over(winner_id, scoreboard)
            for addr in clients:
                send_packet(addr, proto.MSG_GAME_OVER, payload)
            print(f"Game over! Winner: Player {winner_id}")



def receive_loop():
    while True:
        data, addr = sock.recvfrom(1200)
        header = proto.parse_header(data[:proto.HEADER_SIZE])
        global packets_received
        packets_received += 1
        payload = data[proto.HEADER_SIZE:]
        msg_type = header["msg_type"]

        if msg_type == proto.MSG_JOIN_REQUEST:
            handle_join_request(addr, payload)
        elif msg_type == proto.MSG_ACQUIRE_REQUEST:
            handle_acquire_request(addr, payload)



def snapshot_loop():
    interval = 1 / SNAPSHOT_RATE
    while True:
        if clients:
            broadcast_snapshot()
        time.sleep(interval)


# Start server threads
threading.Thread(target=receive_loop, daemon=True).start()
threading.Thread(target=snapshot_loop, daemon=True).start()
threading.Thread(target=metrics_logger, daemon=True).start()


# Keep server running
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Server shutting down")
