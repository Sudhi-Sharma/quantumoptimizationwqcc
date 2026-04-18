"""
QUICK CHEATSHEET - Copy & Paste Ready Code Snippets
"""

# ============================================================================
# 1. BASIC NETWORK & CASCADE
# ============================================================================

# Create and inspect network
from graph import InfrastructureGraph
from cascade import CascadeSimulator

graph = InfrastructureGraph()
graph.build_scale_free_network(n_nodes=20)

# Get network info
stats = graph.get_network_stats()
print(f"Network: {stats['total_nodes']} nodes, capacity={stats['total_capacity']:.0f}")

# Simulate cascade from single failure
simulator = CascadeSimulator(graph)
stats, sequence = simulator.simulate_cascade([0])  # Fail node 0
print(f"Cascade: {stats['failed_nodes']} nodes failed, impact={simulator.calculate_impact():.2%}")


# ============================================================================
# 2. GREEDY OPTIMIZATION (FAST)
# ============================================================================

from optimizer import GreedyOptimizer

test_failures = [0, 1, 5]  # Test against these failures
optimizer = GreedyOptimizer(graph, budget=5, test_failures=test_failures)
best_nodes, score = optimizer.optimize()
print(f"Protect: {best_nodes}, score={score:.4f}")


# ============================================================================
# 3. GENETIC ALGORITHM (BEST QUALITY)
# ============================================================================

from optimizer import GeneticOptimizer

optimizer = GeneticOptimizer(
    graph, 
    budget=5, 
    test_failures=test_failures,
    pop_size=50,           # Population size
    generations=100,       # Number of generations
    mutation_rate=0.1      # Mutation probability
)
best_nodes, score = optimizer.optimize()
print(f"Protect: {best_nodes}, score={score:.4f}")


# ============================================================================
# 4. INTEGER PROGRAMMING (OPTIMAL)
# ============================================================================

from optimizer import IntegerProgrammingOptimizer

optimizer = IntegerProgrammingOptimizer(graph, budget=5, test_failures=test_failures)

# Use brute force (exact but slow)
best_nodes, score = optimizer.optimize(method='brute_force')

# Or use branch & bound (faster approximation)
best_nodes, score = optimizer.optimize(method='branch_and_bound')
print(f"Protect: {best_nodes}, score={score:.4f}")


# ============================================================================
# 5. COMPARE ALL THREE
# ============================================================================

from optimizer import compare_optimizers

results = compare_optimizers(graph, budget=5, test_failures=test_failures)

# Results dict:
# {
#   'greedy': {'nodes': [...], 'score': 0.23, 'time': 1.5},
#   'genetic': {'nodes': [...], 'score': 0.18, 'time': 45.2},
#   'ilp': {'nodes': [...], 'score': 0.18, 'time': 12.3}
# }

for method, result in results.items():
    print(f"{method:10} | nodes={result['nodes']}, score={result['score']:.4f}, time={result['time']:.1f}s")


# ============================================================================
# 6. TEST PROTECTION STRATEGY
# ============================================================================

# Create new graph instance
test_graph = InfrastructureGraph()
test_graph.build_scale_free_network(n_nodes=20)

# Protect certain nodes
protected_nodes = [0, 2, 5, 7, 12]
test_graph.protect_nodes(protected_nodes)

# Simulate cascade with protection
simulator = CascadeSimulator(test_graph)
stats_with_protection, _ = simulator.simulate_cascade([1])

# Compare to without protection
graph_no_protect = InfrastructureGraph()
graph_no_protect.build_scale_free_network(n_nodes=20)
simulator2 = CascadeSimulator(graph_no_protect)
stats_no_protection, _ = simulator2.simulate_cascade([1])

improvement = (simulator2.calculate_impact() - simulator.calculate_impact()) * 100
print(f"Protection improved resilience by {improvement:.1f}%")


# ============================================================================
# 7. ANALYZE NETWORK
# ============================================================================

# Find most important nodes
importance_scores = [(n, graph.G.nodes[n]['importance']) 
                     for n in graph.G.nodes()]
importance_scores.sort(key=lambda x: x[1], reverse=True)

print("Top 5 critical nodes:")
for node, importance in importance_scores[:5]:
    capacity = graph.G.nodes[node]['capacity']
    load = graph.G.nodes[node]['load']
    stress = load / capacity
    print(f"  Node {node}: importance={importance:.3f}, stress={stress:.2f}")


# ============================================================================
# 8. POWER GRID TOPOLOGY
# ============================================================================

# Realistic power grid (hub + clusters + transmission)
graph = InfrastructureGraph()
graph.build_power_grid_topology(n_nodes=50)

