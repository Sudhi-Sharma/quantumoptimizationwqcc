"""
Visualization utilities for infrastructure networks and cascade simulation
"""

import matplotlib.pyplot as plt
import networkx as nx
from typing import List, Dict, Optional, Tuple
import numpy as np
from graph import InfrastructureGraph
from cascade import CascadeSimulator


def visualize_network(graph: InfrastructureGraph, title: str = "Infrastructure Network",
                     figsize: Tuple[int, int] = (14, 10),
                     show_labels: bool = True,
                     highlight_nodes: List[int] = None) -> None:
    """
    Visualize the infrastructure network with node status.
    
    Args:
        graph: InfrastructureGraph to visualize
        title: Figure title
        figsize: Figure size
        show_labels: Whether to show node IDs
        highlight_nodes: List of nodes to highlight (e.g., protected nodes)
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    G = graph.G
    
    # Use spring layout for better visualization
    pos = nx.spring_layout(G, k=0.5, iterations=50, seed=42)
    
    # Separate nodes by status
    operational = []
    failed = []
    protected = []
    
    for node in G.nodes():
        if G.nodes[node]['failed']:
            failed.append(node)
        elif G.nodes[node]['protected']:
            protected.append(node)
        else:
            operational.append(node)
    
    # Draw edges
    nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.3, width=1.5, 
                          edge_color='gray', arrows=True, 
                          arrowsize=15, connectionstyle='arc3,rad=0.1')
    
    # Draw nodes by status
    node_sizes = [graph.G.nodes[n]['importance'] * 500 + 100 for n in G.nodes()]
    
    # Operational nodes (blue)
    if operational:
        nx.draw_networkx_nodes(G, pos, nodelist=operational, ax=ax,
                              node_color='lightblue', node_size=500,
                              edgecolors='black', linewidths=2, label='Operational')
    
    # Protected nodes (green)
    if protected:
        nx.draw_networkx_nodes(G, pos, nodelist=protected, ax=ax,
                              node_color='lightgreen', node_size=500,
                              edgecolors='darkgreen', linewidths=3, label='Protected')
    
    # Failed nodes (red)
    if failed:
        nx.draw_networkx_nodes(G, pos, nodelist=failed, ax=ax,
                              node_color='lightcoral', node_size=500,
                              edgecolors='darkred', linewidths=3, label='Failed')
    
    # Draw labels
    if show_labels:
        nx.draw_networkx_labels(G, pos, ax=ax, font_size=8)
    
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.legend(loc='upper left', fontsize=11)
    ax.axis('off')
    plt.tight_layout()
    return fig


def visualize_cascade_evolution(graph: InfrastructureGraph,
                               initial_failures: List[int],
                               title: str = "Cascade Evolution",
                               figsize: Tuple[int, int] = (18, 10)) -> None:
    """
    Visualize how cascade spreads over time.
    
    Shows network state at different cascade iterations.
    
    Args:
        graph: InfrastructureGraph
        initial_failures: Initial failed nodes
        title: Figure title
        figsize: Figure size
    """
    # Run cascade and collect states
    simulator = CascadeSimulator(graph)
    stats, cascade_sequence = simulator.simulate_cascade(initial_failures, verbose=False)
    
    # Group failures by iteration
    failures_by_iteration = {}
    for event in cascade_sequence:
        iteration = event['iteration']
        if iteration not in failures_by_iteration:
            failures_by_iteration[iteration] = []
        failures_by_iteration[iteration].append(event['failed_node'])
    
    print(f"Cascade simulation: {len(cascade_sequence)} failures in {max(failures_by_iteration.keys()) if failures_by_iteration else 0} iterations")
    
    # Show first 4 iterations
    iterations_to_show = sorted(failures_by_iteration.keys())[:4]
    n_plots = len(iterations_to_show) + 1  # +1 for final state
    
    fig, axes = plt.subplots(2, 2, figsize=figsize)
    axes = axes.flatten()
    
    G = graph.G
    pos = nx.spring_layout(G, k=0.5, iterations=50, seed=42)
    
    for plot_idx, iteration in enumerate(iterations_to_show[:4]):
        ax = axes[plot_idx]
        
        # Mark failed nodes up to this iteration
        failed_nodes = set()
        for iter_check in range(iteration + 1):
            if iter_check in failures_by_iteration:
                failed_nodes.update(failures_by_iteration[iter_check])
        
        operational = [n for n in G.nodes() if n not in failed_nodes]
        
        # Draw
        nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.2, width=1, 
                              edge_color='gray', arrows=False)
        
        if operational:
            nx.draw_networkx_nodes(G, pos, nodelist=operational, ax=ax,
                                  node_color='lightblue', node_size=300,
                                  edgecolors='black', linewidths=1)
        
        if failed_nodes:
            nx.draw_networkx_nodes(G, pos, nodelist=list(failed_nodes), ax=ax,
                                  node_color='lightcoral', node_size=300,
                                  edgecolors='darkred', linewidths=2)
        
        ax.set_title(f'Iteration {iteration}: {len(failed_nodes)} Failed', fontsize=11)
        ax.axis('off')
    
    # Hide extra subplots
    for idx in range(len(iterations_to_show), 4):
        axes[idx].axis('off')
    
    fig.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    return fig


def plot_optimization_convergence(optimizer_history: Dict) -> None:
    """
    Plot convergence of optimization algorithms.
    
    Args:
        optimizer_history: History dict from optimizer (e.g., results['history'])
    """
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    
    # Plot 1: Greedy
    if 'greedy' in optimizer_history:
        iterations = [h['iteration'] for h in optimizer_history['greedy']]
        scores = [h['score'] for h in optimizer_history['greedy']]
        axes[0].plot(iterations, scores, 'o-', linewidth=2, markersize=6)
        axes[0].set_title('Greedy Algorithm', fontweight='bold')
        axes[0].set_xlabel('Iteration')
        axes[0].set_ylabel('Best Score (Impact)')
        axes[0].grid(True, alpha=0.3)
    
    # Plot 2: Genetic Algorithm
    if 'genetic' in optimizer_history:
        generations = [h['generation'] for h in optimizer_history['genetic']]
        best_scores = [h['best_score'] for h in optimizer_history['genetic']]
        avg_scores = [h['avg_score'] for h in optimizer_history['genetic']]
        
        axes[1].plot(generations, best_scores, 'o-', label='Best', linewidth=2)
        axes[1].plot(generations, avg_scores, 's-', label='Average', linewidth=2, alpha=0.7)
        axes[1].set_title('Genetic Algorithm', fontweight='bold')
        axes[1].set_xlabel('Generation')
        axes[1].set_ylabel('Score (Impact)')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
    
    # Plot 3: Comparison
    titles = ['Greedy', 'Genetic', 'ILP']
    # This would need data from the comparison - left as example
    axes[2].text(0.5, 0.5, 'Comparison\n(to be populated)', 
                ha='center', va='center', fontsize=12)
    axes[2].axis('off')
    
    plt.tight_layout()
    return fig


def plot_network_statistics(graph: InfrastructureGraph) -> None:
    """
    Plot network statistics.
    
    Args:
        graph: InfrastructureGraph to analyze
    """
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # Plot 1: Capacity distribution
    capacities = [graph.G.nodes[n]['capacity'] for n in graph.G.nodes()]
    axes[0, 0].hist(capacities, bins=15, color='skyblue', edgecolor='black')
    axes[0, 0].set_title('Node Capacity Distribution', fontweight='bold')
    axes[0, 0].set_xlabel('Capacity')
    axes[0, 0].set_ylabel('Count')
    
    # Plot 2: Load distribution
    loads = [graph.G.nodes[n]['load'] for n in graph.G.nodes()]
    axes[0, 1].hist(loads, bins=15, color='lightgreen', edgecolor='black')
    axes[0, 1].set_title('Node Load Distribution', fontweight='bold')
    axes[0, 1].set_xlabel('Load')
    axes[0, 1].set_ylabel('Count')
    
    # Plot 3: Stress distribution
    stresses = [graph.get_node_stress(n) for n in graph.G.nodes()]
    axes[1, 0].hist(stresses, bins=15, color='salmon', edgecolor='black')
    axes[1, 0].set_title('Node Stress Distribution', fontweight='bold')
    axes[1, 0].set_xlabel('Stress (Load/Capacity)')
    axes[1, 0].set_ylabel('Count')
    
    # Plot 4: Importance distribution
    importance = [graph.G.nodes[n]['importance'] for n in graph.G.nodes()]
    axes[1, 1].hist(importance, bins=15, color='plum', edgecolor='black')
    axes[1, 1].set_title('Node Importance Distribution', fontweight='bold')
    axes[1, 1].set_xlabel('Importance (Centrality)')
    axes[1, 1].set_ylabel('Count')
    
    fig.suptitle('Network Statistics', fontsize=14, fontweight='bold')
    plt.tight_layout()
    return fig


def visualize_solution_comparison(graph: InfrastructureGraph,
                                 solutions: Dict[str, List[int]],
                                 failure_scenario: List[int],
                                 figsize: Tuple[int, int] = (18, 6)) -> None:
    """
    Compare different protection solutions visually.
    
    Args:
        graph: InfrastructureGraph
        solutions: Dict mapping method name -> list of protected nodes
        failure_scenario: Initial failure nodes to test
        figsize: Figure size
    """
    fig, axes = plt.subplots(1, len(solutions), figsize=figsize)
    if len(solutions) == 1:
        axes = [axes]
    
    G = graph.G
    pos = nx.spring_layout(G, k=0.5, iterations=50, seed=42)
    
    for ax_idx, (method, protected_nodes) in enumerate(solutions.items()):
        ax = axes[ax_idx]
        
        # Run cascade for this solution
        graph_copy = graph  # Already has protection info
        simulator = CascadeSimulator(graph_copy)
        stats, _ = simulator.simulate_cascade(failure_scenario, verbose=False)
        
        failed = [n for n in G.nodes() if G.nodes[n]['failed']]
        operational = [n for n in G.nodes() if not G.nodes[n]['failed']]
        
        # Draw
        nx.draw_networkx_edges(G, pos, ax=ax, alpha=0.2, width=1, 
                              edge_color='gray', arrows=False)
        
        if operational:
            nx.draw_networkx_nodes(G, pos, nodelist=operational, ax=ax,
                                  node_color='lightblue', node_size=300,
                                  edgecolors='black', linewidths=1)
        
        if protected_nodes:
            nx.draw_networkx_nodes(G, pos, nodelist=protected_nodes, ax=ax,
                                  node_color='lightgreen', node_size=300,
                                  edgecolors='darkgreen', linewidths=2)
        
        if failed:
            nx.draw_networkx_nodes(G, pos, nodelist=failed, ax=ax,
                                  node_color='lightcoral', node_size=300,
                                  edgecolors='darkred', linewidths=2)
        
        impact = len(failed) / len(G.nodes()) * 100
        ax.set_title(f'{method}\n{len(failed)} Failed ({impact:.1f}%)', fontweight='bold')
        ax.axis('off')
    
    fig.suptitle(f'Solution Comparison (Failure: {failure_scenario})', 
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    return fig
