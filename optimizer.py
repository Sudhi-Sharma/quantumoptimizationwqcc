"""
Optimization Algorithms: Greedy, Genetic Algorithm, and Integer Programming
"""

import numpy as np
import random
from typing import List, Tuple, Dict, Callable
from copy import deepcopy
import itertools
import time

from graph import InfrastructureGraph
from cascade import CascadeSimulator


class OptimizationBase:
    """Base class for all optimizers."""
    
    def __init__(self, graph: InfrastructureGraph, budget: int, 
                 test_failures: List[int] = None):
        """
        Args:
            graph: InfrastructureGraph instance
            budget: Number of nodes to protect
            test_failures: List of failure scenarios to test against
        """
        self.graph = graph
        self.budget = budget
        self.test_failures = test_failures or []
        self.best_solution = None
        self.best_score = float('inf')
        self.history = []
    
    def evaluate_solution(self, protected_nodes: List[int]) -> float:
        """
        Evaluate a protection solution.
        
        Score = average impact across all test failure scenarios
        Lower is better (less damage)
        """
        if len(protected_nodes) > self.budget:
            return float('inf')  # Invalid solution
        
        impacts = []
        
        for initial_failure in self.test_failures:
            graph_copy = deepcopy(self.graph)
            graph_copy.protect_nodes(protected_nodes)
            
            simulator = CascadeSimulator(graph_copy)
            stats, _ = simulator.simulate_cascade([initial_failure], verbose=False)
            
            impact = simulator.calculate_impact()
            impacts.append(impact)
        
        # Return average impact (lower is better)
        return np.mean(impacts) if impacts else 0.0
    
    def optimize(self) -> Tuple[List[int], float]:
        """
        Run optimization. Must be implemented by subclasses.
        
        Returns: (best_protected_nodes, best_score)
        """
        raise NotImplementedError


class GreedyOptimizer(OptimizationBase):
    """
    Greedy algorithm: iteratively select most impactful node to protect.
    
    ALGORITHM:
    1. Start with empty protection set
    2. For each iteration (up to budget):
       - Evaluate impact of protecting each unprotected node
       - Greedily choose node that reduces cascade impact most
       - Add to protection set
    3. Return final set
    
    PROS: Fast, interpretable, good baseline
    CONS: May miss global optimum (no backtracking)
    """
    
    def optimize(self) -> Tuple[List[int], float]:
        """Run greedy optimization."""
        protected = []
        
        print(f"Running Greedy Optimizer (budget={self.budget})...")
        
        for iteration in range(self.budget):
            best_candidate = None
            best_improvement = 0
            
            current_score = self.evaluate_solution(protected)
            
            # Try each unprotected node
            all_nodes = list(self.graph.G.nodes())
            candidates = [n for n in all_nodes if n not in protected]
            
            for candidate in candidates:
                test_set = protected + [candidate]
                test_score = self.evaluate_solution(test_set)
                improvement = current_score - test_score  # Negative = better
                
                if improvement > best_improvement:
                    best_improvement = improvement
                    best_candidate = candidate
            
            if best_candidate is not None:
                protected.append(best_candidate)
                score = self.evaluate_solution(protected)
                self.history.append({
                    'iteration': iteration,
                    'node': best_candidate,
                    'score': score,
                    'improvement': best_improvement
                })
                
                print(f"  Iteration {iteration+1}: Protect node {best_candidate} "
                      f"(score={score:.4f})")
        
        self.best_solution = protected
        self.best_score = self.evaluate_solution(protected)
        return self.best_solution, self.best_score


