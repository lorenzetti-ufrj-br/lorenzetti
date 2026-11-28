
__all__ = [
    "MeV",
    "GeV",
    "m", "dm", "cm", "mm", "um",
    "ns", "us", "ms",
    "pi",
    "SECONDS", "MINUTES"
]

import numpy as np

# Sistema métrico (unidade base: mm)
m  = 1000
dm = 100
cm = 10
mm = 1
um = 0.001

# Constantes matemáticas
pi = np.pi

# Sistema de energia (unidade base: MeV)
MeV = 1
GeV = 1000 * MeV

# Sistema de tempo (unidade base: ns)
ns = 1
us = 1e3 * ns
ms = 1e6 * ns
SECONDS = 1e9 * ns
MINUTES = 60 * SECONDS

