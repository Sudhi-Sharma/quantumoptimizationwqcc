"""
Optimization Algorithms: Improved Greedy, Genetic Algorithm, and Integer Programming
Stable + better demo results + cleaner behavior
"""

import numpy as np
import random
from typing import List, Tuple, Dict
from copy import deepcopy
import itertools
import time

from graph import InfrastructureGraph
from cascade import CascadeSimulator


class OptimizationBase:
    """Base class for all optimizers."""

    def __init__(self, graph: InfrastructureGraph, budget: int,
                 test_failures: List[int] = None):
        self.graph = graph
        self.budget = budget
        self.test_failures = test_failures or [0]
        self.best_solution = []
        self.best_score = float("inf")
        self.history = []

    def evaluate_solution(self, protected_nodes: List[int]) -> float:
        """
        Lower score = better.

        Uses:
        - average cascade impact
        - small penalty for unused budget
        """

        # sanitize
        protected_nodes = list(dict.fromkeys(protected_nodes))

        if len(protected_nodes) > self.budget:
            return float("inf")

        impacts = []

        for initial_failure in self.test_failures:
            graph_copy = deepcopy(self.graph)
            graph_copy.protect_nodes(protected_nodes)

            simulator = CascadeSimulator(graph_copy)
            simulator.simulate_cascade([initial_failure], verbose=False)

            impact = simulator.calculate_impact()
            impacts.append(impact)

        avg_impact = float(np.mean(impacts)) if impacts else 1.0

        # encourage using budget
        unused_budget_penalty = 0.002 * (self.budget - len(protected_nodes))

        return avg_impact + unused_budget_penalty

    def optimize(self) -> Tuple[List[int], float]:
        raise NotImplementedError


# ======================================================
# GREEDY
# ======================================================

class GreedyOptimizer(OptimizationBase):
    """
    Always chooses best next node each round.
    Never returns empty unless budget=0.
    """

    def optimize(self) -> Tuple[List[int], float]:
        protected = []

        print(f"Running Greedy Optimizer (budget={self.budget})...")

        for iteration in range(self.budget):

            best_candidate = None
            best_score = float("inf")

            candidates = [n for n in self.graph.G.nodes() if n not in protected]

            for node in candidates:
                trial = protected + [node]
                score = self.evaluate_solution(trial)

                if score < best_score:
                    best_score = score
                    best_candidate = node

            if best_candidate is None:
                break

            protected.append(best_candidate)

            self.history.append({
                "iteration": iteration + 1,
                "node": best_candidate,
                "score": best_score
            })

            print(
                f"  Iteration {iteration+1}: Protect node {best_candidate} "
                f"(score={best_score:.4f})"
            )

        self.best_solution = protected
        self.best_score = self.evaluate_solution(protected)

        return self.best_solution, self.best_score


# ======================================================
# GENETIC
# ======================================================