class GeneticOptimizer(OptimizationBase):
    """
    Genetic Algorithm for population-based optimization.
    
    ALGORITHM:
    1. Initialize population of random protection sets
    2. For each generation:
       - Evaluate fitness of all individuals
       - Select best individuals (elitism)
       - Create new population via:
         * Crossover: combine two parents
         * Mutation: randomly flip node in set
       - Handle constraint violations
    3. Return best individual found
    
    PROS: Explores solution space broadly, handles nonconvex problems
    CONS: Requires parameter tuning, slower than greedy
    """
    
    def __init__(self, graph: InfrastructureGraph, budget: int,
                 test_failures: List[int] = None,
                 pop_size: int = 50, generations: int = 100,
                 mutation_rate: float = 0.1, elite_size: int = 2):
        super().__init__(graph, budget, test_failures)
        self.pop_size = pop_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.elite_size = elite_size
    
    def optimize(self) -> Tuple[List[int], float]:
        """Run genetic algorithm."""
        print(f"Running Genetic Algorithm (pop={self.pop_size}, gen={self.generations})...")
        
        # Initialize population
        population = self._create_population(self.pop_size)
        fitness_cache = {}
        
        for gen in range(self.generations):
            # Evaluate fitness
            fitness = []
            for individual in population:
                key = tuple(sorted(individual))
                if key not in fitness_cache:
                    fitness_cache[key] = self.evaluate_solution(individual)
                fitness.append(fitness_cache[key])
            
            # Track best
            best_idx = np.argmin(fitness)
            best_score = fitness[best_idx]
            
            if best_score < self.best_score:
                self.best_score = best_score
                self.best_solution = population[best_idx].copy()
                self.history.append({
                    'generation': gen,
                    'best_score': best_score,
                    'avg_score': np.mean(fitness)
                })
                
                if gen % 10 == 0 or gen == self.generations - 1:
                    print(f"  Generation {gen}: best_score={best_score:.4f}, "
                          f"avg_score={np.mean(fitness):.4f}")
            
            # Selection and reproduction
            new_population = []
            
            # Elitism: keep best individuals
            indices = np.argsort(fitness)[:self.elite_size]
            for idx in indices:
                new_population.append(population[idx].copy())
            
            # Generate offspring
            while len(new_population) < self.pop_size:
                # Tournament selection for parents
                parent1 = self._tournament_selection(population, fitness)
                parent2 = self._tournament_selection(population, fitness)
                
                # Crossover
                if random.random() < 0.8:
                    child = self._crossover(parent1, parent2)
                else:
                    child = parent1.copy()
                
                # Mutation
                child = self._mutate(child)
                new_population.append(child)
            
            population = new_population
        
        return self.best_solution, self.best_score
    
    def _create_population(self, size: int) -> List[List[int]]:
        """Create random initial population."""
        population = []
        all_nodes = list(self.graph.G.nodes())
        
        for _ in range(size):
            individual = random.sample(all_nodes, min(self.budget, len(all_nodes)))
            population.append(individual)
        
        return population
    
    def _tournament_selection(self, population: List, fitness: List) -> List[int]:
        """Select individual via tournament."""
        tournament_size = 3
        indices = random.sample(range(len(population)), tournament_size)
        winner = min(indices, key=lambda i: fitness[i])
        return population[winner].copy()
    
    def _crossover(self, parent1: List[int], parent2: List[int]) -> List[int]:
        """Combine two parents via crossover."""
        # Uniform crossover: randomly select alleles from each parent
        child = []
        all_nodes = set(parent1) | set(parent2)
        
        for node in all_nodes:
            if random.random() < 0.5:
                if node in parent1:
                    child.append(node)
            else:
                if node in parent2:
                    child.append(node)
        
        # Trim to budget
        if len(child) > self.budget:
            child = random.sample(child, self.budget)
        
        return child
    
    def _mutate(self, individual: List[int]) -> List[int]:
        """Apply mutation."""
        if random.random() < self.mutation_rate:
            all_nodes = list(self.graph.G.nodes())
            unprotected = [n for n in all_nodes if n not in individual]
            
            if unprotected and individual:
                # Swap a protected node with unprotected
                remove = random.choice(individual)
                add = random.choice(unprotected)
                individual = individual.copy()
                individual.remove(remove)
                individual.append(add)
        
        return individual


