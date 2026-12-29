# GALTIC: General Argon Liquid and Tile Integrated Calorimeter

The `geometry/GALTIC/` package implements the **General Argon Liquid and Tile Integrated Calorimeter (GALTIC)** for the **Lorenzetti** simulation framework. GALTIC is a high-performance parametric $4\pi$ calorimeter model designed for ultra-fast simulation, algorithmic benchmarking, trigger development, and machine learning workflows.

GALTIC is **100% file-driven and declarative**, decoupling geometry and electronics/Optimal Filter definitions from runtime simulation through its canonical JSON specifications (`build/data/GALTIC/galtic_v1_geometry.json` and `galtic_v2_geometry.json`, downloaded at configure time via `gaugi_download`).

---

## 1. Visual Overview

The calorimeter geometry features fine $\eta \times \phi$ cell readout granularity, horizontal/vertical plate arrangements, dead material cryostats, and forward endcaps:

| 3D Cutaway View | Transverse ($X-Y$) Cross-Section |
| :---: | :---: |
| ![GALTIC v2 3D View](docs/view.png) | ![GALTIC v2 Front View](docs/front_view.png) |

| Longitudinal ($R-Z$) Profile | Longitudinal ($R-Z$) with Dimensions |
| :---: | :---: |
| ![GALTIC v2 R-Z View](docs/rz_view.svg) | ![GALTIC v2 R-Z Dimensions](docs/rz_view_dimensions.svg) |

---

## 2. Geometry Hierarchy & Architecture

```mermaid
flowchart TD
    World["World Volume (G4_AIR)"]
    
    subgraph TrackingRegion ["Inner Tracking Region"]
        Tracker["Beam Pipe & Tracking Cavity<br/>(Silicon Pixel / Strip envelope)"]
    end

    subgraph CaloSystem ["Calorimeter System (GALTIC)"]
        subgraph BarrelCalo ["Barrel System (|η| < 1.475)"]
            LArBarrel["LAr Electromagnetic Barrel (EMB)<br/>PreSampler (PSB), EMB1, EMB2, EMB3"]
            TileBarrel["Scintillating Tile Calorimeter (TileCal)<br/>TileCal1, TileCal2, TileCal3"]
        end

        subgraph EndcapCalo ["Endcap System (1.375 < |η| < 3.2)"]
            EMEC["LAr EM Endcap (EMEC)<br/>PreSampler (PSE), EMEC1, EMEC2, EMEC3 (Sides A & B)"]
            HEC["Hadronic Endcap (HEC)<br/>HEC1, HEC2, HEC3 (Sides A & B)"]
            TileExt["Tile Extended Barrel<br/>TileExt1, TileExt2, TileExt3 (Sides A & B)"]
        end

        subgraph PassiveMaterials ["Dead Material & Cryostats"]
            CryoInner["Inner Cryostat Walls (Aluminum)"]
            CryoOuter["Outer Cryostat Walls (Aluminum)"]
            CrackEM["EM Crack Absorbers (Sides A & B)"]
            CrackTile["Tile Crack Absorbers (Sides A & B)"]
        end
    end

    World --> TrackingRegion
    World --> CaloSystem
    CaloSystem --> BarrelCalo
    CaloSystem --> EndcapCalo
    CaloSystem --> PassiveMaterials
```

---

## 3. Subdetector Specifications

The calorimeter comprises 27 active sampling layers and 7 passive dead material volumes:

| Subdetector | Region | Active Medium | Absorber Medium | Segmentation / Granularity |
| :--- | :--- | :--- | :--- | :--- |
| **Presampler (PSB)** | Barrel ($|\eta| < 1.52$) | Liquid Argon | Thin shell | $\Delta\eta \times \Delta\phi = 0.025 \times \pi/32$ |
| **EMB1 (Strips)** | Barrel ($|\eta| < 1.475$) | Liquid Argon | Lead ($1.53\text{ mm}$) | $\Delta\eta \times \Delta\phi = 0.003125 \times \pi/32$ |
| **EMB2 (Middle)** | Barrel ($|\eta| < 1.475$) | Liquid Argon | Lead ($1.53\text{ mm}$) | $\Delta\eta \times \Delta\phi = 0.025 \times \pi/128$ |
| **EMB3 (Back)** | Barrel ($|\eta| < 1.475$) | Liquid Argon | Lead ($1.53\text{ mm}$) | $\Delta\eta \times \Delta\phi = 0.05 \times \pi/128$ |
| **TileCal (1-3)** | Central Barrel ($|\eta| < 1.0$) | Plastic Scintillator | Steel ($14\text{ mm}$) | $\Delta\eta \times \Delta\phi = 0.1 \times 0.1$ |
| **Extended Tile** | Extended Barrel ($0.8 < |\eta| < 1.7$) | Plastic Scintillator | Steel ($14\text{ mm}$) | $\Delta\eta \times \Delta\phi = 0.1 \times 0.1$ |
| **EMEC (0-3)** | Endcap ($1.375 < |\eta| < 3.2$) | Liquid Argon | Lead | Concentric wheels ($\Delta\eta = 0.025 - 0.05$) |
| **HEC (1-3)** | Endcap ($1.5 < |\eta| < 3.2$) | Liquid Argon | Copper ($25\text{ mm}$) | Longitudinal segments ($\Delta\eta \times \Delta\phi = 0.1 \times 0.1$) |

