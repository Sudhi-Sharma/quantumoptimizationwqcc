"""
QUBO Model: Convert cascade defense problem to Quadratic Unconstrained Binary Optimization

This module converts the classical optimization problem into a QUBO formulation
suitable for quantum solvers (QAOA, quantum annealing).

QUBO FORM:
    minimize: x^T Q x  (equivalently: Σ_i Q_ii x_i + Σ_i<j Q_ij x_i x_j)

Our QUBO includes:
    1. Objective: cascade impact minimization
    2. Constraints: converted to penalty terms
"""

import numpy as np
from typing import Tuple, Dict, List, Callable
from copy import deepcopy
import itertools

from graph import InfrastructureGraph
from cascade import CascadeSimulator


class QUBOFormulator:
    """
    Convert cascade defense optimization problem to QUBO form.
    
    PROBLEM (Classical):
        minimize:    E[Impact(S)]
        subject to:  |S| ≤ budget
                     S ⊆ nodes
    
    QUBO FORMULATION:
        minimize:    Σ_i c_i x_i + λ_budget(Σ_i x_i - budget)² + λ_obj Impact(x)
        
    Where:
        x_i ∈ {0,1}          = decision variables (protect node i?)
        c_i                   = linear cost coefficient
        λ_budget              = penalty for violating budget
        λ_obj                 = objective weight
        Impact(x)             = cascade impact score
    """
    
    def __init__(self, graph: InfrastructureGraph, budget: int,
                 test_failures: List[int] = None, penalty_scale: float = 100.0):
        """
        Args:
            graph: InfrastructureGraph instance
            budget: Number of nodes to protect
            test_failures: Failure scenarios to evaluate
            penalty_scale: Weight for constraint penalties (λ)
        """
        self.graph = graph
        self.budget = budget
        self.test_failures = test_failures or []
        self.penalty_scale = penalty_scale
        self.n_qubits = len(graph.G.nodes())
        
        # Precompute node importance scores as linear objectives
        self.importance_scores = self._compute_importance_scores()
        
        # Build QUBO matrix
        self.Q_matrix = None
        self.offset = 0.0
    
    def _compute_importance_scores(self) -> np.ndarray:
        """
        Compute linear cost for NOT protecting each node.
        Higher importance → higher cost if not protected.
        
        This incentivizes protecting important nodes.
        """
        scores = np.zeros(self.n_qubits)
        
        for node_id in self.graph.G.nodes():
            importance = self.graph.G.nodes[node_id]['importance']
            risk = self.graph.G.nodes[node_id]['risk']
            
            # Cost = -importance * risk (negative because we want to protect important nodes)
            # When x_i = 1 (protected), cost is reduced
            scores[node_id] = -(importance * risk)
        
        return scores
    
    def build_qubo_matrix(self, use_empirical_objective: bool = True) -> Tuple[np.ndarray, float]:
        """
        Build QUBO matrix Q for the optimization problem.
        
        Args:
            use_empirical_objective: If True, use precomputed cascades for objective
            
        Returns:
            (Q_matrix, offset) - QUBO matrix and constant offset
        """
        Q = np.zeros((self.n_qubits, self.n_qubits))
        
        # 1. LINEAR TERMS: Importance-based costs (diagonal)
        np.fill_diagonal(Q, self.importance_scores)
        
        # 2. BUDGET CONSTRAINT: (Σ_i x_i - budget)²
        #    Expand: (Σ_i x_i)² - 2*budget*Σ_i x_i + budget²
        #    
        #    In QUBO form:
        #    - Quadratic: Σ_i Σ_j (i≠j) x_i x_j  (coefficient = 2λ)
        #    - Linear: -2λ*budget for diagonal
        
        budget_penalty = self.penalty_scale
        
        # Off-diagonal terms (pairs): 2*λ for each pair
        for i in range(self.n_qubits):
            for j in range(i+1, self.n_qubits):
                Q[i, j] += 2 * budget_penalty
        
        # Linear terms: subtract 2*λ*budget
        for i in range(self.n_qubits):
            Q[i, i] += 2 * budget_penalty * self.budget
        
        # Constant offset from budget constraint
        offset = budget_penalty * (self.budget ** 2)
        
        # 3. OBJECTIVE TERM: Cascade impact
        if use_empirical_objective and self.test_failures:
            objective_penalty = self._compute_objective_penalty()
            Q = Q + objective_penalty
        
        self.Q_matrix = Q
        self.offset = offset
        
        return Q, offset
    
    def _compute_objective_penalty(self) -> np.ndarray:
        """
        Add objective function penalty based on empirical cascade simulations.
        
        For small n, we can enumerate solutions and directly add impact terms.
        For large n, we use approximations.
        """
        penalty = np.zeros((self.n_qubits, self.n_qubits))
        
        if self.n_qubits <= 20:  # Small enough for empirical assessment
            # Evaluate several random solutions to guide penalty matrix
            num_samples = min(50, 2 ** min(self.n_qubits, 15))
            
            for _ in range(num_samples):
                # Random solution
                solution = np.random.randint(0, 2, self.n_qubits)
                
                # Evaluate impact
                impact = self._evaluate_solution_impact(solution)
                
                # Add to penalty: encourage low-impact solutions
                # If impact is high, penalize this solution pattern
                for i in range(self.n_qubits):
                    penalty[i, i] -= impact * solution[i]  # Penalize protecting this node if impact is high
        
        return penalty * 0.1  # Scale down to balance with constraint
    
    def _evaluate_solution_impact(self, solution: np.ndarray) -> float:
        """
        Evaluate cascade impact for a given solution.
        
        Args:
            solution: Binary array where solution[i] = 1 means protect node i
        
        Returns:
            Average impact across test failure scenarios
        """
        if not self.test_failures or len(solution) == 0:
            return 0.0
        
        protected_nodes = [i for i in range(len(solution)) if solution[i] == 1]
        
        if len(protected_nodes) > self.budget:
            return float('inf')  # Infeasible
        
        impacts = []
        for failure_node in self.test_failures:
            graph_copy = deepcopy(self.graph)
            graph_copy.protect_nodes(protected_nodes)
            
            simulator = CascadeSimulator(graph_copy)
            _, _ = simulator.simulate_cascade([failure_node], verbose=False)
            impact = simulator.calculate_impact()
            impacts.append(impact)
        
        return np.mean(impacts) if impacts else 0.0
    
    def get_qubo(self) -> Tuple[np.ndarray, float]:
        """
        Get the QUBO matrix and offset.
        
        Returns:
            (Q, offset) - QUBO matrix and constant offset
        """
        if self.Q_matrix is None:
            self.build_qubo_matrix()
        
        return self.Q_matrix, self.offset
    
    def qubo_to_dict(self) -> Dict[Tuple[int, int], float]:
        """
        Convert QUBO matrix to dictionary format (for D-Wave).
        
        Returns:
            Dictionary mapping (i, j) tuples to Q values
        """
        Q, offset = self.get_qubo()
        
        qubo_dict = {}
        for i in range(self.n_qubits):
            for j in range(i, self.n_qubits):
                if Q[i, j] != 0:
                    qubo_dict[(i, j)] = Q[i, j]
        
        return qubo_dict
    
    def get_linear_offset(self) -> float:
        """Get the constant offset term."""
        if self.Q_matrix is None:
            self.build_qubo_matrix()
        return self.offset
    
    def decode_solution(self, binary_solution: np.ndarray) -> Tuple[List[int], float]:
        """
        Decode quantum solver output to node indices and score.
        
        Args:
            binary_solution: Binary array from quantum solver
        
        Returns:
            (protected_nodes, energy) - Selected nodes and QUBO energy
        """
        protected_nodes = [i for i in range(len(binary_solution)) 
                          if binary_solution[i] == 1]
        
        # Calculate energy
        Q, offset = self.get_qubo()
        energy = binary_solution @ Q @ binary_solution + offset
        
        return protected_nodes, float(energy)
    
    def evaluate_solution_quality(self, protected_nodes: List[int]) -> Dict:
        """
        Evaluate solution quality against cascade impact.
        
        Args:
            protected_nodes: List of protected node indices
        
        Returns:
            Dictionary with quality metrics
        """
        if len(protected_nodes) > self.budget:
            return {'valid': False, 'reason': 'Exceeds budget'}
        
        impacts = []
        for failure_node in self.test_failures:
            graph_copy = deepcopy(self.graph)
            graph_copy.protect_nodes(protected_nodes)
            
            simulator = CascadeSimulator(graph_copy)
            stats, _ = simulator.simulate_cascade([failure_node], verbose=False)
            impact = simulator.calculate_impact()
            impacts.append(impact)
        
        avg_impact = np.mean(impacts) if impacts else 0.0
        
        return {
            'valid': True,
            'protected_count': len(protected_nodes),
            'avg_impact': avg_impact,
            'max_impact': max(impacts) if impacts else 0.0,
            'min_impact': min(impacts) if impacts else 0.0,
            'scenarios_tested': len(impacts)
        }


