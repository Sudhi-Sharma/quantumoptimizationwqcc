"""
Configuration and constants for Cascade Defense Optimizer
"""

# Network Configuration
DEFAULT_NUM_NODES = 20
DEFAULT_NETWORK_DENSITY = 0.15  # probability of edge between nodes
DEFAULT_BUDGET = 5  # number of nodes to protect

# Node Attributes
MIN_CAPACITY = 50
MAX_CAPACITY = 200
MIN_RISK = 0.05
MAX_RISK = 0.30

# Cascade Failure Parameters
OVERLOAD_THRESHOLD = 1.0  # load/capacity ratio to trigger failure
REDISTRIBUTION_FACTOR = 1.2  # load multiplier when redistributing through neighbors
MAX_CASCADE_ITERATIONS = 100
FAILURE_DETECTION_THRESHOLD = 0.5  # % of network needed to preserve

# Optimization Parameters
GENETIC_ALGORITHM = {
    "population_size": 50,
    "generations": 100,
    "mutation_rate": 0.1,
    "crossover_rate": 0.8,
    "elite_size": 2,
}

SIMULATED_ANNEALING = {
    "initial_temp": 100.0,
    "cooling_rate": 0.95,
    "iterations_per_temp": 50,
    "min_temp": 0.1,
}

# Visualization
VISUALIZATION_ENABLED = True
FIGSIZE = (14, 10)
NODE_SIZE_SCALE = 300
FONT_SIZE = 8
