from aima.agents import Agent

from .vaccum_world import VacuumEnvironment2d, gridValues


class QLearningAgent():
    def __init__(self):
        pass

    def program(self):
        pass

env = VacuumEnvironment2d(gridValues)
agent = Agent(QLearningAgent().program)
env.add_thing(agent)
env.run(50)
x, y = agent.location
print(f"History: {env.history}")
print(f"Ended on a square with value: {gridValues[x][y]}")
env.displayPathing()
print()