class QUBOAnalyzer:
    """
    Analyze QUBO matrix properties.
    """
    
    def __init__(self, Q: np.ndarray):
        self.Q = Q
    
    def get_matrix_stats(self) -> Dict:
        """Get statistics about the QUBO matrix."""
        return {
            'shape': self.Q.shape,
            'sparsity': 1.0 - (np.count_nonzero(self.Q) / self.Q.size),
            'condition_number': np.linalg.cond(self.Q),
            'max_eigenvalue': np.max(np.linalg.eigvals(self.Q).real),
            'min_eigenvalue': np.min(np.linalg.eigvals(self.Q).real),
            'trace': np.trace(self.Q),
            'frobenius_norm': np.linalg.norm(self.Q)
        }
    
    def get_problem_hardness(self) -> str:
        """
        Estimate problem hardness for quantum solvers.
        
        Based on eigenvalue spectrum and matrix properties.
        """
        stats = self.get_matrix_stats()
        
        # Larger condition number → harder problem
        cond = stats['condition_number']
        
        if cond < 10:
            return "EASY"
        elif cond < 100:
            return "MODERATE"
        elif cond < 1000:
            return "HARD"
        else:
            return "VERY_HARD"
    
    def print_summary(self):
        """Print summary of QUBO matrix."""
        stats = self.get_matrix_stats()
        hardness = self.get_problem_hardness()
        
        print(f"QUBO Matrix Analysis")
        print(f"  Size: {stats['shape']}")
        print(f"  Sparsity: {stats['sparsity']:.2%}")
        print(f"  Condition number: {stats['condition_number']:.2e}")
        print(f"  Hardness: {hardness}")
        print(f"  Eigenvalue range: [{stats['min_eigenvalue']:.2f}, {stats['max_eigenvalue']:.2f}]")


def compare_qubo_formulations(graph: InfrastructureGraph, budget: int,
                             test_failures: List[int]) -> Dict:
    """
    Compare different QUBO penalty weights and formulations.
    
    Args:
        graph: Infrastructure graph
        budget: Protection budget
        test_failures: Test scenarios
    
    Returns:
        Dictionary comparing different QUBO configurations
    """
    results = {}
    
    for penalty_scale in [10, 50, 100, 500, 1000]:
        formulator = QUBOFormulator(graph, budget, test_failures, 
                                   penalty_scale=penalty_scale)
        Q, offset = formulator.build_qubo_matrix()
        
        analyzer = QUBOAnalyzer(Q)
        stats = analyzer.get_matrix_stats()
        hardness = analyzer.get_problem_hardness()
        
        results[penalty_scale] = {
            'stats': stats,
            'hardness': hardness,
            'condition_number': stats['condition_number']
        }
    
    return results
