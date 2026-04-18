"""
Cascade Failure Simulation: Models how failures spread through infrastructure
"""

import copy
import numpy as np
from typing import Tuple, List, Dict, Set
from graph import InfrastructureGraph
from config import (
    OVERLOAD_THRESHOLD, REDISTRIBUTION_FACTOR, MAX_CASCADE_ITERATIONS,
    FAILURE_DETECTION_THRESHOLD
)


class CascadeSimulator:
    """
    Simulates cascading failures through the infrastructure network.
    
    FAILURE MECHANISM:
    1. Initial failure: Random node or target node fails
    2. Load redistribution: Loads from failed node shift to neighbors
    3. Overload cascade: If redistribution causes stress > OVERLOAD_THRESHOLD,
       those nodes fail too
    4. Feedback loop: Repeat until cascade stops or network collapses
    
    LOAD REDISTRIBUTION MODEL:
    When node X fails:
    - Its load (demand) shifts to immediate neighbors
    - Each neighbor gets: load / (num_neighbors * REDISTRIBUTION_FACTOR)
    - If this causes neighbor's stress > overload_threshold, neighbor fails
    """
    
    def __init__(self, graph: InfrastructureGraph):
        self.original_graph = graph
        self.graph = copy.deepcopy(graph)
    
    def simulate_cascade(self, initial_failures: List[int] = None,
                        verbose: bool = False) -> Tuple[Dict, List]:
        """
        Run cascade simulation starting from initial failures.
        
        Args:
            initial_failures: List of node IDs to fail initially
            verbose: Print cascade steps
        
        Returns:
            (final_stats, cascade_sequence)
        """
        if initial_failures is None:
            initial_failures = []
        
        self.graph.reset()
        cascade_sequence = []
        
        # Mark initial failures
        for node in initial_failures:
            if node in self.graph.G.nodes():
                self.graph.G.nodes[node]['failed'] = True
                cascade_sequence.append({
                    'iteration': 0,
                    'failed_node': node,
                    'reason': 'initial_failure',
                    'stress': float('inf')
                })
        
        # Simulate cascade spread
        for iteration in range(MAX_CASCADE_ITERATIONS):
            failed_this_iteration = self._cascade_step(iteration, verbose)
            
            if not failed_this_iteration:
                # Cascade has stopped
                break
            
            cascade_sequence.extend(failed_this_iteration)
            
            # Check if network is critically damaged
            stats = self.graph.get_network_stats()
            if self._is_network_destroyed(stats):
                break
        
        final_stats = self.graph.get_network_stats()
        return final_stats, cascade_sequence
    
    def _cascade_step(self, iteration: int, verbose: bool = False) -> List:
        """
        Execute one step of cascade propagation.
        
        Returns: List of newly failed nodes in this iteration
        """
        failed_nodes = []
        nodes_to_check = self._get_failed_neighbors()
        
        for node in nodes_to_check:
            if self.graph.G.nodes[node]['failed']:
                continue  # Already failed
            
            # Calculate stress on this node
            stress = self._calculate_stress_with_redistribution(node)
            
            if stress > OVERLOAD_THRESHOLD:
                # Node fails due to overload
                self.graph.G.nodes[node]['failed'] = True
                failed_nodes.append({
                    'iteration': iteration + 1,
                    'failed_node': node,
                    'reason': 'overload_cascade',
                    'stress': stress
                })
                
                if verbose:
                    print(f"  Iteration {iteration+1}: Node {node} failed "
                          f"(stress={stress:.2f})")
        
        return failed_nodes
    
    def _get_failed_neighbors(self) -> Set[int]:
        """Get all nodes adjacent to failed nodes."""
        failed_nodes = {n for n in self.graph.G.nodes() 
                       if self.graph.G.nodes[n]['failed']}
        
        neighbors = set()
        for node in failed_nodes:
            # Predecessors: nodes that send load TO this node
            neighbors.update(self.graph.G.predecessors(node))
            # Successors: nodes that receive load FROM this node
            neighbors.update(self.graph.G.successors(node))
        
        return neighbors - failed_nodes  # Exclude already-failed nodes
    
    def _calculate_stress_with_redistribution(self, node: int) -> float:
        """
        Calculate node stress after load redistribution from failed neighbors.
        
        Stress = (base_load + redistributed_load) / capacity
        """
        base_load = self.graph.G.nodes[node]['load']
        capacity = self.graph.G.nodes[node]['capacity']
        
        # Incoming failed neighbors redistribute their load
        failed_predecessors = [p for p in self.graph.G.predecessors(node)
                              if self.graph.G.nodes[p]['failed']]
        
        redistributed_load = 0.0
        for failed_node in failed_predecessors:
            failed_load = self.graph.G.nodes[failed_node]['load']
            num_successors = self.graph.G.out_degree(failed_node)
            
            if num_successors > 0:
                # Load is split among successors with redistribution factor
                per_successor_load = (failed_load / num_successors) * REDISTRIBUTION_FACTOR
                redistributed_load += per_successor_load
        
        total_load = base_load + redistributed_load
        stress = total_load / capacity if capacity > 0 else float('inf')
        
        return stress
    
    def _is_network_destroyed(self, stats: Dict) -> bool:
        """Check if network has failed beyond recovery."""
        operational_ratio = stats['operational_nodes'] / stats['total_nodes']
        return operational_ratio < (1 - FAILURE_DETECTION_THRESHOLD)
    
    def calculate_impact(self) -> float:
        """
        Calculate overall cascade impact.
        
        Returns: Fraction of network capacity lost (0 to 1)
        """
        total_capacity = sum(self.graph.G.nodes[n]['capacity'] 
                            for n in self.graph.G.nodes())
        lost_capacity = sum(self.graph.G.nodes[n]['capacity']
                           for n in self.graph.G.nodes()
                           if self.graph.G.nodes[n]['failed'])
        
        return lost_capacity / total_capacity if total_capacity > 0 else 1.0
    
    def reset(self) -> None:
        """Reset graph to pre-cascade state."""
        self.graph = copy.deepcopy(self.original_graph)


class AdaptiveRedistributionSimulator(CascadeSimulator):
    """
    Extended simulator with intelligent load shedding.
    
    When cascade threatens, some loads can be shed (turned off) to save
    the rest of the network. More realistic for real infrastructure.
    """
    
    def _calculate_stress_with_redistribution(self, node: int,
                                             allow_shedding: bool = True) -> float:
        """
        Calculate stress with optional load shedding.
        
        If stress exceeds a soft threshold, some load is shed to prevent cascade.
        """
        stress = super()._calculate_stress_with_redistribution(node)
        
        if allow_shedding and stress > OVERLOAD_THRESHOLD * 0.8:
            # Shed non-critical load
            capacity = self.graph.G.nodes[node]['capacity']
            shedding_amount = (stress - OVERLOAD_THRESHOLD) * capacity * 0.3
            
            original_load = self.graph.G.nodes[node]['load']
            self.graph.G.nodes[node]['load'] = max(0, original_load - shedding_amount)
            
            stress = self._calculate_stress_with_redistribution(node, allow_shedding=False)
        
        return stress
