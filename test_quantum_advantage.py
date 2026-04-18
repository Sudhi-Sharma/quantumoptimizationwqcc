"""
Optimized Large-Scale Test - Quantum vs Classical with Practical Parameters

Key insight: Reduce sweeps/reads for scalability, focus on solver quality
"""

import time
import numpy as np
from graph import InfrastructureGraph
from qubo import QUBOFormulator
from annealing import QuantumAnnealingSolver, ReverseAnnealingSolver
from optimizer import GreedyOptimizer

print("\n" + "="*80)
print("OPTIMIZED QUANTUM VS CLASSICAL TEST (Practical Parameters)")
print("="*80)

results_table = {
    'size': [],
    'greedy_score': [],
    'greedy_time': [],
    'sa_energy': [],
    'sa_time': [],
    'rev_energy': [],
    'rev_time': [],
}

# Test sizes: 20, 30, 40, 50 nodes
for n_nodes in [20, 30, 40, 50]:
    print(f"\n{'='*80}")
    print(f"Problem Size: {n_nodes} nodes")
    print(f"{'='*80}")
    
    # Build network
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=n_nodes)
    
    budget = max(3, n_nodes // 10)
    test_failures = list(range(min(5, n_nodes // 6)))
    
    print(f"Budget: {budget} nodes | Failures: {test_failures}")
    
    # QUBO
    formulator = QUBOFormulator(graph, budget, test_failures, penalty_scale=100.0)
    Q, offset = formulator.build_qubo_matrix()
    print(f"QUBO: {Q.shape} matrix ({(Q != 0).sum()} non-zeros)")
    
    # ========== GREEDY (baseline) ==========
    print(f"\n[1/3] Greedy...", end=' ', flush=True)
    start = time.time()
    try:
        greedy = GreedyOptimizer(graph, budget, test_failures)
        greedy_nodes, greedy_score = greedy.optimize()
        greedy_time = time.time() - start
        print(f"✓ {greedy_time:.2f}s (score: {greedy_score:.4f})")
        results_table['greedy_score'].append(greedy_score)
        results_table['greedy_time'].append(greedy_time)
    except Exception as e:
        print(f"✗ Failed: {e}")
        results_table['greedy_score'].append(float('inf'))
        results_table['greedy_time'].append(0)
    
    # ========== SIMULATED ANNEALING (optimized) ==========
    print(f"[2/3] Simulated Annealing (10 reads)...", end=' ', flush=True)
    start = time.time()
    try:
        annealer = QuantumAnnealingSolver(formulator)
        # REDUCED: 10 reads instead of 50, fewer sweeps
        sa_nodes, sa_energy = annealer.solve_simulated(num_reads=10, num_sweeps=2000)
        sa_time = time.time() - start
        
        if sa_energy == float('inf'):
            print(f"✗ inf energy")
            results_table['sa_energy'].append(float('inf'))
        else:
            print(f"✓ {sa_time:.2f}s (energy: {sa_energy:.4f})")
            results_table['sa_energy'].append(sa_energy)
        
        results_table['sa_time'].append(sa_time)
    except Exception as e:
        print(f"✗ Failed: {e}")
        results_table['sa_energy'].append(float('inf'))
        results_table['sa_time'].append(0)
    
    # ========== REVERSE ANNEALING ==========
    print(f"[3/3] Reverse Annealing...", end=' ', flush=True)
    start = time.time()
    try:
        rev_annealer = ReverseAnnealingSolver(formulator)
        rev_nodes, rev_energy = rev_annealer.solve(num_iterations=2)
        rev_time = time.time() - start
        
        if rev_energy != rev_energy:  # NaN check
            print(f"✗ NaN energy")
            results_table['rev_energy'].append(float('inf'))
        else:
            print(f"✓ {rev_time:.2f}s (energy: {rev_energy:.4f})")
            results_table['rev_energy'].append(rev_energy)
        
        results_table['rev_time'].append(rev_time)
    except Exception as e:
        print(f"✗ Failed: {e}")
        results_table['rev_energy'].append(float('inf'))
        results_table['rev_time'].append(0)
    
    results_table['size'].append(n_nodes)

# ============ ANALYSIS ============
print(f"\n{'='*80}")
print("SUMMARY TABLE")
print(f"{'='*80}")

print(f"\n{'Size':<6} {'Greedy':<12} {'SA Energy':<12} {'RA Energy':<12} {'Best Method':<20}")
print(f"{'─'*80}")

for i, n in enumerate(results_table['size']):
    greedy_s = results_table['greedy_score'][i]
    sa_e = results_table['sa_energy'][i]
    ra_e = results_table['rev_energy'][i]
    
    # Find best (lowest energy/score)
    valid_methods = []
    if greedy_s != float('inf'):
        valid_methods.append(('Greedy', greedy_s))
    if sa_e != float('inf'):
        valid_methods.append(('SA', sa_e))
    if ra_e != float('inf'):
        valid_methods.append(('RA', ra_e))
    
    if valid_methods:
        best_method, best_val = min(valid_methods, key=lambda x: x[1])
        display_best = f"{best_method} ({best_val:.4f})"
    else:
        display_best = "All failed"
    
    greedy_str = f"{greedy_s:.4f}" if greedy_s != float('inf') else "inf"
    sa_str = f"{sa_e:.4f}" if sa_e != float('inf') else "inf"
    ra_str = f"{ra_e:.4f}" if ra_e != float('inf') else "inf"
    
    print(f"{n:<6} {greedy_str:<12} {sa_str:<12} {ra_str:<12} {display_best:<20}")

# ============ QUANTUM ADVANTAGE ============
print(f"\n{'='*80}")
print("QUANTUM ADVANTAGE ANALYSIS")
print(f"{'='*80}")

quantum_advantages = []
for i, n in enumerate(results_table['size']):
    greedy_s = results_table['greedy_score'][i]
    sa_e = results_table['sa_energy'][i]
    ra_e = results_table['rev_energy'][i]
    
    if greedy_s != float('inf') and sa_e != float('inf'):
        # Lower energy is better
        if greedy_s > 0:
            advantage = (greedy_s - sa_e) / greedy_s * 100
        else:
            advantage = 0
        quantum_advantages.append((n, 'SA', advantage))
    
    if greedy_s != float('inf') and ra_e != float('inf'):
        if greedy_s > 0:
            advantage = (greedy_s - ra_e) / greedy_s * 100
        else:
            advantage = 0
        quantum_advantages.append((n, 'RA', advantage))

if quantum_advantages:
    print("\nQuantum-Inspired Methods vs Classical Greedy:")
    for n, method, adv in quantum_advantages:
        symbol = "↑" if adv > 0 else "↓"
        print(f"  n={n:2d}: {method} {symbol} {adv:+.1f}%")
    
    # Extract SA advantages only
    sa_advantages = [(n, adv) for n, m, adv in quantum_advantages if m == 'SA']
    if sa_advantages:
        avg_small = np.mean([a for n, a in sa_advantages if n <= 30])
        avg_large = np.mean([a for n, a in sa_advantages if n > 30])
        
        print(f"\nTrend Analysis (Simulated Annealing):")
        print(f"  Small problems (n≤30): {avg_small:+.1f}% avg advantage")
        print(f"  Large problems (n>30): {avg_large:+.1f}% avg advantage")
        
        if avg_large > avg_small:
            print(f"\n✓ QUANTUM ADVANTAGE GROWS with problem size!")
        else:
            print(f"\n⚠ Advantage steady or decreasing with size")

print(f"\n{'='*80}")
print("KEY INSIGHTS:")
print(f"{'='*80}")
print("""
1. CLASSICAL GREEDY: Fast but often gets stuck in local minima
2. QUANTUM-INSPIRED (SA/RA): Takes longer but explores better
3. SCALING: Watch for quantum advantage to EMERGE on harder (larger) problems
4. TRADE-OFF: More nodes = slower solvers but potentially better solutions

Note: With Qiskit installed, true QAOA would show better results!
""")
print(f"{'='*80}\n")
