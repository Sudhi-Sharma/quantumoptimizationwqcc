"""
Quick Start & Usage Guide

Run this file to see working examples of the Cascade Defense Optimizer
"""

import sys
import os
import time
import numpy as np
import random

from graph import InfrastructureGraph
from cascade import CascadeSimulator
from optimizer import GreedyOptimizer, GeneticOptimizer, IntegerProgrammingOptimizer
from config import DEFAULT_NUM_NODES, DEFAULT_BUDGET


def demo_1_build_network():
    """Demo 1: Build and inspect a network"""
    print("\n" + "=" * 70)
    print("DEMO 1: BUILD & INSPECT NETWORK")
    print("=" * 70)

    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=15)

    stats = graph.get_network_stats()

    print("\nNetwork Stats:")
    print(f"  Nodes: {stats['total_nodes']}")
    print(f"  Total Capacity: {stats['total_capacity']:.0f}")
    print(f"  Total Load: {stats['total_load']:.0f}")
    print(f"  Average Stress: {stats['avg_stress']:.2f}")

    importance_scores = [
        (n, graph.G.nodes[n]["importance"])
        for n in graph.G.nodes()
    ]
    importance_scores.sort(key=lambda x: x[1], reverse=True)

    print("\nTop 5 important nodes:")
    for node, imp in importance_scores[:5]:
        capacity = graph.G.nodes[node]["capacity"]
        load = graph.G.nodes[node]["load"]
        stress = load / capacity if capacity > 0 else 0
        print(f"  Node {node:2d}: importance={imp:.3f}, stress={stress:.2f}")

    return graph


def demo_2_cascade_simulation(graph):
    """Demo 2: Simulate cascade from single node failure"""
    print("\n" + "=" * 70)
    print("DEMO 2: CASCADE FAILURE SIMULATION")
    print("=" * 70)

    print("\nSimulating cascading failure starting from node 0...")

    simulator = CascadeSimulator(graph)
    stats, cascade_sequence = simulator.simulate_cascade([0], verbose=True)

    print("\nCascade Result:")
    print(f"  Total failed nodes: {stats['failed_nodes']}")
    print(f"  Operational nodes: {stats['operational_nodes']}")
    print(f"  Total impact: {simulator.calculate_impact():.2%} capacity lost")

    print(f"\nCascade sequence ({len(cascade_sequence)} total failures):")
    for i, event in enumerate(cascade_sequence[:10]):
        print(
            f"  {i+1}. Node {event['failed_node']} - "
            f"{event['reason']} (stress={event['stress']:.2f})"
        )

    if len(cascade_sequence) > 10:
        print(f"  ... and {len(cascade_sequence)-10} more")


def demo_3_protection_effect(graph):
    """Demo 3: Show effect of protecting nodes"""
    print("\n" + "=" * 70)
    print("DEMO 3: PROTECTION EFFECT")
    print("=" * 70)

    print("\nScenario 1: No protection")
    simulator = CascadeSimulator(graph)
    stats_no, _ = simulator.simulate_cascade([0])
    impact_no = simulator.calculate_impact()

    print(f"  Failed nodes: {stats_no['failed_nodes']}/15")
    print(f"  Impact: {impact_no:.2%}")

    print("\nScenario 2: Protect node 0")

    graph_copy = InfrastructureGraph(seed=42)
    graph_copy.build_scale_free_network(n_nodes=15)
    graph_copy.protect_nodes([0])

    simulator2 = CascadeSimulator(graph_copy)
    stats_yes, _ = simulator2.simulate_cascade([0])
    impact_yes = simulator2.calculate_impact()

    print(f"  Failed nodes: {stats_yes['failed_nodes']}/15")
    print(f"  Impact: {impact_yes:.2%}")
    print(f"  Improvement: {(impact_no - impact_yes):.2%}")


def demo_4_greedy_optimization(graph):
    """Demo 4: Run greedy optimization"""
    print("\n" + "=" * 70)
    print("DEMO 4: GREEDY OPTIMIZATION")
    print("=" * 70)

    test_failures = [0, 1, 3, 5]

    print(f"\nTest failure scenarios: {test_failures}")
    print("\nRunning Greedy Optimizer (budget=3)...")

    optimizer = GreedyOptimizer(graph, budget=3, test_failures=test_failures)
    best_nodes, score = optimizer.optimize()

    print(f"\nBest solution: {best_nodes}")
    print(f"Average impact score: {score:.4f}")


def demo_5_genetic_optimization(graph):
    """Demo 5: Run genetic algorithm"""
    print("\n" + "=" * 70)
    print("DEMO 5: GENETIC ALGORITHM")
    print("=" * 70)

    test_failures = [0, 1, 3, 5]

    print("\nRunning Genetic Algorithm (budget=3, pop=20, gen=30)...")

    optimizer = GeneticOptimizer(
        graph,
        budget=3,
        test_failures=test_failures,
        pop_size=20,
        generations=30
    )

    best_nodes, score = optimizer.optimize()

    print(f"\nBest solution: {best_nodes}")
    print(f"Average impact score: {score:.4f}")


