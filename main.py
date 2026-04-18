"""
Main execution pipeline for Cascade Defense Optimizer
"""

import sys
import random
import numpy as np
from typing import List

from config import DEFAULT_NUM_NODES, DEFAULT_BUDGET
from graph import InfrastructureGraph
from cascade import CascadeSimulator
from optimizer import (
    GreedyOptimizer, GeneticOptimizer, IntegerProgrammingOptimizer,
    compare_optimizers
)
from visualization import (
    visualize_network, visualize_cascade_evolution, plot_network_statistics,
    visualize_solution_comparison
)


def main():
    """
    Complete pipeline:
    1. Build infrastructure network
    2. Analyze vulnerability
    3. Compare optimization approaches
    4. Visualize results
    """
    
    print("="*70)
    print("CRITICAL INFRASTRUCTURE CASCADE DEFENSE OPTIMIZER")
    print("="*70)
    
    # ===== PHASE 1: NETWORK CONSTRUCTION =====
    print("\n[PHASE 1] Building Infrastructure Network...")
    print("-" * 70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=DEFAULT_NUM_NODES)
    
    stats = graph.get_network_stats()
    print(f"✓ Network built:")
    print(f"  - Nodes: {stats['total_nodes']}")
    print(f"  - Total Capacity: {stats['total_capacity']:.0f}")
    print(f"  - Total Load: {stats['total_load']:.0f}")
    print(f"  - Average Stress: {stats['avg_stress']:.2f}")
    
    # ===== PHASE 2: VULNERABILITY ANALYSIS =====
    print("\n[PHASE 2] Analyzing Network Vulnerability...")
    print("-" * 70)
    
    # Test single-node failures to understand impact
    print("Testing single-node failures:\n")
    node_impacts = {}
    
    for node in sorted(graph.G.nodes())[:5]:  # Test first 5 nodes
        simulator = CascadeSimulator(graph)
        stats_cascade, cascade_seq = simulator.simulate_cascade([node], verbose=False)
        impact = simulator.calculate_impact()
        node_impacts[node] = impact
        
        importance = graph.G.nodes[node]['importance']
        print(f"  Node {node:2d} (importance={importance:.2f}): "
              f"{impact*100:.1f}% network capacity lost ({stats_cascade['failed_nodes']} nodes failed)")
    
    # ===== PHASE 3: DEFINE TEST FAILURES =====
    print("\n[PHASE 3] Defining Test Failure Scenarios...")
    print("-" * 70)
    
    # Create diverse failure scenarios
    test_failures = []
    
    # High-importance nodes
    importance_scores = [(n, graph.G.nodes[n]['importance']) for n in graph.G.nodes()]
    importance_scores.sort(key=lambda x: x[1], reverse=True)
    test_failures.extend([n[0] for n in importance_scores[:3]])
    
    # Random nodes
    test_failures.extend(random.sample(list(graph.G.nodes()), 2))
    
    test_failures = list(set(test_failures))[:5]  # Keep top 5 unique
    print(f"✓ Test scenarios: {test_failures}")
    
    # ===== PHASE 4: OPTIMIZATION =====
    print("\n[PHASE 4] Running Optimization Algorithms...")
    print("-" * 70)
    
    results = compare_optimizers(graph, DEFAULT_BUDGET, test_failures, timeout=60)
    
    # ===== PHASE 5: DETAILED EVALUATION =====
    print("\n[PHASE 5] Detailed Evaluation of Best Solutions...")
    print("-" * 70)
    
    for method, result in results.items():
        print(f"\n{method.upper()}:")
        print(f"  Protected nodes: {result['nodes']}")
        print(f"  Average impact score: {result['score']:.4f}")
        print(f"  Runtime: {result['time']:.2f}s")
        
        # Test against all failure scenarios
        print(f"  Impact per scenario:")
        for failure in test_failures:
            graph_copy = InfrastructureGraph(seed=42)
            graph_copy.build_scale_free_network(n_nodes=DEFAULT_NUM_NODES)
            graph_copy.protect_nodes(result['nodes'])
            
            simulator = CascadeSimulator(graph_copy)
            stats_cascade, _ = simulator.simulate_cascade([failure], verbose=False)
            impact = simulator.calculate_impact()
            
            print(f"    Failure at node {failure}: {impact*100:.1f}% capacity lost")
    
    # ===== PHASE 6: VISUALIZATION =====
    print("\n[PHASE 6] Generating Visualizations...")
    print("-" * 70)
    
    try:
        import matplotlib.pyplot as plt
        
        # Plot 1: Network statistics
        print("  • Network statistics...")
        plot_network_statistics(graph)
        plt.savefig('/tmp/network_stats.png', dpi=150, bbox_inches='tight')
        plt.close()
        
        # Plot 2: Network structure with best solution
        print("  • Network with best solution...")
        best_method = min(results.items(), key=lambda x: x[1]['score'])[0]
        best_nodes = results[best_method]['nodes']
        
        visualize_network(graph, title=f'Infrastructure Network (Best: {best_method})',
                        highlight_nodes=best_nodes)
        plt.savefig('/tmp/network_structure.png', dpi=150, bbox_inches='tight')
        plt.close()
        
        # Plot 3: Cascade evolution
        print("  • Cascade evolution...")
        visualize_cascade_evolution(graph, initial_failures=[test_failures[0]],
                                   title='Cascade Failure Propagation')
        plt.savefig('/tmp/cascade_evolution.png', dpi=150, bbox_inches='tight')
        plt.close()
        
        print("✓ Visualizations saved to /tmp/")
        
    except Exception as e:
        print(f"  ⚠ Visualization error: {e}")
    
    # ===== SUMMARY =====
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    
    best_method = min(results.items(), key=lambda x: x[1]['score'])
    print(f"\nBESTOPTIMIZATION METHOD: {best_method[0].upper()}")
    print(f"  Score: {best_method[1]['score']:.4f}")
    print(f"  Protected nodes: {best_method[1]['nodes']}")
    print(f"  Runtime: {best_method[1]['time']:.2f}s")
    
    print("\n" + "="*70)


