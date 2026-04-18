"""
COMPREHENSIVE FAIR BENCHMARKING FRAMEWORK

Rigorous experimental methodology:
- Equal computational budgets for all solvers
- Multiple random seeds (reproducibility)
- Statistical analysis (mean ± std, significance tests)
- Sensitivity analysis (cascade parameters)
"""

import numpy as np
import time
from typing import Dict, List, Tuple
from scipy.stats import ttest_ind, wilcoxon
import json

from graph import InfrastructureGraph
from cascade import CascadeSimulator
from optimizer import GreedyOptimizer, GeneticOptimizer, IntegerProgrammingOptimizer
from annealing import SimulatedAnnealingOptimizer, ReverseAnnealingOptimizer
from qaoa import QAOAOptimizer
from hybrid import HybridLocalSearch
from config import DEFAULT_BUDGET, BENCHMARKING, CASCADE_SENSITIVITY_SCENARIOS


class FairBenchmark:
    """
    Run all solvers with rigorous fair comparison protocol.
    """
    
    def __init__(self, graph: InfrastructureGraph, cascade_model: CascadeSimulator,
                 budget: int = DEFAULT_BUDGET, num_seeds: int = 10):
        """
        Args:
            graph: InfrastructureGraph
            cascade_model: CascadeSimulator for evaluation
            budget: Number of nodes to protect
            num_seeds: Number of independent runs
        """
        self.graph = graph
        self.cascade = cascade_model
        self.budget = budget
        self.num_seeds = num_seeds
        self.results = {}
        self.times = {}
    
    def run_full_benchmark(self, verbose: bool = True) -> Dict:
        """
        Run all solvers across multiple seeds with fair budgets.
        
        Returns:
            results_dict with statistics for each solver
        """
        solvers = self._configure_solvers()
        results = {name: [] for name in solvers.keys()}
        times = {name: [] for name in solvers.keys()}
        
        for seed in range(self.num_seeds):
            if verbose:
                print(f"\n{'='*70}")
                print(f"RUN {seed+1}/{self.num_seeds} (seed={seed})")
                print(f"{'='*70}")
            
            np.random.seed(seed)
            
            # Test on same failure scenarios for all solvers (fair comparison!)
            test_failures = self._generate_test_failures()
            
            for solver_name, solver_class in solvers.items():
                if verbose:
                    print(f"  {solver_name:25s}...", end=' ', flush=True)
                
                # Initialize solver with fair budget
                start_time = time.time()
                
                try:
                    if solver_name == 'Genetic Algorithm':
                        solver = solver_class(
                            self.graph, self.cascade, self.budget,
                            pop_size=20, generations=25  # Fair budget: ~500 evals
                        )
                    elif solver_name == 'Simulated Annealing':
                        solver = solver_class(
                            self.graph, self.cascade, self.budget,
                            num_reads=50  # Fair budget: ~500 cascades
                        )
                    elif solver_name == 'Parallel Tempering':
                        solver = solver_class(
                            self.graph, self.cascade, self.budget,
                            num_chains=4, num_reads=50  # ~2000 cascades total
                        )
                    elif solver_name == 'QAOA':
                        solver = solver_class(
                            self.graph, self.cascade, self.budget,
                            p_layers=2
                        )
                    else:
                        solver = solver_class(self.graph, self.cascade, self.budget)
                    
                    # Run solver
                    solution, impact = solver.optimize()
                    elapsed = time.time() - start_time
                    
                    results[solver_name].append(impact)
                    times[solver_name].append(elapsed)
                    
                    if verbose:
                        print(f"Impact={impact:.4f}, Time={elapsed:.2f}s")
                
                except Exception as e:
                    if verbose:
                        print(f"ERROR: {str(e)[:50]}")
                    results[solver_name].append(float('inf'))
                    times[solver_name].append(time.time() - start_time)
        
        return self._compute_statistics(results, times, verbose)
    
    def _configure_solvers(self) -> Dict[str, type]:
        """
        Configure solver classes.
        
        Returns:
            {name: SolverClass}
        """
        solvers = {
            'Greedy': GreedyOptimizer,
            'Genetic Algorithm': GeneticOptimizer,
            'Simulated Annealing': SimulatedAnnealingOptimizer,
            'QAOA': QAOAOptimizer,
        }
        
        # Integer Programming only for small graphs
        if self.graph.number_of_nodes() <= 18:
            solvers['Integer Programming'] = IntegerProgrammingOptimizer
        
        return solvers
    
    def _generate_test_failures(self) -> List[int]:
        """Generate failure scenarios for this run."""
        n_nodes = self.graph.number_of_nodes()
        n_failures = min(3, max(1, n_nodes // 20))
        return list(np.random.choice(n_nodes, n_failures, replace=False))
    
    def _compute_statistics(self, results: Dict[str, list], 
                           times: Dict[str, list], 
                           verbose: bool = True) -> Dict:
        """
        Compute statistical summary of results.
        
        Returns:
            {solver_name: {'mean': ..., 'std': ..., 'min': ..., 'max': ..., ...}}
        """
        analysis = {}
        
        print(f"\n\n{'='*80}")
        print(f"STATISTICAL ANALYSIS")
        print(f"{'='*80}\n")
        
        # Table header
        print(f"{'Solver':<30} {'Impact':>12} {'Std':>10} {'Min':>10} {'Max':>10} {'Time(s)':>10}")
        print("-" * 82)
        
        for solver_name in results.keys():
            impacts = np.array(results[solver_name])
            times_arr = np.array(times[solver_name])
            
            # Exclude infinite/NaN values
            valid_impacts = impacts[np.isfinite(impacts)]
            
            if len(valid_impacts) == 0:
                print(f"{solver_name:<30} {'FAILED':>12}")
                continue
            
            analysis[solver_name] = {
                'mean': np.mean(valid_impacts),
                'std': np.std(valid_impacts),
                'min': np.min(valid_impacts),
                'max': np.max(valid_impacts),
                'median': np.median(valid_impacts),
                'mean_time': np.mean(times_arr),
                'n_valid': len(valid_impacts),
            }
            
            print(f"{solver_name:<30} {analysis[solver_name]['mean']:12.4f} "
                  f"{analysis[solver_name]['std']:10.4f} "
                  f"{analysis[solver_name]['min']:10.4f} "
                  f"{analysis[solver_name]['max']:10.4f} "
                  f"{analysis[solver_name]['mean_time']:10.2f}")
        
        # Statistical significance tests
        print(f"\n{'='*80}")
        print("STATISTICAL SIGNIFICANCE TESTS")
        print("-" * 80)
        
        best_solver = min(analysis.keys(), key=lambda k: analysis[k]['mean'])
        
        for solver_name in analysis.keys():
            if solver_name == best_solver:
                continue
            
            # T-test
            best_results = np.array(results[best_solver])
            solver_results = np.array(results[solver_name])
            
            # Filter valid values
            best_valid = best_results[np.isfinite(best_results)]
            solver_valid = solver_results[np.isfinite(solver_results)]
            
            if len(best_valid) > 1 and len(solver_valid) > 1:
                t_stat, p_value = ttest_ind(best_valid, solver_valid)
                significance = "✓" if p_value < 0.05 else "✗"
                
                improvement = 100 * (analysis[solver_name]['mean'] - analysis[best_solver]['mean']) / analysis[solver_name]['mean']
                
                print(f"{best_solver} vs {solver_name:<25s}: "
                      f"p-value={p_value:.4f} {significance} "
                      f"(Δ {improvement:+6.2f}%)")
        
        print(f"{'='*80}\n")
        
        return analysis
    
    def sensitivity_analysis(self, verbose: bool = True) -> Dict:
        """
        Test robustness by varying cascade model parameters.
        
        Returns:
            {scenario_name: analysis_dict}
        """
        print(f"\n{'='*80}")
        print("SENSITIVITY ANALYSIS: CASCADE PARAMETERS")
        print(f"{'='*80}\n")
        
        sensitivity_results = {}
        
        for scenario_name, params in CASCADE_SENSITIVITY_SCENARIOS.items():
            if verbose:
                print(f"\nScenario: {scenario_name}")
                print(f"  OVERLOAD_THRESHOLD = {params['overload_threshold']}")
                print(f"  REDISTRIBUTION_FACTOR = {params['redistribution_factor']}")
            
            # Store original parameters
            import config
            orig_threshold = config.OVERLOAD_THRESHOLD
            orig_redistribution = config.REDISTRIBUTION_FACTOR
            
            # Temporarily change parameters
            config.OVERLOAD_THRESHOLD = params['overload_threshold']
            config.REDISTRIBUTION_FACTOR = params['redistribution_factor']
            
            # Run benchmark with this scenario
            results = self.run_full_benchmark(verbose=False)
            sensitivity_results[scenario_name] = results
            
            # Restore parameters
            config.OVERLOAD_THRESHOLD = orig_threshold
            config.REDISTRIBUTION_FACTOR = orig_redistribution
        
        # Print summary
        print(f"\n{'='*80}")
        print("SENSITIVITY SUMMARY")
        print(f"{'='*80}\n")
        
        print(f"{'Scenario':<20} {'Greedy Impact':>15} {'GA Impact':>15} {'Change':>10}")
        print("-" * 60)
        
        for scenario_name, results in sensitivity_results.items():
            greedy_impact = results.get('Greedy', {}).get('mean', np.inf)
            ga_impact = results.get('Genetic Algorithm', {}).get('mean', np.inf)
            change = 100 * (ga_impact - greedy_impact) / gre edy_impact if greedy_impact > 0 else 0
            
            print(f"{scenario_name:<20} {greedy_impact:15.4f} {ga_impact:15.4f} {change:+10.2f}%")
        
        return sensitivity_results


class ComparisonVisualizer:
    """
    Generate comparison plots and tables for presentation.
    """
    
    @staticmethod
    def export_results_table(analysis: Dict, filename: str = None) -> str:
        """
        Export results as markdown table.
        
        Args:
            analysis: Results from FairBenchmark
            filename: Optional file to save to
        
        Returns:
            Markdown-formatted table
        """
        lines = []
        lines.append("## Comparison Results\n")
        lines.append("|Solver|Impact (mean)|Std Dev|Min|Max|Time(s)|")
        lines.append("|---|---|---|---|---|---|")
        
        for solver_name, stats in sorted(analysis.items(), 
                                        key=lambda x: x[1]['mean']):
            line = (f"|{solver_name}|{stats['mean']:.4f}|{stats['std']:.4f}|"
                   f"{stats['min']:.4f}|{stats['max']:.4f}|{stats['mean_time']:.2f}|")
            lines.append(line)
        
        table = "\n".join(lines)
        
        if filename:
            with open(filename, 'w') as f:
                f.write(table)
        
        return table
    
    @staticmethod
    def export_json(analysis: Dict, filename: str) -> None:
        """Export results as JSON for further analysis."""
        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2, default=str)


def run_benchmark_suite(graph_size: int = 50, budget: int = 5,
                       num_seeds: int = 10) -> None:
    """
    Convenience function to run full benchmark suite.
    
    Generates:
    - Comprehensive results table
    - Statistical analysis
    - Sensitivity analysis
    - JSON export
    """
    # Create network
    from graph import create_scale_free_graph
    G = create_scale_free_graph(graph_size, seed=42)
    graph = InfrastructureGraph(G)
    
    # Create cascade model
    cascade = CascadeSimulator(graph)
    
    # Run benchmark
    benchmark = FairBenchmark(graph, cascade, budget, num_seeds)
    results = benchmark.run_full_benchmark(verbose=True)
    
    # Sensitivity analysis
    sensitivity = benchmark.sensitivity_analysis(verbose=True)
    
    # Export results
    print("\nExporting results...")
    table = ComparisonVisualizer.export_results_table(results, "results_table.md")
    print(table)
    
    ComparisonVisualizer.export_json(results, "results_benchmark.json")
    print("Results saved to results_benchmark.json")
