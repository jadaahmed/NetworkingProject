import socket
import threading
import time
import csv
import os
import tkinter as tk
from tkinter import Canvas
import protocol as proto
from game import Grid, Player

SERVER_ADDR = ("127.0.0.1", 4000)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(('', 0))

client_seq = 0
last_applied_snapshot_id = -1
player_name = None
player = None
grid = None

# Metrics state
metrics_file = None
metrics_writer = None

prev_latency_ms = None
bytes_received_this_second = 0
bandwidth_kbps = 0.0
last_bandwidth_time = time.monotonic()



# GUI SETUP
root = tk.Tk()
root.title("Game Client")

canvas_size = 400
canvas = Canvas(root, width=canvas_size, height=canvas_size)
canvas.pack()

cell_rects = []
cell_size = 0

def on_cell_clicked(event):
    """Determine which rectangle was clicked and acquire that cell."""
    global grid

    if grid is None:
        return

    x, y = event.x, event.y
    row = y // cell_size
    col = x // cell_size

    if 0 <= row < grid.size and 0 <= col < grid.size:
        cid = row * grid.size + col
        send_acquire_request(cid)

def update_gui():
    if grid is None:
        return
    for i in range(grid.size):
        for j in range(grid.size):
            cid = i * grid.size + j
            owner = grid.cells[cid].owner
            if owner is None:
                color = "white"
            else:
                color = {1: "DarkRed", 2: "HotPink", 3: "pink", 4: "violet", 5: "magenta"}.get(owner, "gray")
            canvas.itemconfig(cell_rects[i][j], fill=color)
    root.update_idletasks()

def init_grid_gui():
    global cell_rects, cell_size
    if grid is None:
        return

    grid_size = grid.size
    cell_size = canvas_size // grid_size
    cell_rects = []

    for i in range(grid_size):
        row = []
        for j in range(grid_size):
            rect = canvas.create_rectangle(
                j * cell_size, i * cell_size,
                (j + 1) * cell_size, (i + 1) * cell_size,
                fill="white", outline="black"
            )

            # Make rectangle clickable
            canvas.tag_bind(rect, "<Button-1>", on_cell_clicked)

            row.append(rect)

        cell_rects.append(row)

    update_gui()



# Sending functions
def send_message(msg_type, payload):
    global client_seq
    header = proto.build_header(msg_type, 0, client_seq, len(payload))
    client_seq += 1
    sock.sendto(header + payload, SERVER_ADDR)

def send_join_request(player_name):
    payload = proto.pack_join_request(player_name)
    send_message(proto.MSG_JOIN_REQUEST, payload)

def send_acquire_request(cell_id):
    global player
    if player is not None:
        payload = proto.pack_acquire_request(cell_id, player.id)
        send_message(proto.MSG_ACQUIRE_REQUEST, payload)



# Metrics helper
def update_bandwidth(packet_size):
    global bytes_received_this_second, bandwidth_kbps, last_bandwidth_time

    bytes_received_this_second += packet_size
    now = time.monotonic()

    if now - last_bandwidth_time >= 1.0:
        bandwidth_kbps = (bytes_received_this_second * 8) / 1000.0
        bytes_received_this_second = 0
        last_bandwidth_time = now


# Receiving thread
def receive_loop():
    global player, grid, last_applied_snapshot_id, metrics_writer, metrics_file, prev_latency_ms

    while True:
        try:
            data, _ = sock.recvfrom(1200)
            recv_time_ns = time.monotonic_ns()
        except Exception as e:
            print("Receive error:", e)
            continue

        packet_size = len(data)
        header = proto.parse_header(data[:proto.HEADER_SIZE])
        payload = data[proto.HEADER_SIZE:]
        msg_type = header["msg_type"]

        update_bandwidth(packet_size)

        if msg_type == proto.MSG_JOIN_ACCEPT:
            snapshot_id = header["snapshot_id"]
            assigned_id, snapshots = proto.unpack_join_accept(payload)
            player = Player(assigned_id, player_name)

            total_cells = len(snapshots[0]["changed_cells"])
            grid_size = int(total_cells ** 0.5)
            grid = Grid(grid_size)

            # initial snapshot
            for cid, state, owner in snapshots[0]["changed_cells"]:
                grid.cells[cid].state = state
                grid.cells[cid].owner = owner

            last_applied_snapshot_id = snapshot_id

            root.after(0, init_grid_gui)
            print(f"JOINED GAME — {player_name}, grid {grid_size}x{grid_size}")

            # Create CSV
            out_dir = os.getenv("OUT_DIR", ".")
            metrics_file = open(os.path.join(out_dir, f"client_{player.id}_metrics.csv"), "w", newline="")
            metrics_writer = csv.writer(metrics_file)
            metrics_writer.writerow([
                "client_id",
                "snapshot_id",
                "seq_num",
                "server_timestamp_ms",
                "recv_time_ms",
                "latency_ms",
                "jitter_ms",
                "bandwidth_per_client_kbps",
                "cpu_percent"
            ])

        elif msg_type == proto.MSG_SNAPSHOT:
            server_ts_ns = header["timestamp"]
            recv_time_ms = recv_time_ns / 1e6
            server_ts_ms = server_ts_ns / 1e6
            latency_ms = recv_time_ms - server_ts_ms

            jitter_ms = 0.0
            if prev_latency_ms is not None:
                jitter_ms = abs(latency_ms - prev_latency_ms)
            prev_latency_ms = latency_ms

            snapshots = proto.unpack_snapshot(payload)
            for snap in snapshots:
                if snap["snapshot_id"] <= last_applied_snapshot_id:
                    continue
                for cid, state, owner in snap["changed_cells"]:
                    grid.cells[cid].state = state
                    grid.cells[cid].owner = owner
                last_applied_snapshot_id = snap["snapshot_id"]

            root.after(0, update_gui)

            if metrics_writer:
                metrics_writer.writerow([
                    player.id,
                    header["snapshot_id"],
                    header["seq_num"],
                    server_ts_ms,
                    recv_time_ms,
                    latency_ms,
                    jitter_ms,
                    bandwidth_kbps,
                    ""  # cpu_percent merged later
                ])
                metrics_file.flush()

        elif msg_type == proto.MSG_GAME_OVER:
            winner_id, scoreboard = proto.unpack_game_over(payload)
            print(f"GAME OVER — Winner: Player {winner_id}")
            print("Scoreboard:", scoreboard)


# Start network thread
threading.Thread(target=receive_loop, daemon=True).start()


# Join the game
player_name = input("Enter your player name: ").strip()
if player_name == "":
    player_name = "Player"   # fallback default

send_join_request(player_name)

# Start GUI
root.mainloop()
