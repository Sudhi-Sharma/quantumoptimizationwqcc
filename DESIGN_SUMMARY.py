"""
SYSTEM DESIGN SUMMARY - One-Page Reference

This document provides a quick reference for the Cascade Defense Optimizer.
See ARCHITECTURE.md for detailed design documentation.
"""

# ============================================================================
# PROBLEM DEFINITION
# ============================================================================

PROBLEM = """
Given a critical infrastructure network, select which nodes to protect
(harden) under a limited budget to minimize total system failure from
cascading failures.

Example: Power grid with 100 substations. Budget: protect 10.
Which 10 should we harden to minimize blackout damage?
"""

# ============================================================================
# KEY INSIGHT: WHY THIS IS HARD
# ============================================================================

INSIGHT = """
Cascading failures are NONLOCAL:
    • Protecting node A saves its neighbors
    • But neighbors' neighbors also benefit
    • Protecting a "hub" might save 50% of network
    • Protecting a "leaf" might save 1%
    
This is why GREEDY (pick most critical) is suboptimal:
    • Missing synergies between protections
    • Not accounting for second-order effects
    
Solution: Use OPTIMIZATION algorithms that explore combinations
"""

# ============================================================================
# SYSTEM ARCHITECTURE AT A GLANCE
# ============================================================================

ARCHITECTURE = """
INPUT (Network + Budget)
    |
    v
GRAPH MODEL (NetworkX)
    • Node: capacity, load, importance
    • Edge: flow dependency
    | 
    v
CASCADE SIMULATION (Load Redistribution)
    • Overload when stress > 1.0
    • Failed nodes redistribute load to neighbors
    • Repeat until cascade stops
    |
    v
OPTIMIZATION (3 Algorithms)
    • Greedy: O(n²), ~5sec ← use as baseline
    • Genetic: O(n⁴), ~30sec ← best quality/time
    • ILP: exponential ← optimal if n<20
    |
    v
BEST PROTECTION SET [node_ids]
    • Expected damage reduction: X%
    • Visualizations
    • Performance metrics
"""

# ============================================================================
# COMPONENTS
# ============================================================================

COMPONENTS = {
    'graph.py': {
        'purpose': 'Infrastructure network representation',
        'key_class': 'InfrastructureGraph',
        'methods': [
            'build_scale_free_network(n_nodes)',
            'build_power_grid_topology(n_nodes)',
            'protect_nodes(node_ids)',
            'get_node_stress(node)',
            'get_network_stats()',
        ]
    },
    'cascade.py': {
        'purpose': 'Model cascading failures',
        'key_class': 'CascadeSimulator',
        'methods': [
            'simulate_cascade(initial_failures)',
            'calculate_impact()',
        ]
    },
    'optimizer.py': {
        'purpose': '3 optimization algorithms',
        'key_classes': [
            'GreedyOptimizer',
            'GeneticOptimizer', 
            'IntegerProgrammingOptimizer'
        ],
        'function': 'compare_optimizers() - run all 3'
    },
    'visualization.py': {
        'purpose': 'Plotting network, cascades, statistics',
        'key_functions': [
            'visualize_network()',
            'visualize_cascade_evolution()',
            'plot_network_statistics()'
        ]
    },
    'config.py': {
        'purpose': 'All tunable parameters',
        'key_params': [
            'DEFAULT_NUM_NODES',
            'DEFAULT_BUDGET',
            'OVERLOAD_THRESHOLD',
            'REDISTRIBUTION_FACTOR'
        ]
    }
}

# ============================================================================
# CASCADE FAILURE MECHANISM
# ============================================================================

CASCADE_MECHANISM = """
1. Initial Failure
   └─ Node X fails (attack, hardware fault)

2. Load Redistribution
   └─ Node X's load L_X shifts to predecessors
   └─ Each gets: L_X / (neighbors * 1.2)

3. Stress Calculation
   └─ stress_i = (base_load + received_load) / capacity_i

4. Overload Cascade
   └─ IF stress_i > 1.0 THEN node_i fails
   └─ Triggers step 2 for new failures

5. Feedback Loop
   └─ REPEAT until cascade stops or network collapses

RESULT: Single initial failure can cascade to many nodes!
"""

