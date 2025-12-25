import struct
import time

PROTOCOL_ID = b"GRCL"
VERSION = 1


MSG_JOIN_REQUEST    = 1
MSG_JOIN_ACCEPT     = 2
MSG_ACQUIRE_REQUEST = 3
MSG_SNAPSHOT        = 4
MSG_GAME_OVER       = 5


# Header: protocol_id(4s), version(B), msg_type(B), snapshot_id(I), seq_num(I), server_timestamp(Q), payload_len(H)
HEADER_STRUCT = struct.Struct("!4s B B I I Q H")
HEADER_SIZE = HEADER_STRUCT.size

MAX_PACKET_SIZE = 1200
MAX_PAYLOAD_SIZE = MAX_PACKET_SIZE - HEADER_SIZE

def build_header(msg_type, snapshot_id, seq_num, payload_len, server_timestamp=None):
    if payload_len > MAX_PAYLOAD_SIZE:
        raise ValueError("Payload too large")
    if server_timestamp is None:
        server_timestamp = time.monotonic_ns()
    return HEADER_STRUCT.pack(
        PROTOCOL_ID,
        VERSION,
        msg_type,
        snapshot_id,
        seq_num,
        server_timestamp,
        payload_len
    )

def parse_header(data):
    unpacked = HEADER_STRUCT.unpack(data)
    header = {
        "protocol_id": unpacked[0],
        "version": unpacked[1],
        "msg_type": unpacked[2],
        "snapshot_id": unpacked[3],
        "seq_num": unpacked[4],
        "timestamp": unpacked[5],
        "payload_len": unpacked[6]
    }
    return header


def pack_join_request(player_name):
    return player_name.encode("utf-8")[:32]

def unpack_join_request(payload):
    return payload.decode("utf-8").rstrip("\x00")

def pack_join_accept(player_id, full_grid):
    payload = struct.pack("!B", player_id)
    payload += pack_snapshot([{"snapshot_id": 0, "changed_cells": full_grid}])
    return payload

def unpack_join_accept(payload):
    player_id = struct.unpack_from("!B", payload, 0)[0]
    snapshots = unpack_snapshot(payload[1:])
    return player_id, snapshots

def pack_acquire_request(cell_id, player_id, timestamp=None):
    if timestamp is None:
        timestamp = int(time.monotonic_ns())
    return struct.pack("!H B Q", cell_id, player_id, timestamp)

def unpack_acquire_request(payload):
    cell_id, player_id, timestamp = struct.unpack("!H B Q", payload)
    return cell_id, player_id, timestamp

def pack_snapshot(snapshots):
    payload = b""
    for snap in snapshots:
        payload += struct.pack("!I H", snap["snapshot_id"], len(snap["changed_cells"]))
        for cell in snap["changed_cells"]:
            payload += struct.pack("!H B B", cell[0], cell[1], cell[2])
    return payload

def unpack_snapshot(payload):
    snapshots = []
    offset = 0
    while offset < len(payload):
        snap_id, num_cells = struct.unpack_from("!I H", payload, offset)
        offset += 6
        cells = []
        for _ in range(num_cells):
            cell_id, state, owner_id = struct.unpack_from("!H B B", payload, offset)
            offset += 4
            cells.append((cell_id, state, owner_id))
        snapshots.append({"snapshot_id": snap_id, "changed_cells": cells})
    return snapshots

def pack_game_over(winner_id, scoreboard):
    payload = struct.pack("!B H", winner_id, len(scoreboard))  # winner + number of players
    for player_id, score in scoreboard.items():
        payload += struct.pack("!B H", player_id, score)  # player_id (1B), score (2B)
    return payload

def unpack_game_over(payload):
    offset = 0
    winner_id, num_players = struct.unpack_from("!B H", payload, offset)
    offset += 3
    scoreboard = {}
    for _ in range(num_players):
        player_id, score = struct.unpack_from("!B H", payload, offset)
        offset += 3
        scoreboard[player_id] = score
    return winner_id, scoreboard

