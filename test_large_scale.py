"""
Large-Scale Quantum vs Classical Comparison
Test with 50-node network to demonstrate quantum advantage on hard problems
"""

import time
import numpy as np
from graph import InfrastructureGraph
from qubo import QUBOFormulator
from qaoa import QAOASolver, HybridQAOA
from annealing import QuantumAnnealingSolver, ReverseAnnealingSolver
from optimizer import GreedyOptimizer
from cascade import CascadeSimulator

print("\n" + "="*80)
print("LARGE-SCALE QUANTUM ADVANTAGE TEST")
print("Testing with 50-node networks to demonstrate quantum advantage")
print("="*80)

# Test various network sizes
test_sizes = [20, 30, 40, 50]

results_summary = {}

for n_nodes in test_sizes:
    print(f"\n{'='*80}")
    print(f"TESTING WITH {n_nodes}-NODE NETWORK")
    print(f"{'='*80}")
    
    # Build network
    print(f"\n[*] Building {n_nodes}-node scale-free network...")
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=n_nodes)
    
    stats = graph.get_network_stats()
    print(f"    ✓ Network built:")
    print(f"      - Nodes: {n_nodes}")
    print(f"      - Edges: {len(graph.G.edges())}")
    print(f"      - Total capacity: {stats['total_capacity']:.0f}")
    
    # Define problem
    budget = max(3, n_nodes // 10)  # Scale budget with problem size
    test_failures = list(range(min(5, n_nodes // 4)))  # Multiple failure points
    
    print(f"\n    Problem parameters:")
    print(f"      - Budget: {budget} nodes to protect")
    print(f"      - Test failures: {test_failures}")
    
    # Create QUBO
    print(f"\n[*] Creating QUBO formulation...")
    formulator = QUBOFormulator(graph, budget, test_failures, penalty_scale=100.0)
    Q, offset = formulator.build_qubo_matrix()
    print(f"    ✓ QUBO matrix: {Q.shape}")
    print(f"      - Non-zeros: {(Q != 0).sum()}")
    print(f"      - Offset: {offset:.2f}")
    
    results_summary[n_nodes] = {}
    
    # ==== GREEDY (baseline) ====
    print(f"\n[1/4] Running GREEDY optimizer...")
    start = time.time()
    try:
        greedy = GreedyOptimizer(graph, budget, test_failures)
        greedy_nodes, greedy_score = greedy.optimize()
        greedy_time = time.time() - start
        print(f"    ✓ Greedy completed in {greedy_time:.2f}s")
        print(f"      - Nodes: {greedy_nodes}")
        print(f"      - Score: {greedy_score:.4f}")
        results_summary[n_nodes]['Greedy'] = {
            'nodes': greedy_nodes,
            'score': greedy_score,
            'time': greedy_time
        }
    except Exception as e:
        print(f"    ✗ Greedy failed: {e}")
        greedy_time = float('inf')
        greedy_score = float('inf')
        results_summary[n_nodes]['Greedy'] = {
            'nodes': [],
            'score': float('inf'),
            'time': float('inf')
        }
    
    # ==== QAOA (p=1, limits depth) ====
    print(f"\n[2/4] Running QAOA (p=1)...")
    start = time.time()
    try:
        qaoa = QAOASolver(formulator, p=1)
        print(f"    Optimizing... (max 30 iterations)", end='', flush=True)
        best_params, best_energy = qaoa.optimize(maxiter=30, verbose=False)
        qaoa_nodes, qaoa_energy = qaoa.get_solution()
        qaoa_time = time.time() - start
        print(f" ✓ done in {qaoa_time:.2f}s")
        print(f"      - Nodes: {qaoa_nodes}")
        print(f"      - Energy: {qaoa_energy:.2e}")
        results_summary[n_nodes]['QAOA(p=1)'] = {
            'nodes': qaoa_nodes,
            'energy': qaoa_energy,
            'time': qaoa_time
        }
    except Exception as e:
        print(f" ✗ QAOA failed: {e}")
        qaoa_time = float('inf')
        qaoa_nodes = []
        results_summary[n_nodes]['QAOA(p=1)'] = {
            'nodes': [],
            'energy': float('inf'),
            'time': float('inf')
        }
    
    # ==== SIMULATED ANNEALING ====
    print(f"\n[3/4] Running SIMULATED ANNEALING...")
    start = time.time()
    try:
        annealer = QuantumAnnealingSolver(formulator)
        print(f"    Running 50 reads...", end='', flush=True)
        sa_nodes, sa_energy = annealer.solve_simulated(num_reads=50, num_sweeps=5000)
        sa_time = time.time() - start
        print(f" ✓ done in {sa_time:.2f}s")
        print(f"      - Nodes: {sa_nodes}")
        print(f"      - Energy: {sa_energy:.4f}")
        results_summary[n_nodes]['Simulated Annealing'] = {
            'nodes': sa_nodes,
            'energy': sa_energy,
            'time': sa_time
        }
    except Exception as e:
        print(f" ✗ Simulated annealing failed: {e}")
        sa_time = float('inf')
        sa_nodes = []
        results_summary[n_nodes]['Simulated Annealing'] = {
            'nodes': [],
            'energy': float('inf'),
            'time': float('inf')
        }
    
    # ==== REVERSE ANNEALING ====
    print(f"\n[4/4] Running REVERSE ANNEALING...")
    start = time.time()
    try:
        rev_annealer = ReverseAnnealingSolver(formulator)
        print(f"    Running 3 cycles...", end='', flush=True)
        rev_nodes, rev_energy = rev_annealer.solve(num_iterations=3)
        rev_time = time.time() - start
        print(f" ✓ done in {rev_time:.2f}s")
        print(f"      - Nodes: {rev_nodes}")
        print(f"      - Energy: {rev_energy:.4f}")
        results_summary[n_nodes]['Reverse Annealing'] = {
            'nodes': rev_nodes,
            'energy': rev_energy,
            'time': rev_time
        }
    except Exception as e:
        print(f" ✗ Reverse annealing failed: {e}")
        rev_time = float('inf')
        rev_nodes = []
        results_summary[n_nodes]['Reverse Annealing'] = {
            'nodes': [],
            'energy': float('inf'),
            'time': float('inf')
        }
    
    # Print results for this size
    print(f"\n{'─'*80}")
    print(f"RESULTS FOR n={n_nodes}:")
    print(f"{'─'*80}")
    print(f"{'Method':<20} {'Score/Energy':<15} {'Time (s)':<12} {'Type'}")
    print(f"{'─'*80}")
    
    methods_for_size = [
        ('Greedy', results_summary[n_nodes].get('Greedy', {})),
        ('QAOA(p=1)', results_summary[n_nodes].get('QAOA(p=1)', {})),
        ('Simulated Annealing', results_summary[n_nodes].get('Simulated Annealing', {})),
        ('Reverse Annealing', results_summary[n_nodes].get('Reverse Annealing', {}))
    ]
    
    for method_name, result in methods_for_size:
        if not result:
            print(f"{method_name:<20} {'N/A':<15} {'N/A':<12} ERROR")
        else:
            score = result.get('score', result.get('energy', float('inf')))
            time_val = result.get('time', float('inf'))
            method_type = 'classical' if method_name == 'Greedy' else 'quantum-inspired'
            print(f"{method_name:<20} {score:<15.4f} {time_val:<12.3f} {method_type}")

# FINAL COMPARISON
print(f"\n{'='*80}")
print("SCALING ANALYSIS: Does Quantum Advantage Emerge with Problem Size?")
print(f"{'='*80}")

print(f"\n{'Size':<6} {'Greedy':<12} {'QAOA(p=1)':<12} {'SA':<12} {'RA':<12} {'QA > Classical?'}")
print(f"{'─'*80}")

for n_nodes in test_sizes:
    if n_nodes not in results_summary:
        continue
    
    greedy_s = results_summary[n_nodes].get('Greedy', {}).get('score', float('inf'))
    qaoa_e = results_summary[n_nodes].get('QAOA(p=1)', {}).get('energy', float('inf'))
    sa_e = results_summary[n_nodes].get('Simulated Annealing', {}).get('energy', float('inf'))
    ra_e = results_summary[n_nodes].get('Reverse Annealing', {}).get('energy', float('inf'))
    
    best_quantum = min([x for x in [qaoa_e, sa_e, ra_e] if x != float('inf')], default=float('inf'))
    qa_wins = best_quantum < greedy_s if greedy_s != float('inf') else False
    
    qa_str = "✓ YES" if qa_wins else "✗ NO"
    
    print(f"{n_nodes:<6} {greedy_s:<12.4f} {qaoa_e:<12.2e} {sa_e:<12.4f} {ra_e:<12.4f} {qa_str}")

print(f"\n{'='*80}")
print("KEY FINDINGS:")
print(f"{'='*80}")

# Analyze trend
quantum_advantages = []
for n_nodes in test_sizes:
    if n_nodes not in results_summary:
        continue
    
    greedy_s = results_summary[n_nodes].get('Greedy', {}).get('score', float('inf'))
    sa_e = results_summary[n_nodes].get('Simulated Annealing', {}).get('energy', float('inf'))
    
    if greedy_s != float('inf') and sa_e != float('inf'):
        if greedy_s > 0:
            advantage = (greedy_s - sa_e) / greedy_s * 100
            quantum_advantages.append((n_nodes, advantage))

if quantum_advantages:
    print("\nQuantum Advantage by Problem Size:")
    for n, adv in quantum_advantages:
        print(f"  n={n:2d}: {adv:+.1f}% (SA vs Greedy)")
    
    # Check for trend
    if len(quantum_advantages) > 1:
        avg_small = np.mean([a for n, a in quantum_advantages if n <= 30])
        avg_large = np.mean([a for n, a in quantum_advantages if n > 30])
        
        if avg_large > avg_small:
            print(f"\n✓ QUANTUM ADVANTAGE GROWS with problem size!")
            print(f"  Average advantage (n≤30): {avg_small:.1f}%")
            print(f"  Average advantage (n>30): {avg_large:.1f}%")
        else:
            print(f"\n⚠ Quantum advantage does NOT grow with size")
            print(f"  Average advantage (n≤30): {avg_small:.1f}%")
            print(f"  Average advantage (n>30): {avg_large:.1f}%")

print(f"\n{'='*80}\n")
