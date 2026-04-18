"""
Quantum Cascade Defense Optimizer - Hackathon Demo

Visualizes quantum vs classical optimization side-by-side
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import time

from graph import InfrastructureGraph
from cascade import CascadeSimulator
from qubo import QUBOFormulator
from qaoa import QAOASolver
from compare import QuantumClassicalComparison
from config import DEFAULT_BUDGET


def demo_quantum_vs_classical():
    """Quick demo: quantum vs classical optimization."""
    
    print("\n" + "="*70)
    print("QUANTUM VS CLASSICAL OPTIMIZATION DEMO")
    print("="*70 + "\n")
    
    # Build network
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=15)
    
    stats = graph.get_network_stats()
    print(f"Network: {stats['total_nodes']} nodes, {len(graph.G.edges())} edges")
    print(f"Total capacity: {stats['total_capacity']:.0f}\n")
    
    # Define test failures
    test_failures = [0, 1, 2, 3]
    budget = 4
    
    print(f"Budget for protection: {budget} nodes")
    print(f"Test failures: {test_failures}\n")
    
    # Setup comparison
    comparison = QuantumClassicalComparison(graph, budget, test_failures)
    formulator = comparison.formulator
    
    # Get solutions from key methods
    print("Running optimizers...\n")
    start = time.time()
    
    # Greedy (classical baseline)
    greedy_nodes = comparison.run_greedy()
    greedy_time = time.time() - start
    start = time.time()
    
    # QAOA (quantum)
    qaoa_nodes = comparison.run_qaoa()
    qaoa_time = time.time() - start
    start = time.time()
    
    # Simulated annealing (quantum-inspired)
    sa_nodes = comparison.run_simulated_annealing()
    sa_time = time.time() - start
    
    # Evaluate impacts
    greedy_quality = formulator.evaluate_solution_quality(greedy_nodes)
    qaoa_quality = formulator.evaluate_solution_quality(qaoa_nodes)
    sa_quality = formulator.evaluate_solution_quality(sa_nodes)
    
    # Print results
    print("RESULTS:")
    print("-" * 70)
    print(f"\n{'Method':<25} {'Nodes':<20} {'Impact':<10} {'Time':<8}")
    print("-" * 70)
    print(f"{'Greedy (classical)':<25} {str(greedy_nodes):<20} {greedy_quality['avg_impact']:<10.4f} {greedy_time:<8.3f}s")
    print(f"{'QAOA (quantum)':<25} {str(qaoa_nodes):<20} {qaoa_quality['avg_impact']:<10.4f} {qaoa_time:<8.3f}s")
    print(f"{'Simulated Annealing':<25} {str(sa_nodes):<20} {sa_quality['avg_impact']:<10.4f} {sa_time:<8.3f}s")
    
    # Calculate quantum advantage
    if greedy_quality['avg_impact'] > 0:
        qa_improvement = (greedy_quality['avg_impact'] - qaoa_quality['avg_impact']) / greedy_quality['avg_impact'] * 100
        sa_improvement = (greedy_quality['avg_impact'] - sa_quality['avg_impact']) / greedy_quality['avg_impact'] * 100
    else:
        qa_improvement = 0
        sa_improvement = 0
    
    print("\n" + "-" * 70)
    print("QUANTUM ADVANTAGE:")
    print(f"  QAOA improvement over Greedy: {qa_improvement:+.1f}%")
    print(f"  Simulated Annealing improvement: {sa_improvement:+.1f}%")
    
    speedup_qa = greedy_time / max(qaoa_time, 0.001)
    speedup_sa = greedy_time / max(sa_time, 0.001)
    print(f"\nRelative timing:")
    print(f"  QAOA: {speedup_qa:.2f}x vs Greedy")
    print(f"  Simulated Annealing: {speedup_sa:.2f}x vs Greedy")
    
    return {
        'graph': graph,
        'greedy': greedy_nodes,
        'qaoa': qaoa_nodes,
        'sa': sa_nodes,
        'greedy_quality': greedy_quality,
        'qaoa_quality': qaoa_quality,
        'sa_quality': sa_quality,
        'times': {
            'greedy': greedy_time,
            'qaoa': qaoa_time,
            'sa': sa_time
        }
    }


def visualize_solutions(results):
    """Create visualization comparing solutions."""
    
    print("\nGenerating visualization...")
    
    graph = results['graph']
    greedy_nodes = results['greedy']
    qaoa_nodes = results['qaoa']
    sa_nodes = results['sa']
    
    # Create network positions for consistent layout
    import networkx as nx
    pos = nx.spring_layout(graph.G, k=0.5, iterations=30, seed=42)
    
    # Create figure with 3 subplots
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    fig.suptitle('Cascade Defense Optimization: Classical vs Quantum', fontsize=16, fontweight='bold')
    
    methods = [
        ('Greedy (Classical)', greedy_nodes, axes[0]),
        ('QAOA (Quantum)', qaoa_nodes, axes[1]),
        ('Simulated Annealing', sa_nodes, axes[2])
    ]
    
    for method_name, protected_nodes, ax in methods:
        # Draw network
        node_colors = []
        node_sizes = []
        
        for node in graph.G.nodes():
            if node in protected_nodes:
                node_colors.append('#2ecc71')  # Green for protected
                node_sizes.append(800)
            else:
                node_colors.append('#ecf0f1')  # Light gray
                node_sizes.append(600)
        
        nx.draw_networkx_nodes(graph.G, pos, node_color=node_colors, 
                              node_size=node_sizes, ax=ax)
        nx.draw_networkx_edges(graph.G, pos, alpha=0.3, ax=ax, width=1.5)
        nx.draw_networkx_labels(graph.G, pos, font_size=8, ax=ax)
        
        ax.set_title(f'{method_name}\n({len(protected_nodes)} protected)', 
                    fontweight='bold', fontsize=12)
        ax.axis('off')
        
        # Add legend
        protected_patch = Rectangle((0, 0), 1, 1, fc='#2ecc71', label='Protected')
        unprotected_patch = Rectangle((0, 0), 1, 1, fc='#ecf0f1', label='Unprotected')
        ax.legend(handles=[protected_patch, unprotected_patch], loc='upper left')
    
    plt.tight_layout()
    plt.savefig('/tmp/quantum_vs_classical.png', dpi=150, bbox_inches='tight')
    print("  ✓ Saved: /tmp/quantum_vs_classical.png")
    
    # Create performance comparison chart
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle('Performance Metrics: Quantum vs Classical', fontsize=14, fontweight='bold')
    
    methods = ['Greedy', 'QAOA', 'Simulated\nAnnealing']
    impacts = [
        results['greedy_quality']['avg_impact'],
        results['qaoa_quality']['avg_impact'],
        results['sa_quality']['avg_impact']
    ]
    times = [
        results['times']['greedy'],
        results['times']['qaoa'],
        results['times']['sa']
    ]
    colors = ['#3498db', '#e74c3c', '#9b59b6']
    
    # Impact chart
    ax = axes[0]
    bars = ax.bar(methods, impacts, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
    ax.set_ylabel('Cascade Impact (lower is better)', fontweight='bold')
    ax.set_title('Solution Quality', fontweight='bold')
    ax.set_ylim(0, max(impacts) * 1.2)
    
    for bar, impact in zip(bars, impacts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{impact:.3f}', ha='center', va='bottom', fontweight='bold')
    
    # Time chart
    ax = axes[1]
    bars = ax.bar(methods, times, color=colors, alpha=0.7, edgecolor='black', linewidth=1.5)
    ax.set_ylabel('Runtime (seconds)', fontweight='bold')
    ax.set_title('Execution Time', fontweight='bold')
    ax.set_ylim(0, max(times) * 1.2)
    
    for bar, t in zip(bars, times):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{t:.3f}s', ha='center', va='bottom', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('/tmp/quantum_performance.png', dpi=150, bbox_inches='tight')
    print("  ✓ Saved: /tmp/quantum_performance.png")
    
    plt.close('all')


def demo_problem_scaling():
    """Show quantum advantage scaling with problem size."""
    
    print("\n" + "="*70)
    print("PROBLEM SCALING ANALYSIS")
    print("="*70 + "\n")
    
    problem_sizes = [8, 12, 15]
    results_by_size = {}
    
    for n_nodes in problem_sizes:
        print(f"Problem size: {n_nodes} nodes")
        
        graph = InfrastructureGraph(seed=42)
        graph.build_scale_free_network(n_nodes=n_nodes)
        
        test_failures = list(range(min(3, n_nodes)))
        budget = min(3, n_nodes // 2)
        
        comparison = QuantumClassicalComparison(graph, budget, test_failures)
        
        start = time.time()
        greedy_nodes = comparison.run_greedy()
        greedy_time = time.time() - start
        
        start = time.time()
        qaoa_nodes = comparison.run_qaoa()
        qaoa_time = time.time() - start
        
        formulator = comparison.formulator
        greedy_quality = formulator.evaluate_solution_quality(greedy_nodes)
        qaoa_quality = formulator.evaluate_solution_quality(qaoa_nodes)
        
        results_by_size[n_nodes] = {
            'greedy_time': greedy_time,
            'qaoa_time': qaoa_time,
            'greedy_impact': greedy_quality['avg_impact'],
            'qaoa_impact': qaoa_quality['avg_impact']
        }
        
        improvement = (greedy_quality['avg_impact'] - qaoa_quality['avg_impact']) / greedy_quality['avg_impact'] * 100 if greedy_quality['avg_impact'] > 0 else 0
        
        print(f"  Greedy impact: {greedy_quality['avg_impact']:.4f} ({greedy_time:.3f}s)")
        print(f"  QAOA impact:   {qaoa_quality['avg_impact']:.4f} ({qaoa_time:.3f}s)")
        print(f"  Improvement:   {improvement:+.1f}%\n")
    
    return results_by_size


if __name__ == '__main__':
    # Run main demo
    results = demo_quantum_vs_classical()
    
    # Create visualizations
    visualize_solutions(results)
    
    # Scaling analysis
    scaling_results = demo_problem_scaling()
    
    print("\n" + "="*70)
    print("✓ Demo complete!")
    print("="*70)
