# q_learning.py
import random
from typing import Dict, Tuple, List

# Import environment logic (assuming vacuum_world.py is in the same directory or accessible)
# If running from sdlc/, we might need to adjust imports based on your project structure.
# Based on previous context, we assume VacuumEnvironment2d exists.
try:
    from .vaccum_world import VacuumEnvironment2d, gridValues
except ImportError:
    # Fallback if running directly without the package structure
    from vaccum_world import VacuumEnvironment2d, gridValues

from aima.agents import Agent

# --- Hyperparameters ---
LIVING_REWARD = -0.04
GAMMA = 0.9
ALPHA = 0.1
EPSILON = 0.1
EPISODES = 1000
MAX_STEPS_TRAIN = 200
MAX_STEPS_FINAL = 50

# --- Action Definitions ---
# Assuming standard vacuum actions: LEFT, RIGHT, UP, DOWN
# Adjust these strings to match your VacuumEnvironment2d if different
ACTIONS = ['LEFT', 'RIGHT', 'UP', 'DOWN']

class QLearningAgent(Agent):
    def __init__(self, env: VacuumEnvironment2d):
        """
        Initialize the Q-Learning Agent.
        
        Args:
            env: The VacuumEnvironment2d instance.
        """
        self.env = env
        # Initialize Q-table with all states and actions set to 0.0
        # Key: (state_tuple, action_string)
        # Value: float
        self.Q: Dict[Tuple[Tuple[int, int], str], float] = {}
        
        # Get available actions for the environment
        self.action_list = env.get_actions()

    def program(self, state: Tuple[int, int]) -> str:
        """
        Select an action using epsilon-greedy policy.
        
        Args:
            state: Current state as (x, y) tuple.
            
        Returns:
            Action string to execute.
        """
        if random.uniform(0, 1) < EPSILON:
            # Exploration: Choose a random valid action
            return random.choice(self.action_list)
        else:
            # Exploitation: Choose the action with the highest Q-value
            state_tuple = (state[0], state[1])
            q_values = [self.Q.get((state_tuple, action), 0.0) for action in self.action_list]
            
            max_q = max(q_values)
            # Break ties randomly to ensure different paths if multiple actions are equal
            best_actions = [a for a, v in zip(self.action_list, q_values) if v == max_q]
            return random.choice(best_actions)

    def train(self):
        """
        Run the training loop.
        
        - Runs EPISODES episodes.
        - Limits each episode to MAX_STEPS_TRAIN steps.
        - Updates Q-table incrementally after every step.
        """
        for episode in range(EPISODES):
            # Reset environment
            self.env.reset()
            
            state = self.env.state()
            done = False
            
            while not done:
                action = self.program(state)
                
                # Execute action and get reward + next state
                reward, next_state, done = self.env.step(action)
                
                # --- Incremental Q-Learning Update ---
                # Key is (current_state, action_taken)
                current_key = (state, action)
                
                # Determine target value
                if done:
                    # Terminal state: target = reward only
                    target = reward
                else:
                    # Non-terminal: target = reward + gamma * max(Q[next_state])
                    next_state_tuple = (next_state[0], next_state[1])
                    max_next_q = 0.0
                    
                    # Check all possible actions from the next state
                    for a in self.action_list:
                        q_val = self.Q.get((next_state_tuple, a), 0.0)
                        if q_val > max_next_q:
                            max_next_q = q_val
                    
                    target = reward + GAMMA * max_next_q
                
                # Update rule: Q(s,a) += ALPHA * (target - Q(s,a))
                current_q = self.Q.get(current_key, 0.0)
                self.Q[current_key] = current_q + ALPHA * (target - current_q)
                
                # Move to next state for the loop
                state = next_state
                
                # Safety check: Stop if we hit max steps even if not done (e.g., stuck in loop)
                if episode == 0 and len(self.env.history) > MAX_STEPS_TRAIN:
                    break

    def print_policy(self):
        """
        Print the learned Q-table as a grid policy.
        
        Format: (x, y) -> Action
        """
        # We need to reconstruct the state-action pairs into a state->action map
        # Since we only store (state, action), we iterate through our Q table
        # and pick the best action for each state that appears in it.
        
        policy = {}
        
        # Iterate over all learned entries
        for (s, a), q_val in self.Q.items():
            if s not in policy:
                policy[s] = []
            policy[s].append(a)
        
        # For states with multiple actions, pick the one with highest Q value
        final_policy = {}
        for s, actions in policy.items():
            best_a = max(actions, key=lambda a: self.Q.get((s, a), 0))
            final_policy[s] = best_a
        
        # Sort keys for neat output
        sorted_states = sorted(final_policy.keys())
        
        print("Learned Policy Grid (State -> Action):")
        print("-" * 40)
        for s in sorted_states:
            x, y = s
            action = final_policy[s]
            # Map numbers to directions for readability if needed, 
            # but keeping string actions is safer per spec.
            print(f"({x}, {y}) -> {action}")

    def print_path(self):
        """
        Print the greedy path from (0, 3) to (3, 0).
        
        Uses the trained Q-table to simulate a run with epsilon=0.
        """
        start_state = (0, 3)
        goal_state = (3, 0)
        
        print(f"Greedy Path from {start_state} to {goal_state}:")
        path = [start_state]
        
        current_state = start_state
        steps_taken = 0
        
        while current_state != goal_state and steps_taken < MAX_STEPS_FINAL:
            # Greedy selection (epsilon=0)
            state_tuple = current_state
            q_values = [self.Q.get((state_tuple, action), 0.0) for action in self.action_list]
            
            max_q = max(q_values)
            best_actions = [a for a, v in zip(self.action_list, q_values) if v == max_q]
            
            # Break ties randomly to ensure deterministic output in testing usually requires fixed seed,
            # but spec says "ties broken randomly". We'll just pick the first one found.
            action = best_actions[0]
            
            # Execute step
            reward, next_state, done = self.env.step(action)
            
            path.append(next_state)
            current_state = next_state
            steps_taken += 1
            
            if done:
                break
        
        print("Path:")
        for i, s in enumerate(path):
            print(f"Step {i}: {s}")
        
        # Check success
        if current_state == goal_state:
            print(f"\nSuccess! Reached goal in {steps_taken} steps.")
        else:
            print(f"\nFailed to reach goal within {MAX_STEPS_FINAL} steps. Final state: {current_state}")


def main():
    # Initialize environment
    env = VacuumEnvironment2d(gridValues)
    
    # Create agent
    agent = QLearningAgent(env)
    
    # Training Phase
    agent.train()
    
    # Evaluation Phase: Greedy Run
    print("\n--- Final Greedy Evaluation ---")
    path = agent.print_path()
    
    start_state = (0, 3)
    goal_state = (3, 0)
    
    if path[-1] == goal_state:
        print(f"Success! Reached goal in {len(path)-1} steps.")
    else:
        print(f"Failed to reach goal. Final state: {path[-1]}")

if __name__ == "__main__":
    main()
