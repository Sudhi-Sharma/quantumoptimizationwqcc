"""
Quantum Annealing Solver: D-Wave Interface for QUBO Problems

Quantum annealing evolves system from known ground state to solution state
by slowly changing the Hamiltonian from mixer to problem Hamiltonian.

H(t) = (1 - s(t)) * H_mixer + s(t) * H_problem

where s(t) goes from 0 to 1 (adiabatic evolution)
"""

import numpy as np
from typing import Tuple, List, Dict, Optional
import warnings

from graph import InfrastructureGraph
from qubo import QUBOFormulator


class QuantumAnnealingSolver:
    """
    Quantum annealing solver for QUBO problems (D-Wave interface).
    
    Falls back to classical simulated annealing if D-Wave unavailable.
    """
    
    def __init__(self, qubo_formulator: QUBOFormulator,
                 use_dwave: bool = False, token: Optional[str] = None):
        """
        Args:
            qubo_formulator: QUBOFormulator instance
            use_dwave: Whether to use actual D-Wave hardware
            token: D-Wave API token (if use_dwave=True)
        """
        self.formulator = qubo_formulator
        self.use_dwave = use_dwave
        self.n_qubits = qubo_formulator.n_qubits
        
        # Try to import D-Wave SDK
        self.dwave_available = False
        if use_dwave:
            try:
                import dwave.system
                from dimod import BinaryQuadraticModel
                self.BinaryQuadraticModel = BinaryQuadraticModel
                self.dwave_available = True
            except ImportError:
                warnings.warn("D-Wave SDK not installed. Using simulated annealing.")
        
        self.best_solution = None
        self.best_energy = float('inf')
        self.annealing_history = []
    
    def solve_with_dwave(self, num_reads: int = 5000,
                        num_spin_reversal_transforms: int = 1,
                        annealing_time: int = 20) -> Tuple[List[int], float]:
        """
        Solve using actual D-Wave quantum annealer.
        
        Args:
            num_reads: Number of solution attempts
            num_spin_reversal_transforms: Spin reversal symmetry transforms
            annealing_time: Annealing time in microseconds
        
        Returns:
            (protected_nodes, energy)
        """
        if not self.dwave_available:
            warnings.warn("D-Wave SDK not available. Falling back to simulated annealing.")
            return self.solve_simulated()
        
        try:
            from dwave.system import DWaveSampler, EmbeddingComposite
            from dimod import BinaryQuadraticModel
            
            # Get QUBO
            qubo_dict = self.formulator.qubo_to_dict()
            offset = self.formulator.get_linear_offset()
            
            # Create BQM
            bqm = BinaryQuadraticModel(qubo_dict, 'BINARY')
            
            # Connect to D-Wave (requires valid token)
            sampler = EmbeddingComposite(DWaveSampler(token=self.token))
            
            # Sample
            response = sampler.sample(
                bqm,
                num_reads=num_reads,
                num_spin_reversal_transforms=num_spin_reversal_transforms,
                annealing_time=annealing_time,
                return_timing=True
            )
            
            # Extract best solution
            best_sample = response.first.sample
            protected_nodes = [i for i, x in best_sample.items() if x == 1]
            energy = response.first.energy + offset
            
            self.best_solution = protected_nodes
            self.best_energy = energy
            
            return protected_nodes, energy
        
        except Exception as e:
            warnings.warn(f"Error with D-Wave: {e}. Falling back to simulated annealing.")
            return self.solve_simulated()
    
    def solve_simulated(self, num_reads: int = 100,
                       num_sweeps: int = 10000) -> Tuple[List[int], float]:
        """
        Solve using simulated annealing (classical approximation of quantum annealing).
        
        Temperature schedule: T(t) = T_0 * (1 - t/t_max)^β
        
        Args:
            num_reads: Number of independent runs
            num_sweeps: Sweeps per temperature
        
        Returns:
            (protected_nodes, energy)
        """
        Q, offset = self.formulator.get_qubo()
        
        best_solution = np.zeros(self.n_qubits, dtype=int)  # Initialize to zeros if no solution found
        best_energy = float('inf')
        
        for read in range(num_reads):
            # Random initial state
            state = np.random.randint(0, 2, self.n_qubits)
            
            # Simulated annealing
            energy_history, final_state = self._simulated_annealing_run(
                Q, state, num_sweeps
            )
            
            # Calculate energy
            energy = float(final_state @ Q @ final_state) + float(offset)
            
            if energy < best_energy:
                best_energy = energy
                best_solution = final_state.copy()
            
            if read == 0 or (read + 1) % max(1, num_reads // 5) == 0:
                print(f"    Read {read+1}/{num_reads}: best_energy={best_energy:.4f}")
        
        protected_nodes = [i for i in range(self.n_qubits) 
                          if best_solution[i] == 1]
        
        self.best_solution = protected_nodes
        self.best_energy = best_energy
        
        return protected_nodes, best_energy
    
    def _simulated_annealing_run(self, Q: np.ndarray, initial_state: np.ndarray,
                                 num_sweeps: int) -> Tuple[List[float], np.ndarray]:
        """
        Single run of simulated annealing.
        
        Args:
            Q: QUBO matrix
            initial_state: Initial binary state
            num_sweeps: Number of temperature sweeps
        
        Returns:
            (energy_history, final_state)
        """
        state = initial_state.copy()
        energy_history = []
        
        # Temperature schedule
        T_0 = 1.0
        T_min = 0.001
        
        for sweep in range(num_sweeps):
            # Temperature: cooling schedule
            t_fraction = sweep / num_sweeps
            T = T_0 * (1 - t_fraction) ** 1.5 + T_min
            
            # Do some flips
            for _ in range(self.n_qubits):
                # Random bit flip
                i = np.random.randint(0, self.n_qubits)
                old_state = state.copy()
                state[i] = 1 - state[i]
                
                # Calculate energy change
                dE = self._energy_change(Q, old_state, state, i)
                
                # Metropolis criterion
                if dE < 0 or np.random.random() < np.exp(-dE / (T + 1e-10)):
                    pass  # Accept move
                else:
                    state = old_state  # Reject move
            
            # Record energy
            energy = state @ Q @ state
            energy_history.append(energy)
        
        return energy_history, state
    
    def _energy_change(self, Q: np.ndarray, old_state: np.ndarray,
                      new_state: np.ndarray, flipped_index: int) -> float:
        """
        Calculate energy change from flip.
        
        More efficient than full recalculation.
        """
        # Old energy contribution of flipped bit
        old_contribution = 0.0
        for j in range(len(Q)):
            old_contribution += Q[flipped_index, j] * old_state[j]
            if flipped_index != j:
                old_contribution += Q[j, flipped_index] * old_state[j]
        
        # New energy contribution after flip
        new_contribution = 0.0
        for j in range(len(Q)):
            new_contribution += Q[flipped_index, j] * new_state[j]
            if flipped_index != j:
                new_contribution += Q[j, flipped_index] * new_state[j]
        
        return new_contribution - old_contribution
    
    def get_solution(self) -> Tuple[List[int], float]:
        """
        Get best solution found so far.
        
        Returns:
            (protected_nodes, energy)
        """
        if self.best_solution is None:
            warnings.warn("Solver not yet run. Call solve_simulated() or solve_with_dwave() first.")
            return [], float('inf')
        
        return self.best_solution, self.best_energy


class ReverseAnnealingSolver:
    """
    Reverse annealing: reverse from problem to mixer, then anneal again.
    
    Can help escape local minima in quantum annealing.
    """
    
    def __init__(self, qubo_formulator: QUBOFormulator):
        self.formulator = qubo_formulator
        self.n_qubits = qubo_formulator.n_qubits
    
    def solve(self, num_iterations: int = 5,
             initial_solution: Optional[List[int]] = None) -> Tuple[List[int], float]:
        """
        Solve using reverse annealing strategy.
        
        Args:
            num_iterations: Number of reverse annealing cycles
            initial_solution: Starting solution (if None, random)
        
        Returns:
            (protected_nodes, energy)
        """
        Q, offset = self.formulator.get_qubo()
        budget = self.formulator.budget
        
        if initial_solution is None:
            # Start with greedy: protect most important unprotected nodes
            scores = self.formulator.importance_scores
            protected = list(np.argsort(scores)[-budget:])
        else:
            protected = initial_solution.copy()
        
        best_protected = protected.copy()
        best_energy = self._calculate_energy(Q, protected, offset)
        
        for iteration in range(num_iterations):
            # Reverse anneal: remove random protection
            candidate = protected.copy()
            if len(candidate) > budget // 2:
                idx_to_remove = np.random.randint(0, len(candidate))
                candidate = [c for i, c in enumerate(candidate) if i != idx_to_remove]
            
            # Forward anneal: add best unprotected nodes
            while len(candidate) < budget:
                unprotected = [i for i in range(self.n_qubits) if i not in candidate]
                scores = np.array([self.formulator.importance_scores[i] for i in unprotected])
                best_unprotected = unprotected[np.argmax(scores)]
                candidate.append(best_unprotected)
            
            # Evaluate
            energy = self._calculate_energy(Q, candidate, offset)
            
            if energy < best_energy:
                best_energy = energy
                best_protected = candidate.copy()
            
            protected = candidate
        
        return best_protected, best_energy
    
    def _calculate_energy(self, Q: np.ndarray, protected: List[int],
                         offset: float) -> float:
        """Calculate energy for given protection set."""
        state = np.zeros(self.n_qubits, dtype=int)
        for i in protected:
            if i < self.n_qubits:
                state[i] = 1
        
        return float(state @ Q @ state + offset)