def run_custom_scenario(budget: int = 5, n_nodes: int = 25):
    """
    Run optimization on a custom network.
    
    Args:
        budget: Number of nodes to protect
        n_nodes: Number of nodes in network
    """
    print(f"\n{'='*70}")
    print(f"Custom Scenario: {n_nodes} nodes, protect {budget}")
    print(f"{'='*70}")
    
    # Build network
    graph = InfrastructureGraph(seed=42)
    graph.build_power_grid_topology(n_nodes=n_nodes)
    
    # Create test failures
    test_failures = random.sample(list(graph.G.nodes()), min(3, n_nodes // 5))
    
    # Optimize
    results = compare_optimizers(graph, budget, test_failures)
    
    return results


def benchmark_scalability():
    """
    Benchmark how algorithms scale with network size.
    """
    print("\n" + "="*70)
    print("SCALABILITY BENCHMARK")
    print("="*70)
    
    import time
    
    network_sizes = [10, 15, 20, 25]
    budget = 3
    
    print(f"\nBudget: {budget} nodes")
    print(f"Network size vs Runtime (seconds)")
    print(f"-" * 70)
    print(f"{'Size':<8} {'Greedy':<12} {'Genetic':<12} {'ILP':<12}")
    print(f"-" * 70)
    
    for n_nodes in network_sizes:
        graph = InfrastructureGraph(seed=42)
        graph.build_scale_free_network(n_nodes=n_nodes)
        test_failures = [0, 1]  # Fixed test
        
        times = {}
        
        # Greedy
        greedy = GreedyOptimizer(graph, budget, test_failures)
        start = time.time()
        greedy.optimize()
        times['greedy'] = time.time() - start
        
        # Genetic
        ga = GeneticOptimizer(graph, budget, test_failures, pop_size=20, generations=30)
        start = time.time()
        ga.optimize()
        times['genetic'] = time.time() - start
        
        # ILP
        ilp = IntegerProgrammingOptimizer(graph, budget, test_failures)
        start = time.time()
        ilp.optimize(method='branch_and_bound')
        times['ilp'] = time.time() - start
        
        print(f"{n_nodes:<8} {times['greedy']:<12.3f} {times['genetic']:<12.3f} {times['ilp']:<12.3f}")


if __name__ == '__main__':
    # Run main pipeline
    main()
    
    # Optional: Run benchmarks
    # benchmark_scalability()
    
    # Optional: Run custom scenario
    # run_custom_scenario(budget=5, n_nodes=30)