# ============================================================================
# ALGORITHMS AT A GLANCE
# ============================================================================

ALGORITHMS = {
    'Greedy': {
        'idea': 'Iteratively pick most impactful node',
        'complexity': 'O(budget * n²)',
        'runtime': '~5 seconds for n=20',
        'quality': 'Good baseline',
        'pros': ['Fast', 'Interpretable'],
        'cons': ['Myopic (no lookahead)', 'May miss optimum'],
        'best_for': 'Quick prototyping, baseline',
    },
    'Genetic Algorithm': {
        'idea': 'Population-based search with crossover/mutation',
        'complexity': 'O(generations * pop_size * n²)',
        'runtime': '~30 seconds for n=20',
        'quality': 'Often near-optimal',
        'pros': ['Handles nonconvexity', 'Robust'],
        'cons': ['Parameter tuning', 'Slower than greedy'],
        'best_for': 'Best quality/time tradeoff',
    },
    'Integer Programming (ILP)': {
        'idea': 'Exact optimization via brute force or B&B',
        'complexity': 'Exponential, O(C(n,budget))',
        'runtime': '~20 seconds for n=15, budget=3',
        'quality': 'Optimal',
        'pros': ['Finds true optimum', 'Good for small n'],
        'cons': ['Only works for n<20, budget<5'],
        'best_for': 'Small instances, validation',
    }
}

# ============================================================================
# QUICK START
# ============================================================================

QUICKSTART = """
1. Install:
   pip install -r requirements.txt

2. Run full pipeline:
   python main.py

3. Run demos:
   python quickstart.py

4. Custom optimization:
   from graph import InfrastructureGraph
   from optimizer import compare_optimizers
   
   graph = InfrastructureGraph()
   graph.build_scale_free_network(n_nodes=20)
   test_failures = [0, 1, 5]
   
   results = compare_optimizers(graph, budget=5, test_failures=test_failures)
   
   for method, result in results.items():
       print(f"{method}: score={result['score']:.4f}")
"""

# ============================================================================
# OBJECTIVE FUNCTION
# ============================================================================

OBJECTIVE = """
minimize E[Impact(S)]

Where:
  S                = set of protected nodes
  Impact(S)        = total capacity lost to cascades
  E[Impact(S)]     = average over test failure scenarios
  
Example:
  If we protect [0, 5, 12]:
    • Test failure at node 1: 20% capacity lost
    • Test failure at node 3: 15% capacity lost
    • Test failure at node 7: 25% capacity lost
    • Score = (20 + 15 + 25) / 3 = 20% average damage
  
  Goal: Find [a, b, c] minimizing this score
"""

# ============================================================================
# CONSTRAINTS
# ============================================================================

CONSTRAINTS = """
Budget Constraint:
    |S| ≤ budget_nodes
    
    Only X nodes can be protected due to cost/resources

Integrality Constraint (for ILP):
    x_i ∈ {0, 1}
    
    Each node is either protected or not (no partial protection)

Feasibility:
    All protected nodes must be in original network
"""

# ============================================================================
# PERFORMANCE METRICS
# ============================================================================

METRICS = """
Solution Quality:
  • Impact Score: % of network capacity lost (lower=better)
  • Failures Averted: # nodes that don't fail due to protection
  • Cascade Depth: Iterations until cascade stops

Algorithm Performance:
  • Runtime: Wall-clock execution time
  • Quality Gap: vs optimal / vs greedy
  • Scalability: How time grows with n

Network Properties:
  • Avg Stress: Mean(load/capacity)
  • Network Resilience: 1 - (failed_nodes / total_nodes)
"""

# ============================================================================
# ALGORITHM COMPARISON TABLE
# ============================================================================