---

## 4. Consolidated Package Structure

GALTIC is strictly file-driven at runtime (`DetectorConstruction.py` + `Layer.py`), while `GalticCfg_v1.py` and `GalticCfg_v2.py` act as self-contained geometry generators (runnable directly via `python3 GalticCfg_v*.py`):

```text
geometry/GALTIC/
├── CMakeLists.txt                         # Builds GALTIC C++ library, installs Python, downloads JSON/pulse assets
├── README.md                              # This specification file
├── GALTIC/                                # C++ Public Headers
│   ├── DetectorConstruction.h             # Geant4 UserDetectorConstruction engine (G4_AIR World)
│   └── json.hpp                           # nlohmann/json header (zero external dependencies)
├── src/                                   # C++ Implementation
│   ├── DetectorConstruction.cxx           # Direct JSON parser (LoadGeometryFile) and solid builder
│   └── LinkDef.h                          # ROOT dictionary bindings
├── python/                                # Python Module
│   ├── __init__.py                        # Exports DetectorConstruction, Layer builders, GalticCfg_v1/v2
│   ├── Layer.py                           # Re-exports GeoKernel primitives + strict fluent builders (no default OF weights)
│   ├── GalticCfg_v1.py                    # Version=1 geometry generator (runnable directly via __main__)
│   ├── GalticCfg_v2.py                    # Version=2 geometry generator (runnable directly via __main__)
│   └── DetectorConstruction.py            # Strictly file-driven orchestrator (load, save, summary, Geant4 compile)
└── tests/
    └── test_galtic_json.py                # Unit tests for builders, strict validation, JSON round-trip, and G4_AIR World
```

---

## 5. Direct C++ JSON Loading (`LoadGeometryFile`)

Unlike legacy implementations that iterated through 34 volumes via PyROOT invoking `AddVolume(...)` repeatedly, GALTIC builds the Geant4 geometry directly in C++ from the canonical JSON file:

```cpp
// Direct 1 ms C++ JSON parsing in DetectorConstruction.cxx
bool GALTIC::DetectorConstruction::LoadGeometryFile(const std::string& filepath) {
    std::ifstream file(filepath);
    nlohmann::json j;
    file >> j;
    // Fast in-memory volume deserialization...
}
```

In Python, the job transform simply declares the geometry file, leaving volume construction entirely to native C++:

```python
det.compile()  # Injects GeometryFile property; Geant4 constructs volumes in C++
```

---

## 6. Usage Examples

### Instantiation via `DetectorConstructionCfg` (Recommended)

```python
from GeoKernel import DetectorConstructionCfg, DetectorType

# Factory automatically loads build/data/GALTIC/galtic_v2_geometry.json:
det = DetectorConstructionCfg("GALTIC", Detector=DetectorType.GALTIC, Version=2)
det.compile()
```

### Direct Python Instantiation & Regenerating JSONs

```python
from GALTIC import DetectorConstruction

# Loads directly from default canonical JSON (or an explicit GeometryFile path):
det = DetectorConstruction("MyGaltic", Version=2)
det.summary()
```

```bash
# Regenerate canonical JSON geometry files and display summary tables:
python3 geometry/GALTIC/python/GalticCfg_v1.py -o galtic_v1_geometry.json
python3 geometry/GALTIC/python/GalticCfg_v2.py -o galtic_v2_geometry.json
```

### Interactive 3D Web Visualization & Technical Vector Drawings

Launch the modern WebGL 3D visualizer or export 100% mathematically vectorized PDF drawings:

```bash
# Launch GeoView 3D/2D web visualizer:
geoview.py -i build/data/GALTIC/galtic_v2_geometry.json --port 8050

# Export vector drawing (R-Z cross-section):
geoview.py -i build/data/GALTIC/galtic_v2_geometry.json --export-pdf rz_cut.pdf --view rz
```