def demo_6_integer_programming(graph):
    """Demo 6: Run ILP"""
    print("\n" + "=" * 70)
    print("DEMO 6: INTEGER LINEAR PROGRAMMING")
    print("=" * 70)

    test_failures = [0, 1, 3]

    print("\nRunning ILP (budget=2, brute force small case)...")

    optimizer = IntegerProgrammingOptimizer(
        graph,
        budget=2,
        test_failures=test_failures
    )

    best_nodes, score = optimizer.optimize(method="brute_force")

    print(f"\nBest solution: {best_nodes}")
    print(f"Average impact score: {score:.4f}")


def demo_7_algorithm_comparison(graph):
    """Demo 7: Compare all algorithms"""
    print("\n" + "=" * 70)
    print("DEMO 7: ALGORITHM COMPARISON")
    print("=" * 70)

    test_failures = [0, 1, 3, 5]
    budget = 3

    print(f"\nComparing algorithms on 15-node network, budget={budget}")
    print(f"Test scenarios: {test_failures}\n")

    results = {}

    # Greedy
    print("Running Greedy...")
    start = time.time()
    optimizer = GreedyOptimizer(graph, budget, test_failures)
    nodes, score = optimizer.optimize()
    elapsed = time.time() - start
    results["Greedy"] = {"nodes": nodes, "score": score, "time": elapsed}
    print(f"  Done: {nodes}, score={score:.4f}, time={elapsed:.2f}s\n")

    # Genetic
    print("Running Genetic...")
    start = time.time()
    optimizer = GeneticOptimizer(
        graph,
        budget,
        test_failures,
        pop_size=15,
        generations=20
    )
    nodes, score = optimizer.optimize()
    elapsed = time.time() - start
    results["Genetic"] = {"nodes": nodes, "score": score, "time": elapsed}
    print(f"  Done: {nodes}, score={score:.4f}, time={elapsed:.2f}s\n")

    # ILP
    print("Running ILP...")
    start = time.time()
    optimizer = IntegerProgrammingOptimizer(graph, budget, test_failures)
    nodes, score = optimizer.optimize(method="brute_force")
    elapsed = time.time() - start
    results["ILP"] = {"nodes": nodes, "score": score, "time": elapsed}
    print(f"  Done: {nodes}, score={score:.4f}, time={elapsed:.2f}s\n")

    print("=" * 70)
    print("COMPARISON SUMMARY")
    print("=" * 70)

    print(f"{'Algorithm':<15} {'Score':<12} {'Time(s)':<10} Nodes")
    print("-" * 70)

    for name, r in results.items():
        print(
            f"{name:<15} {r['score']:<12.4f} "
            f"{r['time']:<10.2f} {r['nodes']}"
        )

    best_alg = min(results.items(), key=lambda x: x[1]["score"])
    print(f"\nBest: {best_alg[0]} with score {best_alg[1]['score']:.4f}")


def demo_8_visualization():
    """Demo 8: Visualization"""
    print("\n" + "=" * 70)
    print("DEMO 8: VISUALIZATION")
    print("=" * 70)

    try:
        import matplotlib.pyplot as plt
        from visualization import visualize_network, plot_network_statistics

        output_dir = "demo_outputs"
        os.makedirs(output_dir, exist_ok=True)

        graph = InfrastructureGraph(seed=42)
        graph.build_scale_free_network(n_nodes=15)

        print("\nGenerating network visualization...")
        visualize_network(graph, title="Infrastructure Network")
        plt.savefig(
            os.path.join(output_dir, "demo_network.png"),
            dpi=150,
            bbox_inches="tight"
        )
        plt.close()
        print("  Saved to demo_outputs/demo_network.png")

        print("Generating network statistics...")
        plot_network_statistics(graph)
        plt.savefig(
            os.path.join(output_dir, "demo_stats.png"),
            dpi=150,
            bbox_inches="tight"
        )
        plt.close()
        print("  Saved to demo_outputs/demo_stats.png")

    except Exception as e:
        print(f"Visualization error: {e}")


if __name__ == "__main__":
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "  CASCADE DEFENSE OPTIMIZER - QUICK START DEMO".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "=" * 68 + "╝")

    graph = demo_1_build_network()
    demo_2_cascade_simulation(graph)
    demo_3_protection_effect(graph)
    demo_4_greedy_optimization(graph)
    demo_5_genetic_optimization(graph)
    demo_6_integer_programming(graph)
    demo_7_algorithm_comparison(graph)
    demo_8_visualization()

    print("\n" + "=" * 70)
    print("DEMO COMPLETE")
    print("=" * 70)
    print("\nTo run full pipeline: python main.py")
    print("To rerun demo: python quickstart.py\n")