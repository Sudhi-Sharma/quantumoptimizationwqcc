"""
Quantum Quickstart - 8 Interactive Demos of Quantum Cascade Optimization

Quick-fire demonstrations of quantum solutions
"""

import time
import numpy as np
from graph import InfrastructureGraph
from cascade import CascadeSimulator
from qubo import QUBOFormulator, QUBOAnalyzer
from qaoa import QAOASolver
from annealing import QuantumAnnealingSolver, ReverseAnnealingSolver
from compare import QuantumClassicalComparison
from config import DEFAULT_BUDGET


def demo_1_build_network():
    """Demo 1: Build network and get stats."""
    print("\n" + "="*70)
    print("DEMO 1: Build Infrastructure Network")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=15)
    
    stats = graph.get_network_stats()
    
    print(f"\n✓ Network built:")
    print(f"  Nodes: {stats['total_nodes']}")
    print(f"  Edges: {len(graph.G.edges())}")
    print(f"  Total capacity: {stats['total_capacity']:.0f}")
    print(f"  Average degree: {stats['avg_degree']:.2f}")
    print(f"  Max stress node: #{stats['node_with_max_stress']} ({stats['max_stress']:.2f})")


def demo_2_cascade_simulation():
    """Demo 2: Simulate cascade failure."""
    print("\n" + "="*70)
    print("DEMO 2: Cascade Failure Simulation")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=12)
    
    # Simulate failure starting at node 0
    simulator = CascadeSimulator(graph)
    results = simulator.simulate_cascade(initial_failures=[0])
    
    print(f"\n✓ Cascade simulation:")
    print(f"  Initial failed: [0]")
    print(f"  Final failed (total): {results['final_failed_count']}")
    print(f"  Cascade depth: {results['cascade_depth']}")
    print(f"  Network impact: {results['impact']:.2%}")


def demo_3_qubo_formulation():
    """Demo 3: Convert to QUBO form."""
    print("\n" + "="*70)
    print("DEMO 3: QUBO Formulation")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=10)
    
    test_failures = [0, 1, 2]
    budget = 3
    
    formulator = QUBOFormulator(graph, budget, test_failures, penalty_scale=100.0)
    Q, offset = formulator.build_qubo_matrix()
    
    print(f"\n✓ QUBO formulation:")
    print(f"  Matrix size: {Q.shape}")
    print(f"  Non-zero elements: {(Q != 0).sum()}")
    print(f"  Offset: {offset:.2f}")
    
    analyzer = QUBOAnalyzer(Q)
    hardness = analyzer.get_problem_hardness()
    
    print(f"  Problem hardness: {hardness:.2f}")


def demo_4_qaoa_solver():
    """Demo 4: QAOA quantum solver."""
    print("\n" + "="*70)
    print("DEMO 4: QAOA Quantum Solver")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=8)
    
    formulator = QUBOFormulator(graph, budget=2, 
                              test_failures=[0, 1], penalty_scale=100.0)
    
    print(f"\nRunning QAOA (p=1)...")
    start = time.time()
    
    solver = QAOASolver(formulator, p=1)
    best_params, best_energy = solver.optimize(maxiter=20, verbose=False)
    nodes, energy = solver.get_solution()
    
    elapsed = time.time() - start
    
    print(f"✓ QAOA completed:")
    print(f"  Protected nodes: {nodes}")
    print(f"  Energy: {energy:.4f}")
    print(f"  Time: {elapsed:.3f}s")
    
    quality = formulator.evaluate_solution_quality(nodes)
    print(f"  Cascade impact: {quality['avg_impact']:.4f}")


def demo_5_simulated_annealing():
    """Demo 5: Simulated annealing solver."""
    print("\n" + "="*70)
    print("DEMO 5: Simulated Annealing")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=10)
    
    formulator = QUBOFormulator(graph, budget=3, 
                              test_failures=[0, 1, 2], penalty_scale=100.0)
    
    print(f"\nRunning simulated annealing...")
    start = time.time()
    
    solver = QuantumAnnealingSolver(formulator)
    nodes, energy = solver.solve_simulated(num_reads=20)
    
    elapsed = time.time() - start
    
    print(f"✓ Simulated annealing completed:")
    print(f"  Protected nodes: {nodes}")
    print(f"  Energy: {energy:.4f}")
    print(f"  Time: {elapsed:.3f}s")
    
    quality = formulator.evaluate_solution_quality(nodes)
    print(f"  Cascade impact: {quality['avg_impact']:.4f}")