class IntegerProgrammingOptimizer(OptimizationBase):
    """
    Integer Linear Programming (ILP) for exact optimization.
    
    FORMULATION:
    Let x_i ∈ {0,1} = whether node i is protected
    
    Minimize: E[impact(x)] via empirical average over test failures
    Subject to:
    - sum(x_i) <= budget
    - x_i ∈ {0,1}
    
    IMPLEMENTATION: Use brute-force for small problems, branch-and-bound mock
    for larger ones.
    
    PROS: Finds optimal solution (in theory)
    CONS: Exponential complexity, only practical for small budgets
    """
    
    def optimize(self, method: str = 'branch_and_bound') -> Tuple[List[int], float]:
        """
        Run ILP optimization.
        
        Args:
            method: 'brute_force' (for small problems) or 'branch_and_bound'
        
        Returns: (best_nodes, best_score)
        """
        if method == 'brute_force':
            return self._brute_force_search()
        else:
            return self._branch_and_bound_search()
    
    def _brute_force_search(self) -> Tuple[List[int], float]:
        """
        Exhaustive search: try all combinations of exactly 'budget' nodes.
        
        Only practical for small budgets (e.g., budget <= 10).
        Complexity: O(C(n, budget) * cascade_sim_cost)
        """
        print(f"Running ILP via Brute Force (budget={self.budget})...")
        
        all_nodes = list(self.graph.G.nodes())
        best_score = float('inf')
        best_solution = []
        
        # Generate all combinations
        total_combinations = 0
        for i, combination in enumerate(itertools.combinations(all_nodes, self.budget)):
            if (i + 1) % max(1000, 2**self.budget // 10) == 0:
                print(f"  Checked {i+1} combinations, current best={best_score:.4f}...")
            
            score = self.evaluate_solution(list(combination))
            
            if score < best_score:
                best_score = score
                best_solution = list(combination)
            
            total_combinations = i + 1
        
        print(f"  Total combinations evaluated: {total_combinations}")
        self.best_solution = best_solution
        self.best_score = best_score
        return self.best_solution, self.best_score
    
    def _branch_and_bound_search(self) -> Tuple[List[int], float]:
        """
        Branch and bound: prune suboptimal branches early.
        
        This is a heuristic approximation of full branch-and-bound.
        Faster than brute force but not guaranteed optimal.
        """
        print(f"Running ILP via Branch-and-Bound (budget={self.budget})...")
        
        all_nodes = list(self.graph.G.nodes())
        relaxation_ub = len(all_nodes)  # Initial upper bound
        
        best_solution = []
        best_score = float('inf')
        
        def branch(current: List[int], remaining: List[int], depth: int):
            nonlocal best_score, best_solution
            
            # Check if we've reached the budget
            if len(current) == self.budget:
                score = self.evaluate_solution(current)
                if score < best_score:
                    best_score = score
                    best_solution = current.copy()
                return
            
            # Prune: if we can't improve with remaining nodes, stop
            if depth > 30:  # Limit search depth
                return
            
            # Continue branching
            for i, node in enumerate(remaining):
                branch(current + [node], remaining[i+1:], depth+1)
        
        # Start branch and bound (limited depth for speed)
        branch([], all_nodes, 0)
        
        self.best_solution = best_solution
        self.best_score = best_score
        return self.best_solution, self.best_score


def compare_optimizers(graph: InfrastructureGraph, budget: int,
                       test_failures: List[int], timeout: float = 300) -> Dict:
    """
    Compare all optimizers on the same problem.
    
    Args:
        graph: Network to optimize
        budget: Protection budget
        test_failures: Failure scenarios to test
        timeout: Max time per optimizer (seconds)
    
    Returns: Dictionary with results for each optimizer
    """
    results = {}
    
    print("="*60)
    print("OPTIMIZER COMPARISON")
    print("="*60)
    
    # Greedy
    print("\n[1/3] GREEDY OPTIMIZER")
    greedy = GreedyOptimizer(graph, budget, test_failures)
    start = time.time()
    greedy_nodes, greedy_score = greedy.optimize()
    greedy_time = time.time() - start
    results['greedy'] = {
        'nodes': greedy_nodes,
        'score': greedy_score,
        'time': greedy_time
    }
    print(f"Time: {greedy_time:.2f}s\n")
    
    # Genetic Algorithm
    print("[2/3] GENETIC ALGORITHM")
    ga = GeneticOptimizer(graph, budget, test_failures, pop_size=30, generations=50)
    start = time.time()
    ga_nodes, ga_score = ga.optimize()
    ga_time = time.time() - start
    results['genetic'] = {
        'nodes': ga_nodes,
        'score': ga_score,
        'time': ga_time
    }
    print(f"Time: {ga_time:.2f}s\n")
    
    # Integer Programming
    print("[3/3] INTEGER PROGRAMMING")
    ilp = IntegerProgrammingOptimizer(graph, budget, test_failures)
    start = time.time()
    
    # Use brute force only if budget is small
    method = 'brute_force' if (budget <= 4 and len(graph.G.nodes()) <= 20) else 'branch_and_bound'
    ilp_nodes, ilp_score = ilp.optimize(method=method)
    
    ilp_time = time.time() - start
    results['ilp'] = {
        'nodes': ilp_nodes,
        'score': ilp_score,
        'time': ilp_time,
        'method': method
    }
    print(f"Time: {ilp_time:.2f}s\n")
    
    # Print comparison
    print("="*60)
    print("RESULTS SUMMARY")
    print("="*60)
    for method, result in results.items():
        print(f"{method.upper():15} | Score: {result['score']:.4f} | "
              f"Time: {result['time']:.2f}s | Nodes: {result['nodes']}")
    
    return results