# Get top-importance (substation) nodes
importance = [(n, graph.G.nodes[n]['importance']) for n in graph.G.nodes()]
importance.sort(key=lambda x: x[1], reverse=True)
test_failures = [n[0] for n in importance[:5]]  # Fail top nodes

results = compare_optimizers(graph, budget=10, test_failures=test_failures)


# ============================================================================
# 9. BENCHMARK ALL ALGORITHMS
# ============================================================================

import time
import random

for n_nodes in [10, 15, 20, 25]:
    graph = InfrastructureGraph()
    graph.build_scale_free_network(n_nodes=n_nodes)
    test_failures = random.sample(list(graph.G.nodes()), 3)
    budget = 3
    
    print(f"\n{n_nodes} nodes:")
    
    # Greedy
    start = time.time()
    opt = GreedyOptimizer(graph, budget, test_failures)
    _, score = opt.optimize()
    elapsed = time.time() - start
    print(f"  Greedy:   time={elapsed:6.2f}s  score={score:.4f}")
    
    # Genetic
    start = time.time()
    opt = GeneticOptimizer(graph, budget, test_failures, generations=50)
    _, score = opt.optimize()
    elapsed = time.time() - start
    print(f"  Genetic:  time={elapsed:6.2f}s  score={score:.4f}")
    
    # ILP (brute force only for small)
    if n_nodes <= 15:
        start = time.time()
        opt = IntegerProgrammingOptimizer(graph, budget, test_failures)
        _, score = opt.optimize(method='brute_force')
        elapsed = time.time() - start
        print(f"  ILP:      time={elapsed:6.2f}s  score={score:.4f}")


# ============================================================================
# 10. VISUALIZATION
# ============================================================================

import matplotlib.pyplot as plt
from visualization import visualize_network, plot_network_statistics, visualize_cascade_evolution

# Network structure
fig = visualize_network(graph, title="My Infrastructure Network")
plt.savefig('/tmp/network.png')
plt.show()

# Network statistics
fig = plot_network_statistics(graph)
plt.savefig('/tmp/stats.png')
plt.show()

# How cascade spreads
fig = visualize_cascade_evolution(graph, initial_failures=[5], title="Cascade Evolution")
plt.savefig('/tmp/cascade.png')
plt.show()


# ============================================================================
# 11. CUSTOM PARAMETERS
# ============================================================================

from config import *

# To tweak parameters, edit config.py or override:
import config

# Get current values
print(f"Budget: {config.DEFAULT_BUDGET}")
print(f"Network size: {config.DEFAULT_NUM_NODES}")
print(f"Overload threshold: {config.OVERLOAD_THRESHOLD}")

# For custom analysis:
graph = InfrastructureGraph()
graph.build_scale_free_network(n_nodes=30)  # Custom size
test_failures = [0, 1, 2, 3, 4]             # More scenarios
budget = 6                                    # Higher budget

results = compare_optimizers(graph, budget, test_failures)


# ============================================================================
# 12. PRODUCTION WORKFLOW
# ============================================================================

def optimize_infrastructure(
    network_type: str = 'scale_free',
    n_nodes: int = 20,
    budget: int = 5,
    test_scenarios: int = 5
) -> dict:
    """
    Complete optimization pipeline.
    
    Args:
        network_type: 'scale_free', 'power_grid', or 'random'
        n_nodes: Number of network nodes
        budget: Number of nodes to protect
        test_scenarios: Number of failure scenarios to test
    
    Returns:
        Dictionary with optimization results
    """
    import random
    
    # Build network
    graph = InfrastructureGraph()
    if network_type == 'power_grid':
        graph.build_power_grid_topology(n_nodes)
    elif network_type == 'random':
        graph.build_random_network(n_nodes, density=0.15)
    else:  # scale_free
        graph.build_scale_free_network(n_nodes)
    
    # Define test failures
    test_failures = random.sample(list(graph.G.nodes()), 
                                  min(test_scenarios, n_nodes))
    
    # Run optimization
    results = compare_optimizers(graph, budget, test_failures)
    
    # Get best solution
    best = min(results.items(), key=lambda x: x[1]['score'])
    
    return {
        'network_type': network_type,
        'n_nodes': n_nodes,
        'budget': budget,
        'best_method': best[0],
        'protected_nodes': best[1]['nodes'],
        'score': best[1]['score'],
        'all_results': results
    }

# Usage
result = optimize_infrastructure(network_type='power_grid', n_nodes=25, budget=5)
print(f"Best: {result['best_method']}")
print(f"Protect: {result['protected_nodes']}")
print(f"Score: {result['score']:.4f}")


# ============================================================================
# END OF CHEATSHEET
# ============================================================================

print("""
For more examples, see:
  • quickstart.py (8 full examples)
  • main.py (full pipeline)
  • README.md (usage guide)
  • ARCHITECTURE.md (theory & design)
""")
