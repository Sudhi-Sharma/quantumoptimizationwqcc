"""
Graph Model: Infrastructure network representation using NetworkX
"""

import networkx as nx
import numpy as np
from typing import Dict, Tuple, List, Set
import random
from config import (
    MIN_CAPACITY, MAX_CAPACITY, MIN_RISK, MAX_RISK,
    DEFAULT_NUM_NODES, DEFAULT_NETWORK_DENSITY
)


class InfrastructureGraph:
    """
    Represents critical infrastructure as a directed graph where:
    - Nodes = infrastructure components (power substations, data centers, servers)
    - Edges = dependencies/flows between components
    
    Node attributes:
    - capacity: max load the node can handle
    - initial_load: baseline load on the node
    - risk: inherent failure probability
    - importance: criticality score based on centrality
    - protected: whether node is protected (hardened)
    
    Edge attributes:
    - flow: current flow on edge (load transfer)
    - capacity: max flow capacity
    """
    
    def __init__(self, seed: int = 42):
        self.G = nx.DiGraph()
        self.seed = seed
        np.random.seed(seed)
        random.seed(seed)
    
    def build_scale_free_network(self, n_nodes: int = DEFAULT_NUM_NODES) -> None:
        """
        Build a scale-free network using Barabási-Albert model.
        More realistic than random graphs for infrastructure.
        """
        # Barabási-Albert returns undirected graph, convert to directed
        base_graph = nx.barabasi_albert_graph(n_nodes, 3, seed=self.seed)
        self.G = base_graph.to_directed()
        self._initialize_node_attributes()
        self._initialize_edge_attributes()
    
    def build_random_network(self, n_nodes: int = DEFAULT_NUM_NODES, 
                           density: float = DEFAULT_NETWORK_DENSITY) -> None:
        """Build random graph with specified density."""
        p = density  # edge probability
        self.G = nx.erdos_renyi_graph(n_nodes, p, seed=self.seed, directed=True)
        self._initialize_node_attributes()
        self._initialize_edge_attributes()
    
    def build_power_grid_topology(self, n_nodes: int = DEFAULT_NUM_NODES) -> None:
        """
        Build a network resembling a power grid with:
        - Central hub nodes (substations)
        - Regional clusters
        - Long-distance transmission lines
        """
        self.G = nx.Graph()
        
        # Create three regional clusters
        cluster_size = n_nodes // 3
        for region in range(3):
            start = region * cluster_size
            nodes = list(range(start, start + cluster_size))
            
            # Create cluster as complete graph (high interconnection)
            cluster_graph = nx.complete_graph(len(nodes))
            for u, v in cluster_graph.edges():
                self.G.add_edge(nodes[u], nodes[v])
            
            # Add transmission lines to other clusters
            if region < 2:
                next_region_start = (region + 1) * cluster_size
                # Connect to a few nodes in next region
                for _ in range(2):
                    u = random.choice(nodes)
                    v = random.randint(next_region_start, next_region_start + cluster_size - 1)
                    self.G.add_edge(u, v)
                    self.G.add_edge(v, u)
        
        self.G = self.G.to_directed()
        self._initialize_node_attributes()
        self._initialize_edge_attributes()
    
    def _initialize_node_attributes(self) -> None:
        """Initialize capacity, load, and importance for each node."""
        for node in self.G.nodes():
            # Capacity: how much load a node can handle
            capacity = np.random.uniform(MIN_CAPACITY, MAX_CAPACITY)
            
            # Initial load: 60-80% of capacity for realism
            initial_load = capacity * np.random.uniform(0.6, 0.8)
            
            # Risk: inherent failure probability
            risk = np.random.uniform(MIN_RISK, MAX_RISK)
            
            self.G.nodes[node]['capacity'] = capacity
            self.G.nodes[node]['load'] = initial_load
            self.G.nodes[node]['initial_load'] = initial_load
            self.G.nodes[node]['risk'] = risk
            self.G.nodes[node]['protected'] = False
            self.G.nodes[node]['failed'] = False
        
        # Calculate importance based on centrality metrics
        self._update_importance()
    
    def _update_importance(self) -> None:
        """Update node importance based on network centrality."""
        # Betweenness centrality: how many paths go through this node
        bc = nx.betweenness_centrality(self.G)
        # In-degree centrality: how many nodes depend on this
        ic = nx.in_degree_centrality(self.G)
        
        for node in self.G.nodes():
            importance = 0.7 * bc[node] + 0.3 * ic[node]
            self.G.nodes[node]['importance'] = importance
    
    def _initialize_edge_attributes(self) -> None:
        """Initialize edge flow capacities."""
        for u, v in self.G.edges():
            source_capacity = self.G.nodes[u]['capacity']
            target_capacity = self.G.nodes[v]['capacity']
            
            # Edge capacity is min of endpoint capacities
            edge_capacity = min(source_capacity, target_capacity)
            self.G.edges[u, v]['capacity'] = edge_capacity
            self.G.edges[u, v]['flow'] = 0.0
    
    def protect_nodes(self, node_ids: List[int]) -> None:
        """Mark nodes as protected (hardened against failure)."""
        for node in node_ids:
            if node in self.G.nodes():
                self.G.nodes[node]['protected'] = True
    
    def get_neighbors_load(self, node: int) -> Dict[int, float]:
        """Get load from all neighbors of a node."""
        loads = {}
        for neighbor in self.G.successors(node):
            # Load from node to neighbor
            edge_flow = self.G.edges[node, neighbor].get('flow', 0.0)
            loads[neighbor] = edge_flow
        return loads
    
    def get_node_stress(self, node: int) -> float:
        """Calculate stress on node: load / capacity."""
        if node not in self.G.nodes():
            return float('inf')
        capacity = self.G.nodes[node]['capacity']
        load = self.G.nodes[node]['load']
        return load / capacity if capacity > 0 else float('inf')
    
    def get_network_stats(self) -> Dict:
        """Get overall network statistics."""
        nodes = list(self.G.nodes())
        total_capacity = sum(self.G.nodes[n]['capacity'] for n in nodes)
        total_load = sum(self.G.nodes[n]['load'] for n in nodes)
        avg_stress = total_load / total_capacity if total_capacity > 0 else 0
        
        failed_count = sum(1 for n in nodes if self.G.nodes[n]['failed'])
        protected_count = sum(1 for n in nodes if self.G.nodes[n]['protected'])
        
        return {
            'total_nodes': len(nodes),
            'total_capacity': total_capacity,
            'total_load': total_load,
            'avg_stress': avg_stress,
            'failed_nodes': failed_count,
            'protected_nodes': protected_count,
            'operational_nodes': len(nodes) - failed_count,
        }
    
    def reset(self) -> None:
        """Reset all nodes to operational state."""
        for node in self.G.nodes():
            self.G.nodes[node]['failed'] = False
            self.G.nodes[node]['load'] = self.G.nodes[node]['initial_load']
        for u, v in self.G.edges():
            self.G.edges[u, v]['flow'] = 0.0
