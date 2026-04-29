# Critical Infrastructure Cascade Defense Optimizer

Optimization framework for improving resilience in interconnected infrastructure systems by selecting which nodes to protect under a limited defense budget.

This project benchmarks multiple optimization strategies for preventing cascading failures in networks such as power grids, communication systems, transportation hubs, and server infrastructures.

---

# Overview

Modern infrastructure systems are highly interconnected. A failure in one component can redistribute load to neighboring components, potentially triggering a chain reaction of overloads and widespread disruption.

This project studies the question:

> Given a limited budget, which nodes should be protected to minimize cascade damage?

This is a combinatorial optimization problem with real-world relevance in infrastructure security, disaster planning, and network resilience.

---

# Implemented Methods

The framework compares multiple optimization approaches:

| Method | Description | Strength |
|-------|-------------|----------|
| Greedy | Iteratively protects highest-value nodes | Fastest practical method |
| Genetic Algorithm | Population-based search | Broader exploration |
| ILP / Brute Force | Exact optimization for small instances | Optimal benchmark |
| Quantum-Inspired (QUBO) | Exploratory extension | Future research direction |

---

# Validated Benchmark Results

## Runtime Comparison

Tested on generated scale-free infrastructure networks.

| Nodes | Greedy | Genetic | ILP |
|------|--------|---------|-----|
| 10 | 0.06s | 1.53s | 0.34s |
| 20 | 0.23s | 2.97s | 41.94s |
| 30 | Scalable | Moderate | Impractical / Timeout |

## Key Findings

- Greedy matched solution quality of more computationally expensive methods on tested instances.
- Greedy achieved the best runtime performance.
- ILP provides exact solutions but scales poorly with network size.
- Heuristic methods become more practical as networks grow.
- Quantum-inspired modules are included as exploratory research components.

---

# Example Outputs

The project generates visualizations including:

- Infrastructure network topology
- Cascade failure propagation
- Runtime benchmarking charts
- Scalability curves
- Network statistics dashboards

---

# Project Structure

```text
main.py             # Full optimization pipeline
quickstart.py       # Demo runner
graph.py            # Infrastructure graph generation
cascade.py          # Cascade failure simulation
optimizer.py        # Greedy / Genetic / ILP methods
qubo.py             # Quantum-inspired formulations
visualization.py    # Figures and plots
config.py           # Tunable parameters

```

---

# How It Works

## Step 1: Build Network

Generate a synthetic infrastructure network with node attributes:

- Capacity
- Current load
- Importance / centrality
- Protection status

## Step 2: Simulate Cascades

When a node fails:

1. Its load is redistributed
2. Neighboring nodes may overload
3. New failures propagate recursively
4. Total damage is measured

## Step 3: Optimize Protection Set

Algorithms choose a limited number of nodes to harden before failure occurs.

**Goal:** Minimize expected capacity loss across failure scenarios.

---

# Installation

```bash
pip install -r requirements.txt
```

---

# Usage

## Run Full Pipeline

```bash
python main.py
```

## Run Demo

```bash
python quickstart.py
```

---

# Contributors

- Sudhi Sharma  
- Piha Patel

University of Wisconsin–Madison