# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: hydrogen
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# %pip install ipywidgets

# %%
%pip install -r requirements.txt

# %%
import os, sys
# walk up from the current directory to the repo root (the one holding `aima/`)
_root = os.path.abspath(os.getcwd())
while _root != os.path.dirname(_root) and not os.path.isdir(os.path.join(_root, 'aima')):
    _root = os.path.dirname(_root)
if _root not in sys.path:
    sys.path.insert(0, _root)

# %% [markdown]
# # THE VACUUM WORLD   
#
# In this notebook, we will be discussing **the structure of agents** through an example of the **vacuum agent**. The job of AI is to design an **agent program** that implements the agent function: the mapping from percepts to actions. We assume this program will run on some sort of computing device with physical sensors and actuators: we call this the **architecture**:
#
# <h3 align="center">agent = architecture + program</h3>

# %% [markdown]
# ## Setup

# %%
# Imports
from aima.agents import *

# %%
# Helper class/functions for the environment
class DirectionType(type):
    """Fancy python trickery that allows us to use either
        >> Direction.Right
        or
        >> Direction["Right"]
    and get the same outcome (1,0)
    """
    Right = (1,0)
    Left  = (-1,0)
    Down  = (0,-1)
    Up    = (0,1)
    
    def __getitem__(self, key):
        match key.lower():
            case "right": return self.Right
            case "left": return self.Left
            case "down": return self.Down
            case "up": return self.Up
            case _: return (0,0) # default case

class Directions(metaclass=DirectionType):
    """A simple helper class for moving around a 2d grid."""
    pass

all_literal_directions = ["Right","Left","Up","Down"]

def add_direction(position, direction):
    if direction in all_literal_directions:
        direction_offset = Directions[direction]
    else:
        direction_offset = direction
    return (position[0] + direction_offset[0], position[1] + direction_offset[1])


# %% [markdown]
# ## Formatting util (since we need to display a record of the path taken)

# %%
class BoxFormatter:
    def __init__(self) -> None:
        self.contents: list[tuple[str,int]]
        self.width: int
        self.by_line: list[list[str]]

        self.contents = []
        self.width = -1
        self.by_line = []

    def append(self, itm):
        itm_str = str(itm)
        itm_data = itm_str, len(itm_str)
        self.contents.append(itm_data)
        self.update_dimensions()

    def totallen(self):
        return sum([itm[1]+1 for itm in self.contents])

    def minlen(self):
        return max([itm[1] for itm in self.contents])+1

    def target_width(self):
        largest_elem = self.minlen()
        mid_len = self.totallen() // 2
        return max(largest_elem, mid_len)

    def update_lines(self, x: int, y: int|None = None):
        self.width = x
        lines: list[list[str]] = [[]]
        cur_len = 0
        for itm in self.contents:
            itm_len = itm[1] + 1
            if cur_len + itm_len > x:
                lines += [[]]
                cur_len = 0
            lines[-1].append(itm[0])
            cur_len += itm_len

        if y is not None:
            while len(lines) < y:
                lines += [[]]

        self.by_line = lines

    def update_dimensions(self, width: int|None = None):
        if width is None:
            width = self.target_width()
        self.width = width
        self.update_lines(width)

    def get_line(self, y: int):
        full_line = ",".join(self.by_line[y])
        return full_line.center(self.width)


# %% [markdown]
# The actual environment

# %%
grid4x4 = [
    (x,y)
    for x in range(4)
    for y in range(4)
]
gridLiteral = [
    [0, 0, 0, 0,],
    [0, "X", 0, 0 ,],
    [0, 0, 0, 0 ,],
    [0,-1, 0, 10 ,],
]

gridValues = [
    [gridLiteral[3-y][x] for y in range(4)]
    for x in range(4)
] # Flips the gridLiteral so you can index it like [x][y] instead of having to do [3-y][x]
# Thus gridValues[0][0] is the bottom left, and gridValues[0][3] is the top left

startingLocation = (0,3)
# %%