COMPARISON = """
              Greedy    Genetic   ILP
Rank 1:       Speed     Quality   Quality
Speed:        ⭐⭐⭐⭐⭐ ⭐⭐⭐   ⭐⭐
Quality:      ⭐⭐⭐   ⭐⭐⭐⭐ ⭐⭐⭐⭐⭐
Robustness:   ⭐⭐⭐   ⭐⭐⭐⭐ ⭐⭐⭐
Tuning:       None      Many      Few

RECOMMENDATION:
  1. Greedy:   Always run (fast baseline)
  2. Genetic:  Run if time permits (best value)
  3. ILP:      Only if n < 20 and budget < 5

BEST OVERALL: Use best solution from all three
"""

# ============================================================================
# COMMON PITFALLS & SOLUTIONS
# ============================================================================

PITFALLS = """
Pitfall 1: Network Too Small
  └─ With n=10, hard to see cascades
  └─ Solution: Use n >= 15 for meaningful cascades

Pitfall 2: Budget Too High
  └─ Protecting 50% of nodes is trivial
  └─ Solution: budget << n (e.g., budget=5, n=20)

Pitfall 3: All Algorithms Converge to Same Solution
  └─ Might indicate problem is "easy" (convex)
  └─ Solution: Try harder problems or check assumptions

Pitfall 4: Genetic Algorithm Stagnates
  └─ Population converges, no innovation
  └─ Solution: Increase mutation_rate or population_size

Pitfall 5: ILP Too Slow
  └─ Trying to brute force n > 20
  └─ Solution: Use branch_and_bound or switch to GA
"""

# ============================================================================
# EXTENSIONS
# ============================================================================

EXTENSIONS = """
EASY (1-2 hours):
  • Multi-level protection (partial hardening)
  • Cost-benefit analysis (different protection costs)
  • Stochastic failures (probabilistic) vs deterministic

MEDIUM (2-4 hours):
  • Temporal dynamics (cascades over time)
  • Recovery models (nodes self-heal)
  • Real power grid data integration
  • Simulated annealing optimizer

HARD (4+ hours):
  • Reinforcement learning for adaptive protection
  • Multi-objective optimization (cost vs resilience)
  • Neural network surrogate for cascade simulator
  • Real cyber-physical integration
"""

# ============================================================================
# KEY FILES TO READ
# ============================================================================

KEY_FILES = """
Start Here:
  1. README.md - Quick reference
  2. quickstart.py - 8 runnable demos

Core System:
  3. graph.py - Understand network model
  4. cascade.py - Understand cascade dynamics
  5. optimizer.py - Compare algorithms

Deep Dive:
  6. config.py - Tunable parameters
  7. ARCHITECTURE.md - Full design document
  8. main.py - Full pipeline

Visualization:
  9. visualization.py - Plotting utilities
"""

# ============================================================================
# SYSTEM REQUIREMENTS
# ============================================================================

REQUIREMENTS = """
Time to Understand: 30 minutes
Time to Use: 5 minutes
Time to Customize: 1-2 hours
Time to Extend: Variable (2 hours - weeks)

Files Created: 9 (graph, cascade, optimizer, visualization, config, main, quickstart, README, ARCHITECTURE)
Lines of Code: ~2000
Documentation: ~3000 lines
"""

# ============================================================================
# PRINT REFERENCE
# ============================================================================

if __name__ == '__main__':
    import sys
    
    print("\n" + "="*75)
    print("CASCADE DEFENSE OPTIMIZER - DESIGN SUMMARY")
    print("="*75)
    
    sections = [
        ("PROBLEM", PROBLEM),
        ("KEY INSIGHT", INSIGHT),
        ("ARCHITECTURE", ARCHITECTURE),
        ("CASCADE MECHANISM", CASCADE_MECHANISM),
        ("ALGORITHM OVERVIEW", "\n".join(f"{k}:\n  {v['idea']}" for k,v in ALGORITHMS.items())),
        ("QUICK START", QUICKSTART),
        ("COMPARISON", COMPARISON),
        ("METRICS", METRICS),
        ("RECOMMENDATIONS", PITFALLS),
    ]
    
    for i, (title, content) in enumerate(sections, 1):
        print(f"\n{i}. {title}")
        print("-" * 75)
        print(content)
    
    print("\n" + "="*75)
    print("See ARCHITECTURE.md for complete design documentation")
    print("="*75 + "\n")
