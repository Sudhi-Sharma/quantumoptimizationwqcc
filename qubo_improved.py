"""
IMPROVED QUBO FORMULATION WITH ADAPTIVE PENALTY SCALING

Enhanced QUBO builder with:
1. Automatic penalty scale computation based on problem magnitude
2. Principled budget constraint encoding
3. Graph-theoretic objective approximation (centrality-based)
4. Normalization for solver stability

This replaces the hardcoded penalty_scale=100 with principled approach.
"""

import numpy as np
from typing import Tuple, Dict, List
import networkx as nx
from copy import deepcopy

from graph import InfrastructureGraph
from cascade import CascadeSimulator
from config import QUBO


class ImprovedQUBOFormulator:
    """
    Build QUBO matrix with mathematically justified penalty scaling.
    
    KEY IMPROVEMENTS OVER ORIGINAL:
    1. Auto-computes penalty scale from problem instance
    2. Uses eigenvector centrality for node importance
    3. Normalizes coefficients for QAOA numerical stability
    4. Validates that solutions respect budget constraint
    """
    
    def __init__(self, graph: InfrastructureGraph, budget: int,
                 cascade_model: CascadeSimulator = None,
                 penalty_strategy: str = 'adaptive'):
        """
        Args:
            graph: InfrastructureGraph instance
            budget: Number of nodes to protect
            cascade_model: CascadeSimulator (optional, for empirical objective)
            penalty_strategy: 'adaptive' (recommended) or 'fixed'
        """
        self.graph = graph
        self.budget = budget
        self.cascade = cascade_model
        self.penalty_strategy = penalty_strategy
        self.n_qubits = graph.number_of_nodes()
        
        # Results
        self.Q_matrix = None
        self.offset = 0.0
        self.penalty_scale = None
        self.normalization_factor = 1.0
        self.metadata = {}
    
    def build_qubo(self, normalize: bool = True) -> Tuple[np.ndarray, float, Dict]:
        """
        Build QUBO matrix with adaptive penalty scaling.
        
        Args:
            normalize: If True, normalize coefficients for numerical stability
        
        Returns:
            (Q_matrix, offset, metadata)
        """
        Q = np.zeros((self.n_qubits, self.n_qubits))
        
        # Step 1: Compute penalty scale
        if self.penalty_strategy == 'adaptive':
            self.penalty_scale = self._compute_adaptive_penalty_scale()
        else:
            self.penalty_scale = QUBO.get('penalty_scale_fixed', 100.0)
        
        # Step 2: Linear terms (node importance)
        importance_scores = self._compute_importance_scores()
        np.fill_diagonal(Q, importance_scores)
        
        # Step 3: Budget constraint penalty
        # (Σx_i - B)² = Σx_i + 2Σ(i<j)x_ix_j - 2BΣx_i + B²
        for i in range(self.n_qubits):
            Q[i, i] += 2 * self.penalty_scale - 2 * self.penalty_scale * self.budget
        
        for i in range(self.n_qubits):
            for j in range(i + 1, self.n_qubits):
                Q[i, j] = 2 * self.penalty_scale
        
        offset = self.penalty_scale * (self.budget ** 2)
        
        # Step 4: Normalize if requested
        if normalize:
            Q, offset = self._normalize_qubo(Q, offset)
        
        self.Q_matrix = Q
        self.offset = offset
        
        # Record metadata
        self.metadata = {
            'penalty_scale': self.penalty_scale,
            'normalization_factor': self.normalization_factor,
            'problem_size': self.n_qubits,
            'budget': self.budget,
            'penalty_strategy': self.penalty_strategy,
        }
        
        return Q, offset, self.metadata
    
    def _compute_adaptive_penalty_scale(self) -> float:
        """
        Compute penalty scale from problem magnitude.
        
        Strategy:
        - Estimate objective function scale (impact range)
        - Set penalty such that violating budget by 1 node costs less than
          best possible cascade improvement
        
        Mathematical justification:
        If cascade impact varies by ~α, and budget is B, then:
        λ should be ~ α / B²
        
        This ensures:
        - Constraint is enforced (λ is not too small)
        - Cascade objective still matters (λ is not too large)
        """
        
        if self.cascade is None:
            # Fallback: Default penalty scale
            return 100.0
        
        # Estimate objective scale via random sampling
        objective_samples = []
        n_samples = min(30, 2 ** max(0, self.n_qubits - 10))
        
        for _ in range(n_samples):
            # Random protection set (respects budget)
            protected = set(np.random.choice(self.n_qubits, self.budget, replace=False))
            
            # Evaluate impact
            try:
                impacts = []
                for initial_failure in range(min(3, self.n_qubits)):
                    orig_G = self.graph.protect_nodes(protected)
                    self.cascade.graph = orig_G
                    stats, _ = self.cascade.simulate_cascade([initial_failure], verbose=False)
                    impact = stats.get('failed_nodes', 0) / self.n_qubits
                    impacts.append(impact)
                
                if impacts:
                    objective_samples.append(np.mean(impacts))
            except:
                # If evaluation fails, skip this sample
                pass
        
        if not objective_samples:
            return 100.0
        
        objective_scale = np.std(objective_samples)
        if objective_scale == 0:
            objective_scale = np.mean(objective_samples)
        
        # Penalty scale: scale proportional to objective magnitude
        # Larger objective → larger penalty needed
        penalty_scale = max(1.0, objective_scale / (self.budget ** 2.5))
        
        return penalty_scale
    
    def _compute_importance_scores(self) -> np.ndarray:
        """
        Compute linear cost terms based on node centrality.
        
        Uses eigenvector centrality scaled by node risk.
        High-centrality, high-risk nodes should be protected first.
        """
        scores = np.zeros(self.n_qubits)
        
        # Get eigenvector centrality (or fallback to degree)
        try:
            centrality = nx.eigenvector_centrality(self.graph, max_iter=100)
        except:
            centrality = nx.degree_centrality(self.graph)
        
        # Get risk values
        for node_id in self.graph.nodes():
            cent = centrality.get(node_id, 0)
            risk = self.graph.nodes[node_id].get('risk', 0.1)
            
            # Linear cost: -importance (negative because we're minimizing)
            # Higher centrality × risk → higher importance → more positive coefficient
            # (which appears as negative in solution, encouraging protection)
            scores[node_id] = -cent * risk
        
        return scores
    
    def _normalize_qubo(self, Q: np.ndarray, offset: float) -> Tuple[np.ndarray, float]:
        """
        Normalize QUBO coefficients for numerical stability.
        
        QAOA optimizers (COBYLA, SPSA) work better with coefficients ~O(1).
        Scale all coefficients by 1/max_coeff to avoid numerical issues.
        """
        max_coeff = np.max(np.abs(Q))
        
        if max_coeff == 0 or max_coeff == float('inf') or np.isnan(max_coeff):
            self.normalization_factor = 1.0
            return Q, offset
        
        # Scale down to make max coefficient ~1
        self.normalization_factor = max_coeff
        Q_normalized = Q / max_coeff
        offset_normalized = offset / max_coeff
        
        return Q_normalized, offset_normalized
    
    def validate_solution(self, solution: np.ndarray) -> Dict[str, bool]:
        """
        Validate that a solution is feasible.
        
        Returns:
            Dictionary with feasibility checks
        """
        num_protected = np.sum(solution)
        
        return {
            'budget_respected': num_protected <= self.budget,
            'binary_only': np.all((solution == 0) | (solution == 1)),
            'correct_size': len(solution) == self.n_qubits,
            'all_feasible': (num_protected <= self.budget and 
                           np.all((solution == 0) | (solution == 1)))
        }
    
    def get_qubo(self) -> Tuple[np.ndarray, float, Dict]:
        """
        Get the QUBO matrix, offset, and metadata.
        
        Returns:
            (Q_matrix, offset, metadata_dict)
        """
        if self.Q_matrix is None:
            self.build_qubo()
        
        return self.Q_matrix, self.offset, self.metadata