class VacuumEnvironment2d(Environment):

    def __init__(self):
        super().__init__()
        # We're overriding the status they set here
        self.history: list[tuple[int,int]] = []
        #self.history.append(self.default_location(None))

        self.status = {
                location: gridValues[location[0]][location[1]]
                for location in grid4x4
                }


    def execute_action(self, agent, action):
        if action == "Exit":
            agent.alive = False
        elif action in all_literal_directions:
            destination = add_direction(agent.location, action)
            # stay put if off-grid or blocked by the wall
            if destination in self.status and self.status[destination] != "X":
                agent.location = destination
                agent.performance += self.status[destination]
                self.history.append(destination)

    def default_location(self, thing):
        """Agents start at the top-right by default."""
        return startingLocation

    def percept(self, agent):
        """Returns the current location, its dirt level,
        and a dictionary of adjacent locations and their dirt levels.
        Ex: return (0,0), 7, {"up":0, "right":9}
        """
        neighbors = {}
        def add_neighbor(direction):
            neighbor = add_direction(agent.location, direction)
            if neighbor in self.status:
                neighbors[direction] = self.status[neighbor]

        for direction in all_literal_directions:
            add_neighbor(direction)

        return agent.location, self.status[agent.location], neighbors

    def displayPathing(self):
        """Prints a formatted grid, representing the complete history of the Agent's movement"""
        self.history = [self.default_location(None)] + self.history
        grid = [[BoxFormatter() for _ in range(4)] for _ in range(4)]
        num_moves = len(self.history)

        steps = [str(i) for i in range(num_moves)]
        if num_moves > 1:
            steps[0] = "start"
            steps[-1] = "end"
        if num_moves == 1:
            steps[0] = "start+end"

        for i, (x, y) in enumerate(self.history):
            grid[x][y].append(steps[i])

        all_widths = [box.width for row in grid for box in row if box.width > 0]
        min_x = max(all_widths) if all_widths else 1
        min_y = max([len(box.by_line) for row in grid for box in row])

        for row in grid:
            for box in row:
                box.update_lines(min_x, min_y)

        boxwidth = 1+((min_x+3)*4)
        divider = " "+("-" * boxwidth)

        grid = [
            [grid[x][3-y] for x in range(4)]
            for y in range(4)
        ]
        print(divider)
        for row in grid:
            line_count = len(row[0].by_line)
            for i in range(line_count):
                for box in row:
                    print(" | ", end="")
                    print(box.get_line(i), end="")
                print(" | ")
            print(divider)

# %%

# Agent def

import random
from collections import defaultdict

class ReinforcementAgent:
    ACTIONS = ["Up", "Down", "Left", "Right"]

    def __init__(self, living_reward=-0.04, discount_factor=0.9,
                 learning_rate=0.1, epsilon=0.1):
        self.living_reward = living_reward
        self.discount_factor = discount_factor
        self.learning_rate = learning_rate
        self.epsilon = epsilon
        self.Q = defaultdict(float)           # Q[(state, action)] -> value
        self.start_episode()

    def start_episode(self):
        self.prev_state = None
        self.prev_action = None

    def best_action(self, state):
        """Greedy action, breaking ties randomly."""
        values = {a: self.Q[(state, a)] for a in self.ACTIONS}
        best = max(values.values())
        return random.choice([a for a, v in values.items() if v == best])

    def choose_action(self, state):
        """Epsilon-greedy."""
        if random.random() < self.epsilon:
            return random.choice(self.ACTIONS)
        return self.best_action(state)

    def program(self, percept):
        state, tile_value, _neighbors = percept   # we ignore neighbors: model-free
        terminal = tile_value != 0                # the +10 and -1 tiles

        # Q-update for the previous (s, a), now that we've seen r and s'
        if self.prev_state is not None:
            reward = tile_value + self.living_reward
            if terminal:
                target = reward
            else:
                future = max(self.Q[(state, a)] for a in self.ACTIONS)
                target = reward + self.discount_factor * future
            key = (self.prev_state, self.prev_action)
            self.Q[key] += self.learning_rate * (target - self.Q[key])

        if terminal:
            self.start_episode()
            return "Exit"

        action = self.choose_action(state)
        self.prev_state, self.prev_action = state, action
        return action

# %%
# Agent manipulation
def train(model, episodes=1000, max_steps=200):
    for _ in range(episodes):
        model.start_episode()                 # clear state if last episode was cut off
        env = VacuumEnvironment2d()
        agent = Agent(model.program)
        env.add_thing(agent)                  # starts at (0, 3)
        env.run(max_steps)

def print_policy(model):
    arrows = {"Up": "↑", "Down": "↓", "Left": "←", "Right": "→"}
    for y in range(3, -1, -1):                # top row first
        row = []
        for x in range(4):
            v = gridValues[x][y]
            if v == "X":   row.append("X")
            elif v != 0:   row.append(str(v))
            else:          row.append(arrows[model.best_action((x, y))])
        print(" ".join(f"{c:>3}" for c in row))

# %%
# demonstration

model = ReinforcementAgent()
train(model, episodes=1000)
print_policy(model)

# Greedy run to display the learned path
model.epsilon = 0
model.start_episode()
env = VacuumEnvironment2d()
agent = Agent(model.program)
env.add_thing(agent)
env.run(50)
env.displayPathing()

# %%
model.epsilon = 0
model.start_episode()
env = VacuumEnvironment2d()
agent = Agent(model.program)
env.add_thing(agent)
env.run(50)
env.displayPathing()