def demo_6_reverse_annealing():
    """Demo 6: Reverse annealing solver."""
    print("\n" + "="*70)
    print("DEMO 6: Reverse Annealing")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=10)
    
    formulator = QUBOFormulator(graph, budget=3, 
                              test_failures=[0, 1, 2], penalty_scale=100.0)
    
    print(f"\nRunning reverse annealing...")
    start = time.time()
    
    solver = ReverseAnnealingSolver(formulator)
    nodes, energy = solver.solve(num_iterations=5)
    
    elapsed = time.time() - start
    
    print(f"✓ Reverse annealing completed:")
    print(f"  Protected nodes: {nodes}")
    print(f"  Energy: {energy:.4f}")
    print(f"  Time: {elapsed:.3f}s")
    
    quality = formulator.evaluate_solution_quality(nodes)
    print(f"  Cascade impact: {quality['avg_impact']:.4f}")


def demo_7_quantum_vs_classical():
    """Demo 7: Compare quantum vs classical."""
    print("\n" + "="*70)
    print("DEMO 7: Quantum vs Classical Comparison")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=12)
    
    budget = 3
    test_failures = [0, 1, 2]
    
    print(f"\nComparing optimization methods on 12-node network...")
    
    comparison = QuantumClassicalComparison(graph, budget, test_failures)
    results = comparison.compare_all()
    
    print(f"\n{'Method':<25} {'Impact':<12} {'Time':<10} {'Type':<15}")
    print("-" * 65)
    
    for method, result in sorted(results.items(), key=lambda x: x[1]['impact']):
        print(f"{method:<25} {result['impact']:<12.4f} {result['time']:<10.3f}s {result['type']:<15}")
    
    best = min(results.items(), key=lambda x: x[1]['impact'])
    print(f"\n✓ Best method: {best[0]}")


def demo_8_scaling_analysis():
    """Demo 8: Problem scaling analysis."""
    print("\n" + "="*70)
    print("DEMO 8: Scaling Analysis")
    print("="*70)
    
    print("\nAnalyzing performance scaling with problem size...\n")
    
    print(f"{'Size':<6} {'Greedy':<12} {'QAOA':<12} {'Sim Ann':<12} {'QA Advantage':<15}")
    print("-" * 60)
    
    for n_nodes in [6, 8, 10, 12]:
        graph = InfrastructureGraph(seed=42)
        graph.build_scale_free_network(n_nodes=n_nodes)
        
        budget = max(1, n_nodes // 4)
        test_failures = list(range(min(2, n_nodes)))
        
        comparison = QuantumClassicalComparison(graph, budget, test_failures)
        
        # Quick runs
        greedy_nodes = comparison.run_greedy()
        qaoa_nodes = comparison.run_qaoa()
        sa_nodes = comparison.run_simulated_annealing()
        
        formulator = comparison.formulator
        g_impact = formulator.evaluate_solution_quality(greedy_nodes)['avg_impact']
        q_impact = formulator.evaluate_solution_quality(qaoa_nodes)['avg_impact']
        s_impact = formulator.evaluate_solution_quality(sa_nodes)['avg_impact']
        
        advantage = (g_impact - q_impact) / max(g_impact, 0.001) * 100
        
        print(f"{n_nodes:<6} {g_impact:<12.4f} {q_impact:<12.4f} {s_impact:<12.4f} {advantage:+.1f}%")


def run_all_demos():
    """Run all 8 demos."""
    print("\n" + "="*70)
    print("QUANTUM CASCADE DEFENSE OPTIMIZER - QUICKSTART")
    print("8 Interactive Demonstrations")
    print("="*70)
    
    demos = [
        demo_1_build_network,
        demo_2_cascade_simulation,
        demo_3_qubo_formulation,
        demo_4_qaoa_solver,
        demo_5_simulated_annealing,
        demo_6_reverse_annealing,
        demo_7_quantum_vs_classical,
        demo_8_scaling_analysis
    ]
    
    for i, demo in enumerate(demos, 1):
        try:
            demo()
        except Exception as e:
            print(f"⚠ Demo {i} error: {e}")
    
    print("\n" + "="*70)
    print("✓ All demos completed!")
    print("="*70)


if __name__ == '__main__':
    run_all_demos()
