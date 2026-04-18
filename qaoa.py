"""
QAOA Solver: Quantum Approximate Optimization Algorithm using Qiskit

QAOA is a hybrid quantum-classical algorithm:
1. Classical: parameterized circuit with angle parameters (γ, β)
2. Quantum: evaluate cost function on quantum computer
3. Classical: optimize parameters using classical optimizer
4. Repeat until convergence

For cascade defense: solves QUBO with quantum gates
"""

import numpy as np
from typing import Callable, Tuple, List, Optional
import warnings

from graph import InfrastructureGraph
from qubo import QUBOFormulator


class QAOASolver:
    """
    QAOA solver for QUBO problems using Qiskit.
    
    WORKFLOW:
    1. Initialize quantum circuit with superposition
    2. Apply problem Hamiltonian (cost function phase)
    3. Apply mixer Hamiltonian (parameterized unitary)
    4. Measure and evaluate cost
    5. Adjust parameters classically
    6. Repeat 4-5 until convergence
    """
    
    def __init__(self, qubo_formulator: QUBOFormulator, p: int = 2,
                 backend: str = 'simulator', use_ibm: bool = False):
        """
        Args:
            qubo_formulator: QUBOFormulator instance
            p: Number of QAOA layers
            backend: 'simulator' or 'ibm' (IBM quantum hardware)
            use_ibm: Whether to use real IBM quantum hardware
        """
        self.formulator = qubo_formulator
        self.p = p  # Number of layers
        self.n_qubits = qubo_formulator.n_qubits
        self.backend = backend
        self.use_ibm = use_ibm
        
        # Try to import Qiskit
        try:
            from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
            from qiskit_aer import AerSimulator
            self.QuantumCircuit = QuantumCircuit
            self.QuantumRegister = QuantumRegister
            self.ClassicalRegister = ClassicalRegister
            self.AerSimulator = AerSimulator
            self.qiskit_available = True
        except ImportError:
            warnings.warn("Qiskit not installed. QAOA solver will use mock implementation.")
            self.qiskit_available = False
        
        self.best_angles = None
        self.best_energy = float('inf')
        self.optimization_history = []
    
    def build_qaoa_circuit(self, gamma_angles: np.ndarray,
                          beta_angles: np.ndarray) -> object:
        """
        Build QAOA circuit with given parameters.
        
        Circuit structure:
        1. Initial superposition (H gates on all qubits)
        2. p repetitions of:
           a. Problem Hamiltonian: e^(-i*gamma*H_cost)
           b. Mixer Hamiltonian: e^(-i*beta*H_mixer)
           
        Args:
            gamma_angles: Cost parameters (length p)
            beta_angles: Mixer parameters (length p)
        
        Returns:
            QuantumCircuit object
        """
        if not self.qiskit_available:
            return self._build_mock_circuit(gamma_angles, beta_angles)
        
        try:
            # Create circuit
            qr = self.QuantumRegister(self.n_qubits, 'q')
            cr = self.ClassicalRegister(self.n_qubits, 'c')
            circuit = self.QuantumCircuit(qr, cr, name='QAOA')
            
            # Initial superposition
            for i in range(self.n_qubits):
                circuit.h(qr[i])
            
            Q, _ = self.formulator.get_qubo()
            
            # p layers of QAOA
            for layer in range(self.p):
                # Problem Hamiltonian: phase based on QUBO matrix
                gamma = gamma_angles[layer]
                
                # Diagonal terms
                for i in range(self.n_qubits):
                    coeff = Q[i, i] * gamma
                    circuit.rz(2 * coeff, qr[i])
                
                # Off-diagonal terms (two-qubit gates)
                for i in range(self.n_qubits):
                    for j in range(i+1, self.n_qubits):
                        if Q[i, j] != 0:
                            coeff = Q[i, j] * gamma
                            # ZZ interaction: e^(-i*coeff*Z_i*Z_j)
                            circuit.cx(qr[i], qr[j])
                            circuit.rz(2 * coeff, qr[j])
                            circuit.cx(qr[i], qr[j])
                
                # Mixer Hamiltonian: X rotation
                beta = beta_angles[layer]
                for i in range(self.n_qubits):
                    circuit.rx(2 * beta, qr[i])
            
            # Measurement
            for i in range(self.n_qubits):
                circuit.measure(qr[i], cr[i])
            
            return circuit
        
        except Exception as e:
            warnings.warn(f"Error building QAOA circuit: {e}")
            return None
    
    def _build_mock_circuit(self, gamma: np.ndarray, beta: np.ndarray):
        """Mock circuit for when Qiskit is unavailable."""
        return {
            'p': self.p,
            'n_qubits': self.n_qubits,
            'gamma': gamma,
            'beta': beta,
            'type': 'mock'
        }
    
    def evaluate_circuit(self, gamma_angles: np.ndarray,
                        beta_angles: np.ndarray,
                        num_shots: int = 1024) -> Tuple[float, np.ndarray]:
        """
        Evaluate QAOA circuit and return statistics.
        
        Args:
            gamma_angles: Cost parameters
            beta_angles: Mixer parameters
            num_shots: Number of measurement shots
        
        Returns:
            (avg_cost, best_bitstring)
        """
        if not self.qiskit_available:
            return self._evaluate_mock_circuit(gamma_angles, beta_angles)
        
        try:
            circuit = self.build_qaoa_circuit(gamma_angles, beta_angles)
            
            if circuit is None:
                return float('inf'), np.zeros(self.n_qubits, dtype=int)
            
            # Simulate circuit
            from qiskit_aer import AerSimulator
            simulator = AerSimulator()
            
            # Execute
            from qiskit import transpile
            transpiled = transpile(circuit, simulator)
            result = simulator.run(transpiled, shots=num_shots).result()
            counts = result.get_counts()
            
            # Find best result
            Q, offset = self.formulator.get_qubo()
            best_cost = float('inf')
            best_bitstring = None
            
            total_cost = 0.0
            for bitstring_str, count in counts.items():
                # Convert bitstring
                bitstring = np.array([int(b) for b in bitstring_str[::-1]])
                
                # Calculate cost
                cost = bitstring @ Q @ bitstring + offset
                total_cost += cost * count
                
                if cost < best_cost:
                    best_cost = cost
                    best_bitstring = bitstring
            
            avg_cost = total_cost / num_shots
            
            return avg_cost, best_bitstring if best_bitstring is not None else np.zeros(self.n_qubits, dtype=int)
        
        except Exception as e:
            warnings.warn(f"Error evaluating circuit: {e}")
            return float('inf'), np.zeros(self.n_qubits, dtype=int)
    
    def _evaluate_mock_circuit(self, gamma: np.ndarray, beta: np.ndarray):
        """Mock evaluation when Qiskit unavailable."""
        # For testing: return random solution with cost
        Q, offset = self.formulator.get_qubo()
        bitstring = np.random.randint(0, 2, self.n_qubits)
        cost = bitstring @ Q @ bitstring + offset
        return cost, bitstring
    
    def objective_function(self, params: np.ndarray) -> float:
        """
        Objective function for classical optimizer.
        
        Args:
            params: Flattened parameter array [gamma_0, ..., gamma_p, beta_0, ..., beta_p]
        
        Returns:
            Average cost from QAOA circuit
        """
        gamma_angles = params[:self.p]
        beta_angles = params[self.p:2*self.p]
        
        avg_cost, _ = self.evaluate_circuit(gamma_angles, beta_angles)
        
        return avg_cost
    
    def optimize(self, maxiter: int = 100, verbose: bool = True) -> Tuple[np.ndarray, float]:
        """
        Optimize QAOA parameters using classical optimizer.
        
        Uses COBYLA (Constrained Optimization BY Linear Approximation)
        from scipy.optimize.
        
        Args:
            maxiter: Maximum iterations
            verbose: Print progress
        
        Returns:
            (best_params, best_cost)
        """
        try:
            from scipy.optimize import minimize
        except ImportError:
            warnings.warn("scipy not available, using random search")
            return self._random_search()
        
        # Initial parameters (random)
        initial_params = np.random.uniform(0, 2*np.pi, 2*self.p)
        
        if verbose:
            print(f"Optimizing QAOA with p={self.p} layers, {self.n_qubits} qubits")
        
        # Optimize using COBYLA
        result = minimize(
            self.objective_function,
            initial_params,
            method='COBYLA',
            options={'maxiter': maxiter, 'tol': 1e-5},
            callback=self._callback if verbose else None
        )
        
        self.best_angles = result.x
        self.best_energy = result.fun
        
        return self.best_angles, self.best_energy
    
    def _callback(self, xk):
        """Callback for optimizer."""
        cost = self.objective_function(xk)
        self.optimization_history.append(cost)
        if len(self.optimization_history) % 10 == 0:
            print(f"  Iteration {len(self.optimization_history)}: cost={cost:.4f}")
    
    def _random_search(self, n_trials: int = 100) -> Tuple[np.ndarray, float]:
        """Fallback: random search for parameters."""
        best_params = None
        best_cost = float('inf')
        
        for trial in range(n_trials):
            params = np.random.uniform(0, 2*np.pi, 2*self.p)
            cost = self.objective_function(params)
            
            if cost < best_cost:
                best_cost = cost
                best_params = params
        
        self.best_angles = best_params
        self.best_energy = best_cost
        
        return best_params, best_cost
    
    def get_solution(self) -> Tuple[List[int], float]:
        """
        Get best solution from optimized QAOA.
        
        Returns:
            (protected_nodes, cost)
        """
        if self.best_angles is None:
            warnings.warn("QAOA not yet optimized. Run optimize() first.")
            return [], float('inf')
        
        gamma_angles = self.best_angles[:self.p]
        beta_angles = self.best_angles[self.p:2*self.p]
        
        _, bitstring = self.evaluate_circuit(gamma_angles, beta_angles, num_shots=1024)
        protected_nodes, energy = self.formulator.decode_solution(bitstring)
        
        return protected_nodes, self.best_energy


class HybridQAOA:
    """
    Hybrid classical-quantum QAOA approach.
    
    Strategy:
    1. Use classical optimizer for initial solution
    2. Refine with QAOA
    3. Local search on quantum solution
    """
    
    def __init__(self, qubo_formulator: QUBOFormulator, p: int = 2):
        self.formulator = qubo_formulator
        self.qaoa = QAOASolver(qubo_formulator, p=p)
    
    def solve(self, maxiter: int = 100) -> Tuple[List[int], float]:
        """
        Solve using hybrid approach.
        
        Args:
            maxiter: Maximum iterations for QAOA
        
        Returns:
            (protected_nodes, cost)
        """
        # Run QAOA
        best_angles, best_cost = self.qaoa.optimize(maxiter=maxiter, verbose=True)
        
        # Get solution
        protected_nodes, energy = self.qaoa.get_solution()
        
        # Evaluate quality
        quality = self.formulator.evaluate_solution_quality(protected_nodes)
        
        return protected_nodes, energy
