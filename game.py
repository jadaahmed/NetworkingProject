UNCLAIMED = 0
ACQUIRED  = 1

class Cell:
    def __init__(self, cell_id):
        self.id = cell_id
        self.state = UNCLAIMED
        self.owner = 0

class Grid:
    def __init__(self, n):
        self.size = n
        self.cells = [Cell(i) for i in range(n*n)]

    def apply_update(self, cell_id, state, owner):
        cell = self.cells[cell_id]
        cell.state = state
        cell.owner = owner

class Player:
    def __init__(self, player_id, name=""):
        self.id = player_id
        self.name = name
        self.score = 0

# conflict resolution: earliest timestamp wins
def acquire_cell(grid, cell_id, player_id, timestamp, last_timestamp_dict):
    cell = grid.cells[cell_id]
    last_time = last_timestamp_dict.get(cell_id, 0)
    if cell.state == UNCLAIMED or timestamp < last_time:
        cell.state = ACQUIRED
        cell.owner = player_id
        last_timestamp_dict[cell_id] = timestamp
        return True
    return False


def check_game_over(grid, scoreboard):
    # Check if all cells are ACQUIRED
    if all(cell.state == ACQUIRED for cell in grid.cells):
        winner_id = max(scoreboard, key=scoreboard.get)
        return True, winner_id
    return False, None


