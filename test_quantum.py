"""
Simple test to verify quantum modules work
"""

import sys

print("Testing quantum module imports and basic functionality...\n")

try:
    print("1. Testing graph.py import...")
    from graph import InfrastructureGraph
    print("   ✓ graph.py OK")
    
    graph = InfrastructureGraph(seed=42)
    graph.build_scale_free_network(n_nodes=8)
    stats = graph.get_network_stats()
    print(f"   ✓ Created {stats['total_nodes']}-node network")
    
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    sys.exit(1)

try:
    print("\n2. Testing cascade.py import...")
    from cascade import CascadeSimulator
    simulator = CascadeSimulator(graph)
    print("   ✓ cascade.py OK")
    
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    sys.exit(1)

try:
    print("\n3. Testing qubo.py import...")
    from qubo import QUBOFormulator, QUBOAnalyzer
    
    formulator = QUBOFormulator(graph, budget=2, test_failures=[0, 1], penalty_scale=100)
    Q, offset = formulator.build_qubo_matrix()
    print(f"   ✓ qubo.py OK (QUBO size: {Q.shape})")
    
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n4. Testing qaoa.py import...")
    from qaoa import QAOASolver
    print("   ✓ qaoa.py OK (Note: Qiskit may use mock if not installed)")
    
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    sys.exit(1)

try:
    print("\n5. Testing annealing.py import...")
    from annealing import QuantumAnnealingSolver, ReverseAnnealingSolver
    
    solver = QuantumAnnealingSolver(formulator)
    nodes, energy = solver.solve_simulated(num_reads=5)
    print(f"   ✓ annealing.py OK (Simulated annealing result: {nodes})")
    
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n6. Testing compare.py import...")
    from compare import QuantumClassicalComparison
    print("   ✓ compare.py OK")
    
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    sys.exit(1)

print("\n" + "="*70)
print("✓ ALL QUANTUM MODULES WORKING!")
print("="*70)
