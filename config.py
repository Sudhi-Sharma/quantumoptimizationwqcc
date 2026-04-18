"""
Configuration and constants for Cascade Defense Optimizer

IMPORTANT: Tunable parameters for sensitivity analysis and fair benchmarking.
Default values are based on empirical tuning; override for robustness testing.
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

# ╔════════════════════════════════════════════════════════════════╗
# ║ CASCADE FAILURE PARAMETERS (TUNABLE FOR SENSITIVITY ANALYSIS)   ║
# ╚════════════════════════════════════════════════════════════════╝
# Default values are based on literature; override for robustness testing

# Threshold for cascade activation (load/capacity ratio)
# Literature suggests: 0.8 (conservative), 1.0 (standard), 1.2 (lenient)
OVERLOAD_THRESHOLD = 1.0

# Load amplification when redistributing to neighbors
# Represents inefficiency/congestion in rerouting
# Literature suggests: 1.0 (efficient), 1.2 (realistic), 1.5 (lossy)
REDISTRIBUTION_FACTOR = 1.2

# Maximum cascade iterations (prevents infinite loops)
MAX_CASCADE_ITERATIONS = 100  # Usually converges in 20-50 iterations

# Minimum network connectivity to preserve (optional safety threshold)
FAILURE_DETECTION_THRESHOLD = 0.5  # % of network needed to preserve


# ╔════════════════════════════════════════════════════════════════╗
# ║ CASCADE SENSITIVITY ANALYSIS PRESETS                           ║
# ╚════════════════════════════════════════════════════════════════╝
# Use these for testing robustness to parameter variations

CASCADE_SENSITIVITY_SCENARIOS = {
    'conservative': {
        'overload_threshold': 0.8,  # Stricter failure criteria
        'redistribution_factor': 1.0,  # Perfect redistribution
    },
    'standard': {
        'overload_threshold': 1.0,
        'redistribution_factor': 1.2,
    },
    'aggressive': {
        'overload_threshold': 1.2,  # More lenient failure criteria
        'redistribution_factor': 1.5,  # Inefficient redistribution
    },
}


# ╔════════════════════════════════════════════════════════════════╗
# ║ OPTIMIZATION ALGORITHMS - FAIR COMPUTATIONAL BUDGETS            ║
# ╚════════════════════════════════════════════════════════════════╝

GENETIC_ALGORITHM = {
    "population_size": 50,
    "generations": 100,
    "mutation_rate": 0.1,  # Adaptive: decreases over generations
    "crossover_rate": 0.8,
    "elite_size": 2,
    
    # Fair budget: ~5000 cascade evaluations
    # (50 pop × 100 gen = 5000 fitness evaluations)
    "computational_budget": "~5000 cascade evaluations",
}

SIMULATED_ANNEALING = {
    "initial_temp": None,  # Will be auto-tuned based on problem size
    "cooling_rate": 0.95,
    "iterations_per_temp": 50,
    "min_temp": 0.001,
    
    # Fair budget: ~500 cascade evaluations
    # (100 reads × 50 sweeps = 5000 sweeps, ~500 evals per read)
    "computational_budget": "~500 cascade evaluations (per read)",
}

PARALLEL_TEMPERING = {
    "num_chains": 4,  # Multiple temperatures running in parallel
    "temperature_ladder": "logarithmic",  # Exponentially spaced temps
    "swap_frequency": 0.1,  # Probability of state exchange
    "computational_budget": "~500 cascade evaluations × 4 chains",
}


# ╔════════════════════════════════════════════════════════════════╗
# ║ QUBO FORMULATION - PRINCIPLED PENALTY SCALING                  ║
# ╚════════════════════════════════════════════════════════════════╝

QUBO = {
    "penalty_strategy": "adaptive",  # Options: 'adaptive', 'fixed'
    
    # Fixed penalty (if strategy='fixed'):
    "penalty_scale_fixed": 100.0,  # NOT RECOMMENDED: hardcoded value
    
    # Adaptive penalty (recommended):
    # penalty_scale = objective_scale / budget²
    # This ensures penalty dominates while cascade impact matters
    "auto_compute_penalty": True,
    
    # Objective function approximation:
    "cascade_approximation": "centrality",  # Options: 'centrality', 'degree', 'betweenness'
    
    # QAOA parameter initialization:
    "warm_start_from_greedy": True,
}


# ╔════════════════════════════════════════════════════════════════╗
# ║ QAOA CONFIGURATION                                             ║
# ╚════════════════════════════════════════════════════════════════╝

QAOA = {
    "layers": 2,  # p in QAOA (can be increased to 3, 4 for better approximation)
    "mixer_type": "standard",  # Options: 'standard' (X), 'xy', 'constrained'
    "optimizer": "COBYLA",  # Options: 'COBYLA', 'SPSA', 'Nelder-Mead'
    "optimizer_maxiter": 500,
    "shots": 1024,  # Measurement shots (higher = less noise)
    "backend": "aer_simulator",  # 'aer_simulator' (CPU) or 'qasm_simulator' (faster)
    
    # When real quantum hardware available:
    "hardware_backend": None,  # Set to 'ibm_quantum' or 'dwave_sampler'
}


# ╔════════════════════════════════════════════════════════════════╗
# ║ BENCHMARKING & REPRODUCTION SETTINGS                           ║
# ╚════════════════════════════════════════════════════════════════╝

BENCHMARKING = {
    "num_seeds": 10,  # Number of independent runs for statistical analysis
    "equal_time_budgets": True,  # Ensure all solvers get same computational budget
    "statistical_tests": True,  # Enable t-tests for significance
    "random_seed_base": 42,  # Base seed for reproducibility
    "verbose": True,  # Print progress
}


# Visualization
VISUALIZATION_ENABLED = True
FIGSIZE = (14, 10)
NODE_SIZE_SCALE = 300
FONT_SIZE = 8
