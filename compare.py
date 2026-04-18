"""
Quantum vs Classical Comparison

Benchmark quantum solvers (QAOA, annealing) against classical approaches
(greedy, genetic algorithm, ILP)
"""

import time
import numpy as np
from typing import Dict, List, Tuple
import warnings

from graph import InfrastructureGraph
from cascade import CascadeSimulator
from optimizer import GreedyOptimizer, GeneticOptimizer
from qubo import QUBOFormulator
from qaoa import QAOASolver, HybridQAOA
from annealing import QuantumAnnealingSolver, ReverseAnnealingSolver


class QuantumClassicalComparison:
    """
    Compare quantum and classical solvers on cascade defense problem.
    """
    
    def __init__(self, graph: InfrastructureGraph, budget: int,
                 test_failures: List[int] = None):
        """
        Args:
            graph: Infrastructure network
            budget: Protection budget
            test_failures: Test failure scenarios
        """
        self.graph = graph
        self.budget = budget
        self.test_failures = test_failures or []
        
        self.results = {}
        self.timings = {}
    
    def run_greedy(self) -> Tuple[List[int], float, float]:
        """Run greedy optimizer."""
        start = time.time()
        try:
            optimizer = GreedyOptimizer(self.graph, self.budget, self.test_failures)
            nodes, score = optimizer.optimize()
            elapsed = time.time() - start
            
            # Evaluate quality
            quality = self._evaluate_solution(nodes)
            
            return nodes, quality['avg_impact'], elapsed
        except Exception as e:
            warnings.warn(f"Greedy failed: {e}")
            return [], float('inf'), time.time() - start
    
    def run_genetic(self, pop_size: int = 30, generations: int = 30) -> Tuple[List[int], float, float]:
        """Run genetic algorithm."""
        start = time.time()
        try:
            optimizer = GeneticOptimizer(
                self.graph, self.budget, self.test_failures,
                pop_size=pop_size, generations=generations
            )
            nodes, score = optimizer.optimize()
            elapsed = time.time() - start
            
            quality = self._evaluate_solution(nodes)
            
            return nodes, quality['avg_impact'], elapsed
        except Exception as e:
            warnings.warn(f"Genetic failed: {e}")
            return [], float('inf'), time.time() - start
    
    def run_qaoa(self, p: int = 2, maxiter: int = 50) -> Tuple[List[int], float, float]:
        """Run QAOA."""
        start = time.time()
        try:
            formulator = QUBOFormulator(self.graph, self.budget, self.test_failures)
            qaoa = QAOASolver(formulator, p=p)
            
            # Optimize
            _, _ = qaoa.optimize(maxiter=maxiter, verbose=False)
            
            # Get solution
            nodes, _ = qaoa.get_solution()
            elapsed = time.time() - start
            
            quality = self._evaluate_solution(nodes)
            
            return nodes, quality['avg_impact'], elapsed
        except Exception as e:
            warnings.warn(f"QAOA failed: {e}")
            return [], float('inf'), time.time() - start
    
    def run_simulated_annealing(self, num_reads: int = 50) -> Tuple[List[int], float, float]:
        """Run simulated annealing."""
        start = time.time()
        try:
            formulator = QUBOFormulator(self.graph, self.budget, self.test_failures)
            annealer = QuantumAnnealingSolver(formulator, use_dwave=False)
            
            nodes, _ = annealer.solve_simulated(num_reads=num_reads)
            elapsed = time.time() - start
            
            quality = self._evaluate_solution(nodes)
            
            return nodes, quality['avg_impact'], elapsed
        except Exception as e:
            warnings.warn(f"Simulated annealing failed: {e}")
            return [], float('inf'), time.time() - start
    
    def run_reverse_annealing(self, num_iterations: int = 5) -> Tuple[List[int], float, float]:
        """Run reverse annealing."""
        start = time.time()
        try:
            formulator = QUBOFormulator(self.graph, self.budget, self.test_failures)
            annealer = ReverseAnnealingSolver(formulator)
            
            nodes, _ = annealer.solve(num_iterations=num_iterations)
            elapsed = time.time() - start
            
            quality = self._evaluate_solution(nodes)
            
            return nodes, quality['avg_impact'], elapsed
        except Exception as e:
            warnings.warn(f"Reverse annealing failed: {e}")
            return [], float('inf'), time.time() - start
    
    def _evaluate_solution(self, protected_nodes: List[int]) -> Dict:
        """Evaluate solution quality."""
        if len(protected_nodes) > self.budget:
            return {'valid': False, 'avg_impact': float('inf')}
        
        impacts = []
        for failure_node in self.test_failures:
            graph_copy = graph.__class__(seed=42)
            # Rebuild same graph
            graph_copy.G = self.graph.G.copy()
            for node in graph_copy.G.nodes():
                for key in self.graph.G.nodes[node]:
                    graph_copy.G.nodes[node][key] = self.graph.G.nodes[node][key]
            
            graph_copy.protect_nodes(protected_nodes)
            
            simulator = CascadeSimulator(graph_copy)
            _, _ = simulator.simulate_cascade([failure_node], verbose=False)
            impacts.append(simulator.calculate_impact())
        
        return {
            'valid': True,
            'avg_impact': np.mean(impacts) if impacts else 0.0,
            'protected_count': len(protected_nodes)
        }
    
    def compare_all(self, output_file: str = None) -> Dict:
        """
        Run all solvers and compare results.
        
        Returns:
            Dictionary with results for each solver
        """
        print("\n" + "="*70)
        print("QUANTUM vs CLASSICAL COMPARISON")
        print("="*70)
        print(f"Network: {len(self.graph.G.nodes())} nodes")
        print(f"Budget: {self.budget} nodes to protect")
        print(f"Test scenarios: {len(self.test_failures)}")
        print("="*70 + "\n")
        
        results = {}
        
        # Classical methods
        print("[1/6] Running Greedy...")
        nodes, impact, elapsed = self.run_greedy()
        results['Greedy'] = {
            'nodes': nodes,
            'impact': impact,
            'time': elapsed,
            'type': 'classical'
        }
        print(f"  Impact: {impact:.4f}, Time: {elapsed:.2f}s\n")
        
        print("[2/6] Running Genetic Algorithm...")
        nodes, impact, elapsed = self.run_genetic()
        results['Genetic'] = {
            'nodes': nodes,
            'impact': impact,
            'time': elapsed,
            'type': 'classical'
        }
        print(f"  Impact: {impact:.4f}, Time: {elapsed:.2f}s\n")
        
        # Quantum methods
        print("[3/6] Running QAOA (p=1)...")
        nodes, impact, elapsed = self.run_qaoa(p=1, maxiter=30)
        results['QAOA (p=1)'] = {
            'nodes': nodes,
            'impact': impact,
            'time': elapsed,
            'type': 'quantum'
        }
        print(f"  Impact: {impact:.4f}, Time: {elapsed:.2f}s\n")
        
        print("[4/6] Running Simulated Annealing...")
        nodes, impact, elapsed = self.run_simulated_annealing(num_reads=50)
        results['Simulated Annealing'] = {
            'nodes': nodes,
            'impact': impact,
            'time': elapsed,
            'type': 'quantum_inspired'
        }
        print(f"  Impact: {impact:.4f}, Time: {elapsed:.2f}s\n")
        
        print("[5/6] Running Reverse Annealing...")
        nodes, impact, elapsed = self.run_reverse_annealing(num_iterations=5)
        results['Reverse Annealing'] = {
            'nodes': nodes,
            'impact': impact,
            'time': elapsed,
            'type': 'quantum_inspired'
        }
        print(f"  Impact: {impact:.4f}, Time: {elapsed:.2f}s\n")
        
        print("[6/6] Running Hybrid QAOA...")
        start = time.time()
        try:
            formulator = QUBOFormulator(self.graph, self.budget, self.test_failures)
            hybrid = HybridQAOA(formulator, p=2)
            nodes, _ = hybrid.solve(maxiter=30)
            elapsed = time.time() - start
            
            quality = self._evaluate_solution(nodes)
            results['Hybrid QAOA'] = {
                'nodes': nodes,
                'impact': quality['avg_impact'],
                'time': elapsed,
                'type': 'hybrid'
            }
            print(f"  Impact: {quality['avg_impact']:.4f}, Time: {elapsed:.2f}s\n")
        except Exception as e:
            warnings.warn(f"Hybrid QAOA failed: {e}")
            results['Hybrid QAOA'] = {
                'nodes': [],
                'impact': float('inf'),
                'time': 0,
                'type': 'hybrid'
            }
        
        # Print comparison
        print("\n" + "="*70)
        print("RESULTS SUMMARY")
        print("="*70)
        print(f"{'Method':<20} {'Type':<15} {'Impact':<12} {'Time (s)':<12} {'Nodes'}")
        print("-"*70)
        
        for method, result in sorted(results.items(), key=lambda x: x[1]['impact']):
            impact_str = f"{result['impact']:.4f}" if result['impact'] != float('inf') else "FAILED"
            time_str = f"{result['time']:.2f}"
            nodes_str = str(result['nodes'][:3]) + ("..." if len(result['nodes']) > 3 else "")
            
            print(f"{method:<20} {result['type']:<15} {impact_str:<12} {time_str:<12} {nodes_str}")
        
        # Determine best
        best_method = min(results.items(), key=lambda x: x[1]['impact'])
        print("\n" + "-"*70)
        print(f"BEST: {best_method[0]} with impact {best_method[1]['impact']:.4f}")
        print("="*70)
        
        if output_file:
            self._save_results(results, output_file)
        
        return results
    
    def _save_results(self, results: Dict, filename: str):
        """Save results to file."""
        import json
        
        # Convert arrays to lists for JSON serialization
        json_results = {}
        for method, result in results.items():
            json_results[method] = {
                'nodes': result['nodes'],
                'impact': float(result['impact']),
                'time': float(result['time']),
                'type': result['type']
            }
        
        with open(filename, 'w') as f:
            json.dump(json_results, f, indent=2)
        
        print(f"\nResults saved to {filename}")
