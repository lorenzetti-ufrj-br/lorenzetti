# 📖 Lorenzetti Framework Context & Specifications Hub

> **Status:** Active Knowledge Base & Technical Blueprint  
> **Target Audience:** Maintainers, Developers, Particle Physics Researchers, and Automated Agents.

---
## 🧭 Navigation & Overview

This directory (`context/`) forms the **governance, architectural foundation, and technical specification** for the Lorenzetti calorimetry simulation and reconstruction framework.

---
```mermaid
graph TD
    subgraph Governance ["Governance &amp; Quality"]
        Constitution["CONSTITUTION.md<br/>(Core Directives, Typing, Typer CLI, English &amp; Mermaid Standards)"]
        Quality["QUALITY_GATES.md<br/>(Static Analysis, Type Checking, CI Workflows)"]
        Env["CONTAINER_ENV.md<br/>(Docker &amp; Singularity Runtime Standards)"]
    end

    subgraph Architecture ["System Blueprint"]
        Arch["ARCHITECTURE.md<br/>(Event Data Model &amp; End-to-End Dataflow)"]
        Specs["specs/<br/>(Subsystem Specifications)"]
    end

    Constitution --> Quality
    Constitution --> Arch
    Arch --> Specs
```

---
## ⚡ Core Directives Summary

1. **English Language Mandatory**: All documentation, package READMEs, docstrings, and comments must be in English.
2. **Standardized Mermaid Visuals**: All package READMEs must include clean, structured Mermaid diagrams following the RootStreamBuilder style (`graph TD` with logical `subgraph` sections).
3. **Python Strict Type Hinting**: Mandatory typing using `typing` (`Dict`, `List`, `Optional`, `Union`, `Tuple`, `Any`). Every function and method must declare return types.
4. **Typer for All CLIs**: All executable scripts in `scripts/` must be implemented with `typer` (replacing legacy `argparse`).
5. **Markdown Documentation**: All docstrings, inline technical explanations, and package READMEs must use clear Markdown formatting.
6. **Singularity/Docker Container Execution**: The framework compiles and executes within a container base image (`docker://lorenzetti/lorenzetti:latest`) relying on standardized project environment variables (`LORENZETTI_*`, `ROOTSYS`, `GEANT4_*`, `PYTHIA8_*`).
