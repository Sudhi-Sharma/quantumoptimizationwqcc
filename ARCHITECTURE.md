"""
COMPLETE SYSTEM ARCHITECTURE & DESIGN DOCUMENTATION

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. EXECUTIVE SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PROJECT: Critical Infrastructure Cascade Defense Optimizer

OBJECTIVE: Determine which infrastructure nodes to protect (harden) under a
limited budget to minimize total system damage from cascading failures.

KEY INSIGHT: Cascading failures are nonlocal—failures at one node can trigger
avalanches of failures at distant nodes. Simple greedy strategies fail.
Optimization/machine learning approaches required.

USE CASES:
- Power grid protection
- Data center redundancy planning
- Hospital network resilience
- Internet backbone defense


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
2. SYSTEM ARCHITECTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

HIGH-LEVEL PIPELINE:

    ┌─────────────────────────────────────────────────────────────────┐
    │                        INPUT LAYER                               │
    │  • Network topology (nodes, edges, dependencies)                │
    │  • Node properties (capacity, load, risk)                       │
    │  • Protection budget                                            │
    └─────────────────────────────────────────────────────────────────┘
                                 ↓
    ┌─────────────────────────────────────────────────────────────────┐
    │                  GRAPH REPRESENTATION                            │
    │  • Directed NetworkX graph                                      │
    │  • Node attrs: capacity, load, risk, importance                 │
    │  • Edge attrs: flow capacity                                    │
    └─────────────────────────────────────────────────────────────────┘
                                 ↓
    ┌─────────────────────────────────────────────────────────────────┐
    │              CASCADE FAILURE SIMULATION                          │
    │  For each protection scenario:                                  │
    │  • Model failures spreading through network                     │
    │  • Calculate damage (% capacity lost)                           │
    │  • Identify bottlenecks                                         │
    └─────────────────────────────────────────────────────────────────┘
                                 ↓
    ┌─────────────────────────────────────────────────────────────────┐
    │                OPTIMIZATION ALGORITHMS                           │
    │  • Greedy (fast, O(n²) complexity)                              │
    │  • Genetic Algorithm (robust, handles nonconvexity)             │
    │  • Integer Programming (optimal for small n)                    │
    └─────────────────────────────────────────────────────────────────┘
                                 ↓
    ┌─────────────────────────────────────────────────────────────────┐
    │                    OUTPUT LAYER                                  │
    │  • Best protection set: [node_ids]                              │
    │  • Expected damage reduction: X%                                │
    │  • Visualization + metrics                                      │
    └─────────────────────────────────────────────────────────────────┘


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3. COMPONENT DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3.1 GRAPH MODEL (graph.py)
───────────────────────────────────────────────────────────────────────────────

Network Representation:
    G = DiGraph(nodes, edges, attributes)

NODE ATTRIBUTES:
    capacity        : float - max load node can handle [50, 200]
    load            : float - current load on node [initial_load]
    initial_load    : float - baseline load 60-80% of capacity
    risk            : float - inherent failure probability [0.05, 0.30]
    importance      : float - centrality score (betweenness + in-degree)
    protected       : bool  - whether node is hardened
    failed          : bool  - current failure status

EDGE ATTRIBUTES:
    capacity        : float - max flow this edge can carry
    flow            : float - current flow on edge

NETWORK TOPOLOGIES SUPPORTED:
    • Scale-free (Barabási-Albert): Power-law degree distribution
    • Random (Erdős-Rényi): Uniform density
    • Power grid: Central hub + regional clusters + transmission lines

KEY METHODS:
    build_scale_free_network()  : Create realistic infrastructure
    build_power_grid_topology() : Domain-specific topology
    protect_nodes(list)         : Harden specific nodes
    get_node_stress(node)       : load/capacity ratio
    get_network_stats()         : Aggregate metrics


3.2 CASCADE FAILURE SIMULATION (cascade.py)
───────────────────────────────────────────────────────────────────────────────

FAILURE MECHANISM (step-by-step):

    Step 1: INITIAL FAILURE
    ──────────────────────
    One or more nodes fail due to:
    • Attack/sabotage
    • Random hardware failure
    • Exceeding design parameters

    Step 2: LOAD REDISTRIBUTION
    ──────────────────────────
    When node X fails:
    • Its load L_X redistributes to predecessors (upstream nodes)
    • Each neighbor receives: L_X / (num_neighbors * factor)
    • factor = REDISTRIBUTION_FACTOR = 1.2 (congestion cost)

    Step 3: STRESS CALCULATION
    ──────────────────────────
    For each neighbor:
    stress = (base_load + redistributed_load) / capacity

    If stress > OVERLOAD_THRESHOLD (1.0), node fails!

    Step 4: FEEDBACK LOOP
    ────────────────────
    Repeat steps 1-3 until:
    • Cascade stops (no more failures)
    • Network collapses (>50% offline)
    • MAX_CASCADE_ITERATIONS reached

MATHEMATICAL FORMULATION:

    Let x_i(t) = 1 if node i failed by time t
              = 0 otherwise

    Cascade dynamics:
    stress_i(t) = [L_i + Σ_{j→i, x_j=1} L_j/(k_j·ρ)] / C_i

    Failure propagation:
    x_i(t+1) = 1 if (x_i(t) = 1 OR stress_i(t) > θ)

    Where:
    L_i       = load on node i
    C_i       = capacity of node i
    k_j       = out-degree of node j
    ρ         = redistribution factor
    θ         = overload threshold
    →         = edge direction


3.3 OPTIMIZATION ALGORITHMS
───────────────────────────────────────────────────────────────────────────────

OBJECTIVE FUNCTION:

    minimize E[Impact(S)]

    where:
    S           = set of protected nodes (|S| ≤ budget)
    Impact(S)   = avg damage across test failure scenarios
    E[·]        = empirical expectation over scenarios


ALGORITHM 1: GREEDY
─────────────────

Pseudocode:
    S ← ∅
    for i = 1 to budget:
        s* ← argmin_s∉S E[Impact(S ∪ {s})]
        S ← S ∪ {s*}
    return S

Complexity: O(budget · n² · cascade_cost)
Time: Fast (seconds for n≤50)
Quality: Good baseline, but myopic (no lookahead)

Tradeoff:
    ✓ Fast
    ✓ Interpretable (shows which nodes are critical)
    ✗ May miss global optimum


ALGORITHM 2: GENETIC ALGORITHM
───────────────────────────────

Pseudocode:
    population ← random_individuals(pop_size)
    for generation = 1 to max_gen:
        fitness ← evaluate_all(population)
        elite ← top_k(population, fitness, elite_size)
        offspring ← ∅
        while |offspring| < pop_size - elite_size:
            parent1, parent2 ← tournament_select(population, fitness)
            child ← crossover(parent1, parent2)
            child ← mutate(child, p_mutation)
            offspring ← offspring ∪ {child}
        population ← elite ∪ offspring
    return best_individual

Complexity: O(gen · pop_size · cascade_cost)
Time: Medium (seconds - minutes for n≤50)
Quality: Robust to nonconvexity, explores solution space broadly

Tradeoff:
    ✓ Handles nonconvex landscapes
    ✓ Population-based (multiple solutions)
    ✗ Parameter tuning required
    ✗ Slower than greedy


ALGORITHM 3: INTEGER LINEAR PROGRAMMING
──────────────────────────────────────────

Mathematical Formulation:

    Variables: x_i ∈ {0,1} for each node i

    Minimize: E[Impact(x)] via empirical average
    Subject to:
        Σ_i x_i ≤ budget
        x_i ∈ {0,1}

Implementation Approaches:

    a) BRUTE FORCE (exact, small problems)
       • Enumerate all C(n, budget) combinations
       • Evaluate each scenario
       • Complexity: O(C(n, budget) · cascade_cost)
       • Feasible for: n ≤ 30, budget ≤ 5

    b) BRANCH & BOUND (approximate, pruning)
       • Build search tree with pruning
       • Prune branches that can't beat incumbent
       • Complexity: Exponential worst-case, better average-case

Complexity: Exponential in worst case
Time: Seconds-minutes for small problems, hours+ for n>30
Quality: Optimal (within solved instances)

Tradeoff:
    ✓ Finds optimal solution
    ✗ Exponential scaling
    ✗ Only practical for budget ≤ 5


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
4. ALGORITHM COMPARISON
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

╔════════════╦═════════════╦═════════════╦═════════════╦════════════════╗
║ Metric     ║ Greedy      ║ Genetic     ║ ILP         ║ Recommendation ║
╠════════════╬═════════════╬═════════════╬═════════════╬════════════════╣
║ Speed      ║ ⭐⭐⭐⭐⭐  ║ ⭐⭐⭐     ║ ⭐⭐       ║ Greedy first  ║
║ Quality    ║ ⭐⭐⭐     ║ ⭐⭐⭐⭐   ║ ⭐⭐⭐⭐⭐  ║ ILP if n≤10  ║
║ Robustness ║ ⭐⭐⭐     ║ ⭐⭐⭐⭐   ║ ⭐⭐⭐     ║ GA for large ║
║ Tuning     ║ None        ║ Many        ║ Few         ║ Greedy easiest║
║ Parallelizable │ Yes      ║ Yes        ║ Partial     ║ GA/Greedy ✓  ║
╚════════════╩═════════════╩═════════════╩═════════════╩════════════════╝

RECOMMENDED WORKFLOW:
1. Start with Greedy → fast baseline
2. Run GA for better solution → if time permits
3. Run ILP if budget small (≤5) and n ≤ 20
4. Use best of the three


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
5. CODE FILES & STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

config.py
    └─ Configuration constants
    └─ Network parameters (capacity, risk ranges)
    └─ Cascade parameters (overload threshold, max iterations)
    └─ Algorithm hyperparameters

graph.py (InfrastructureGraph class)
    └─ Network representation & building
    └─ build_scale_free_network()
    └─ build_power_grid_topology()
    └─ protect_nodes(), get_node_stress()
    └─ get_network_stats()

cascade.py (CascadeSimulator class)
    └─ Failure propagation simulation
    └─ simulate_cascade(initial_failures)
    └─ _cascade_step(iteration)
    └─ calculate_impact()
    └─ AdaptiveRedistributionSimulator (with load shedding)

optimizer.py
    ├─ OptimizationBase (abstract)
    ├─ GreedyOptimizer
    ├─ GeneticOptimizer
    ├─ IntegerProgrammingOptimizer
    └─ compare_optimizers() function

visualization.py
    └─ visualize_network()
    └─ visualize_cascade_evolution()
    └─ plot_network_statistics()
    └─ plot_optimization_convergence()

main.py
    └─ Complete pipeline execution
    └─ Phase 1-6: Build → Analyze → Optimize → Evaluate → Visualize


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
6. PERFORMANCE METRICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

6.1 SOLUTION QUALITY METRICS
────────────────────────────

Impact Score:        Fraction of network capacity lost [0, 1]
                     Lower is better
                     Calculated as: E[∑failed_capacity / total_capacity]

Robustness Index:    Avg nodes that survive across failure scenarios
                     Higher is better

Failure Propagation: Average cascade depth (iterations until stable)
                     Lower is better


6.2 ALGORITHM PERFORMANCE METRICS
──────────────────────────────────

Runtime:             Wall-clock execution time [seconds]
Quality Gap:         Solution vs optimal [%]
Convergence Rate:    How quickly algorithm finds good solutions
Scalability Factor:  Runtime growth with n (should be polynomial)


6.3 NETWORK PROPERTIES
─────────────────────

Average Stress:      Mean(load/capacity) across all nodes
Network Resilience:  1 - fragility index
Centrality Entropy:  How concentrated importance is
Clustering Coeff:    Degree of "cliquishness" in network


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
7. USAGE EXAMPLES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EXAMPLE 1: Quick Greedy Optimization
──────────────────────────────────────

    from graph import InfrastructureGraph
    from optimizer import GreedyOptimizer

    # Build network
    graph = InfrastructureGraph()
    graph.build_scale_free_network(n_nodes=20)

    # Optimize with greedy
    test_failures = [0, 1, 5]  # Test against these failures
    optimizer = GreedyOptimizer(graph, budget=5, test_failures=test_failures)
    best_nodes, score = optimizer.optimize()

    print(f"Protect: {best_nodes}")
    print(f"Expected impact: {score:.2%}")


EXAMPLE 2: Compare All Algorithms
──────────────────────────────────

    from optimizer import compare_optimizers

    results = compare_optimizers(graph, budget=5, test_failures=[0,1,2,3,4])

    for method, result in results.items():
        print(f"{method}: score={result['score']:.4f}, time={result['time']:.2f}s")


EXAMPLE 3: Visualize Cascade Evolution
───────────────────────────────────────

    from cascade import CascadeSimulator
    from visualization import visualize_cascade_evolution

    simulator = CascadeSimulator(graph)
    stats, sequence = simulator.simulate_cascade([5])  # Fail node 5

    print(f"Failed nodes: {stats['failed_nodes']}")
    print(f"Impact: {simulator.calculate_impact():.2%}")

    visualize_cascade_evolution(graph, initial_failures=[5])


EXAMPLE 4: Custom Network Topology
──────────────────────────────────

    graph = InfrastructureGraph()
    graph.build_power_grid_topology(n_nodes=30)  # Realistic power grid

    # Test resilience against multiple failure types
    test_failures = random.sample(list(graph.G.nodes()), 5)
    results = compare_optimizers(graph, budget=8, test_failures=test_failures)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
8. COMPLEXITY ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Graph Building:         O(n) or O(n log n) depending on topology
Network Construction:   O(n + m) where m = edges
Cascade Simulation:     O(max_iter · m) = O(max_iter · n²) for dense graphs
                        Typically stops in 5-20 iterations

Greedy Optimization:    O(budget · n² · cascade_cost)
                        = O(budget · n² · max_iter · n²)
                        ≈ O(budget · n⁴) in dense graphs

Genetic Algorithm:      O(gen · pop_size · n⁴)
                        More expensive than greedy, but usually finds
                        better solutions

Integer Programming:    O(C(n, budget) · cascade_cost) [brute force]
                        = O(binom(n,b) · n⁴)
                        Feasible only for small n and budget


PRACTICAL RUNTIMES (n=20, budget=5, 5 test scenarios):

Network size: 20 nodes
    Greedy:         ~5-10 seconds
    Genetic (50 gen): ~30-60 seconds
    ILP (brute):    ~20-40 seconds

Network size: 50 nodes
    Greedy:         ~30-60 seconds
    Genetic:        ~2-5 minutes
    ILP:            Infeasible (C(50,5) too large)


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
9. EXTENSIONS & FUTURE WORK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

COMPLETED:
    ✓ Graph representation with realistic topologies
    ✓ Cascade failure simulation with load redistribution
    ✓ 3 optimization algorithms (Greedy, GA, ILP)
    ✓ Visualization suite
    ✓ Performance benchmarking

ADVANCED EXTENSIONS:

1. Multi-Level Protection
   • Levels of hardening (% cost vs % protection)
   • Partial failures (nodes degrade, not binary fail/operational)

2. Temporal Dynamics
   • Time-dependent failures (e.g., cascades spread over hours)
   • Recovery models (nodes come back online)
   • Scheduled maintenance windows

3. Uncertainty Modeling
   • Probabilistic failures (not just deterministic scenarios)
   • Robust optimization: maximize worst-case performance
   • Stochastic surrogates for expensive cascade simulations

4. Multi-Objective Optimization
   • Pareto frontier: cost vs resilience tradeoff
   • Cost-benefit analysis of different protection schemes

5. Machine Learning Acceleration
   • Train neural network surrogate for cascade impact
   • Use for fast optimization pre-filtering
   • Reinforcement learning for adaptive protection

6. Real Infrastructure Integration
   • Read actual power grid / network data
   • Incorporate realistic failure models from domain experts
   • Policy constraints (e.g., key infrastructure always protected)

7. Cyber-Physical Integration
   • Model both cyber failures (software) and physical (hardware)
   • Coupling between layers (cyberattack → physical damage)

8. Approximation Algorithms
   • Simulated Annealing
   • Ant Colony Optimization
   • Particle Swarm Optimization
   • Compare vs current methods


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
END OF DOCUMENTATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

print(__doc__)
