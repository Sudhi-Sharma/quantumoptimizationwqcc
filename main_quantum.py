"""
Main Quantum Pipeline: Full workflow for cascade defense optimization

Orchestrates:
1. Network building
2. QUBO formulation
3. Quantum & classical solving
4. Result comparison
5. Visualization
"""

import sys
from typing import List

from graph import InfrastructureGraph
from cascade import CascadeSimulator
from qubo import QUBOFormulator, QUBOAnalyzer
from qaoa import QAOASolver
from annealing import QuantumAnnealingSolver, ReverseAnnealingSolver
from compare import QuantumClassicalComparison
from config import DEFAULT_NUM_NODES, DEFAULT_BUDGET


def main_quantum_pipeline():
    """Complete quantum optimization pipeline."""
    
    print("\n" + "="*70)
    print("QUANTUM CASCADE DEFENSE OPTIMIZER")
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
    
    # ===== PHASE 2: QUBO FORMULATION =====
    print("\n[PHASE 2] Formulating QUBO Problem...")
    print("-" * 70)
    
    # Define test failures
    test_failures = list(range(min(5, stats['total_nodes'])))
    
    print(f"Test failure scenarios: {test_failures}")
    
    # Create QUBO formulator
    formulator = QUBOFormulator(graph, DEFAULT_BUDGET, test_failures, 
                               penalty_scale=100.0)
    
    Q, offset = formulator.build_qubo_matrix()
    print(f"\n✓ QUBO matrix built:")
    print(f"  - Size: {Q.shape}")
    print(f"  - Non-zero elements: {(Q != 0).sum()}")
    print(f"  - Offset: {offset:.2f}")
    
    # Analyze QUBO
    analyzer = QUBOAnalyzer(Q)
    analyzer.print_summary()
    
    # ===== PHASE 3: QUANTUM SOLVING =====
    print("\n[PHASE 3] Quantum Solving...")
    print("-" * 70)
    
    print("\n3a. QAOA Solver (p=1)...")
    try:
        qaoa_solver = QAOASolver(formulator, p=1)
        best_params, best_energy = qaoa_solver.optimize(maxiter=30, verbose=False)
        qaoa_nodes, qaoa_energy = qaoa_solver.get_solution()
        
        print(f"  ✓ QAOA completed")
        print(f"    - Protected nodes: {qaoa_nodes}")
        print(f"    - Energy: {qaoa_energy:.4f}")
    except Exception as e:
        print(f"  ⚠ QAOA failed: {e}")
        qaoa_nodes = []
    
    print("\n3b. Simulated Annealing...")
    try:
        annealer = QuantumAnnealingSolver(formulator)
        sa_nodes, sa_energy = annealer.solve_simulated(num_reads=30)
        
        print(f"  ✓ Simulated annealing completed")
        print(f"    - Protected nodes: {sa_nodes}")
        print(f"    - Energy: {sa_energy:.4f}")
    except Exception as e:
        print(f"  ⚠ Simulated annealing failed: {e}")
        sa_nodes = []
    
    print("\n3c. Reverse Annealing...")
    try:
        rev_annealer = ReverseAnnealingSolver(formulator)
        rev_nodes, rev_energy = rev_annealer.solve(num_iterations=5)
        
        print(f"  ✓ Reverse annealing completed")
        print(f"    - Protected nodes: {rev_nodes}")
        print(f"    - Energy: {rev_energy:.4f}")
    except Exception as e:
        print(f"  ⚠ Reverse annealing failed: {e}")
        rev_nodes = []
    
    # ===== PHASE 4: COMPARISON =====
    print("\n[PHASE 4] Comparing Quantum vs Classical...")
    print("-" * 70)
    
    comparison = QuantumClassicalComparison(graph, DEFAULT_BUDGET, test_failures)
    results = comparison.compare_all()
    
    # ===== PHASE 5: DETAILED ANALYSIS =====
    print("\n[PHASE 5] Detailed Analysis...")
    print("-" * 70)
    
    for method, result in results.items():
        print(f"\n{method}:")
        print(f"  Type: {result['type']}")
        print(f"  Impact: {result['impact']:.4f}")
        print(f"  Runtime: {result['time']:.2f}s")
        print(f"  Nodes: {result['nodes']}")
        
        # Evaluate cascade impact
        quality = formulator.evaluate_solution_quality(result['nodes'])
        if quality['valid']:
            print(f"  Cascade protection: {(1 - quality['avg_impact']):.2%}")
    
    # ===== PHASE 6: SUMMARY =====
    print("\n" + "="*70)
    print("QUANTUM PIPELINE SUMMARY")
    print("="*70)
    
    best_method = min(results.items(), key=lambda x: x[1]['impact'])
    print(f"\nBest optimizer: {best_method[0]}")
    print(f"  Impact score: {best_method[1]['impact']:.4f}")
    print(f"  Runtime: {best_method[1]['time']:.2f}s")
    print(f"  Protected nodes: {best_method[1]['nodes']}")
    
    # Identify quantum advantage
    classical_methods = {k: v for k, v in results.items() 
                        if v['type'] == 'classical'}
    quantum_methods = {k: v for k, v in results.items() 
                      if v['type'] in ['quantum', 'quantum_inspired', 'hybrid']}
    
    if classical_methods and quantum_methods:
        best_classical = min(classical_methods.items(), 
                           key=lambda x: x[1]['impact'])
        best_quantum = min(quantum_methods.items(), 
                         key=lambda x: x[1]['impact'])
        
        improvement = (best_classical[1]['impact'] - best_quantum[1]['impact']) / best_classical[1]['impact'] * 100
        
        print(f"\nQuantum Advantage:")
        print(f"  Best classical: {best_classical[0]} ({best_classical[1]['impact']:.4f})")
        print(f"  Best quantum: {best_quantum[0]} ({best_quantum[1]['impact']:.4f})")
        print(f"  Improvement: {improvement:.1f}%")
    
    print("\n" + "="*70)


def demo_qubo_construction():
    """Demonstrate QUBO construction."""
    
    print("\n" + "="*70)
    print("QUBO CONSTRUCTION DEMO")
    print("="*70)
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=10)
    
    test_failures = [0, 1, 2]
    budget = 3
    
    print(f"\nNetwork: {len(graph.G.nodes())} nodes")
    print(f"Budget: {budget}")
    print(f"QUBO penalty scale: 100.0\n")
    
    formulator = QUBOFormulator(graph, budget, test_failures, penalty_scale=100.0)
    Q, offset = formulator.build_qubo_matrix()
    
    print("QUBO Matrix:")
    print(f"  Shape: {Q.shape}")
    print(f"  Diagonal sum: {Q.diagonal().sum():.2f}")
    print(f"  Off-diagonal sum: {(Q - np.diag(Q.diagonal())).sum():.2f}")
    print(f"  Offset: {offset:.2f}")
    
    # Print first few matrix elements
    print("\nFirst 5x5 submatrix:")
    print(Q[:5, :5])
    
    # Test penalty scaling
    print("\nEffect of penalty scaling:")
    for penalty in [10, 100, 1000]:
        form = QUBOFormulator(graph, budget, test_failures, penalty_scale=penalty)
        Q_p, _ = form.build_qubo_matrix()
        analyzer = QUBOAnalyzer(Q_p)
        hardness = analyzer.get_problem_hardness()
        print(f"  Penalty {penalty:4d}: Hardness={hardness}")


import numpy as np

if __name__ == '__main__':
    # Run demos
    demo_qubo_construction()
    
    # Run main pipeline
    main_quantum_pipeline()