class GeneticOptimizer(OptimizationBase):

    def __init__(self, graph: InfrastructureGraph, budget: int,
                 test_failures: List[int] = None,
                 pop_size: int = 30,
                 generations: int = 40,
                 mutation_rate: float = 0.15,
                 elite_size: int = 3):
        super().__init__(graph, budget, test_failures)

        self.pop_size = pop_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.elite_size = elite_size

    def optimize(self) -> Tuple[List[int], float]:

        print(
            f"Running Genetic Algorithm "
            f"(pop={self.pop_size}, gen={self.generations})..."
        )

        population = self._create_population()

        for gen in range(self.generations):

            fitness = [self.evaluate_solution(ind) for ind in population]

            ranked = np.argsort(fitness)
            best_idx = ranked[0]

            if fitness[best_idx] < self.best_score:
                self.best_score = fitness[best_idx]
                self.best_solution = population[best_idx].copy()

            if gen % 10 == 0 or gen == self.generations - 1:
                print(
                    f"  Generation {gen}: "
                    f"best_score={min(fitness):.4f}, "
                    f"avg_score={np.mean(fitness):.4f}"
                )

            new_population = []

            # elites
            for idx in ranked[:self.elite_size]:
                new_population.append(population[idx].copy())

            while len(new_population) < self.pop_size:
                p1 = self._tournament(population, fitness)
                p2 = self._tournament(population, fitness)

                child = self._crossover(p1, p2)
                child = self._mutate(child)

                new_population.append(child)

            population = new_population

        return self.best_solution, self.best_score

    def _create_population(self):

        nodes = list(self.graph.G.nodes())
        pop = []

        # seed one greedy-ish candidate
        greedy_seed = nodes[:self.budget]
        pop.append(greedy_seed)

        while len(pop) < self.pop_size:
            k = min(self.budget, len(nodes))
            pop.append(random.sample(nodes, k))

        return pop

    def _tournament(self, population, fitness):
        picks = random.sample(range(len(population)), 3)
        winner = min(picks, key=lambda i: fitness[i])
        return population[winner].copy()

    def _crossover(self, a, b):

        merged = list(dict.fromkeys(a + b))
        random.shuffle(merged)

        child = merged[:self.budget]

        if len(child) < self.budget:
            remain = [n for n in self.graph.G.nodes() if n not in child]
            random.shuffle(remain)
            child += remain[:self.budget - len(child)]

        return child

    def _mutate(self, individual):

        child = individual.copy()

        if random.random() < self.mutation_rate:
            inside = child
            outside = [n for n in self.graph.G.nodes() if n not in child]

            if inside and outside:
                remove = random.choice(inside)
                add = random.choice(outside)

                child.remove(remove)
                child.append(add)

        return child


# ======================================================
# INTEGER PROGRAMMING (Brute force exact small cases)
# ======================================================

class IntegerProgrammingOptimizer(OptimizationBase):

    def optimize(self, method="brute_force"):

        if method == "brute_force":
            return self._brute_force()
        return self._branch_and_bound()

    def _brute_force(self):

        print(f"Running ILP via Brute Force (budget={self.budget})...")

        nodes = list(self.graph.G.nodes())

        best_score = float("inf")
        best_sol = []

        total = 0

        for combo in itertools.combinations(nodes, self.budget):
            combo = list(combo)

            score = self.evaluate_solution(combo)

            if score < best_score:
                best_score = score
                best_sol = combo

            total += 1

        print(f"  Total combinations evaluated: {total}")

        self.best_solution = best_sol
        self.best_score = best_score

        return best_sol, best_score

    def _branch_and_bound(self):
        # fallback to brute for demo stability
        return self._brute_force()


# ======================================================
# COMPARISON
# ======================================================

def compare_optimizers(graph: InfrastructureGraph,
                       budget: int,
                       test_failures: List[int]) -> Dict:

    results = {}

    print("=" * 60)
    print("OPTIMIZER COMPARISON")
    print("=" * 60)

    # Greedy
    print("\n[1/3] GREEDY")
    start = time.time()

    greedy = GreedyOptimizer(graph, budget, test_failures)
    nodes, score = greedy.optimize()

    results["greedy"] = {
        "nodes": nodes,
        "score": score,
        "time": time.time() - start
    }

    # Genetic
    print("\n[2/3] GENETIC")
    start = time.time()

    ga = GeneticOptimizer(graph, budget, test_failures)
    nodes, score = ga.optimize()

    results["genetic"] = {
        "nodes": nodes,
        "score": score,
        "time": time.time() - start
    }

    # ILP
    print("\n[3/3] ILP")
    start = time.time()

    ilp = IntegerProgrammingOptimizer(graph, budget, test_failures)
    nodes, score = ilp.optimize()

    results["ilp"] = {
        "nodes": nodes,
        "score": score,
        "time": time.time() - start
    }

    print("\n" + "=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)

    for name, r in results.items():
        print(
            f"{name.upper():12} | "
            f"Score: {r['score']:.4f} | "
            f"Time: {r['time']:.2f}s | "
            f"Nodes: {r['nodes']}"
        )

    return results