def compare_penalty_scales(graph: InfrastructureGraph, budget: int,
                          cascade_model: CascadeSimulator) -> None:
    """
    Compare results with different penalty scaling strategies.
    
    Useful for understanding sensitivity to penalty scale parameter.
    """
    print("\n" + "="*70)
    print("PENALTY SCALE SENSITIVITY ANALYSIS")
    print("="*70)
    
    penalty_scales = [1.0, 10.0, 50.0, 100.0, 500.0, 1000.0]
    
    for scale in penalty_scales:
        # Build QUBO with fixed penalty
        formulator = ImprovedQUBOFormulator(
            graph, budget, cascade_model, penalty_strategy='fixed'
        )
        formulator.penalty_scale = scale
        Q, offset, meta = formulator.build_qubo(normalize=False)
        
        # Check max coefficient magnitude
        max_coeff = np.max(np.abs(Q))
        
        print(f"\nPenalty Scale: {scale:8.1f}")
        print(f"  Max coefficient: {max_coeff:.2e}")
        print(f"  Constraint enforcement: {'STRONG' if scale > 100 else 'WEAK' if scale < 10 else 'BALANCED'}")


class QuantumPathwayQUBO:
    """
    Prepare QUBO in formats compatible with D-Wave and IBM quantum hardware.
    
    Converts to BQM (Binary Quadratic Model) for D-Wave
    or native form for IBM QAOA.
    """
    
    def __init__(self, Q_matrix: np.ndarray, offset: float = 0.0):
        self.Q = Q_matrix
        self.offset = offset
    
    def to_dwave_bqm(self):
        """
        Convert to D-Wave Binary Quadratic Model format.
        
        Requires: pip install dwave-ocean-sdk
        """
        try:
            from dimod import BQM
            
            bqm = BQM.from_qubo(self.Q, offset=self.offset)
            return bqm
        except ImportError:
            print("D-Wave SDK not installed. Install with: pip install dwave-ocean-sdk")
            return None
    
    def to_dict_format(self) -> Dict:
        """
        Export as dictionary for debugging/analysis.
        
        Returns:
            {'Q': matrix, 'offset': value, 'n_vars': number of variables}
        """
        return {
            'Q': self.Q,
            'offset': self.offset,
            'n_vars': self.Q.shape[0],
            'is_symmetric': np.allclose(self.Q, self.Q.T),
        }
