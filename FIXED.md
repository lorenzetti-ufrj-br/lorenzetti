# Correções Concluídas (`FIXED.md`): Itens #1 a #8 (GALTIC V2)

> **Status:** Implementado na branch `python_refactory` e validado via testes unitários (`test_geo_kernel.py`, `test_galtic_json.py`, `test_job_flags.py` — 34 testes, 33 OK / 1 skipped sem biblioteca C++ do ROOT) e validação CMake `gaugi_download()` via `cmake -P`.  
> **Itens pendentes:** Consulte [FIX.md](./FIX.md) para os itens **#9 a #16**.
>
> **Diretrizes aplicadas:**
> 1. **CamelCase (`PascalCase`)** em todos os argumentos de entrada das classes e fábricas `*Cfg` modificadas (`GeometryFile`, `Version`, `Detector`, `UseMagneticField`, `CheckOverlaps`, `RMin`, `RMax`, `ZSize`, `SideA`, etc.).
> 2. **Enumerador `DetectorType`** (`DetectorType.GALTIC`, `DetectorType.ATLAS`) em `GeoKernel`, usado em `DetectorFlags`, `DetectorConstructionCfg` e nas opções Typer `--detector` de `simu_trf.py` / `digit_trf.py`.
> 3. **Versionamento inteiro (`1` ou `2`)** em toda a API Python e CLI (`--version 1|2`), mantendo `v1` e `v2` apenas nos nomes de arquivos (`GalticCfg_v1.py`, `GalticCfg_v2.py`, `galtic_v1_geometry.json`, `galtic_v2_geometry.json`).
> 4. **Argumentos explícitos diretos** em `DetectorConstructionCfg` (sem `**kwargs` e sem dicionários intermediários).
> 5. **Ativos centralizados em `lorenzetti-files`** via CMake `gaugi_download()` → `build/data/<pacote>/<arquivo>` com base `LORENZETTI_DATA_DIR` (`GaugiKernel.DataPath`).

---

## Resumo dos Itens Implementados (#1 a #8)

| ID | Severidade | Etapa | Arquivos Alterados | Status |
| :---: | :---: | :--- | :--- | :---: |
| **#1** | **Bloqueante** | CLI / Factory | `DetectorFlags.py`, `DetectorConstructionCfg.py`, `GeoKernel/__init__.py`, `GALTIC/DetectorConstruction.py`, `simu_trf.py`, `digit_trf.py` | Concluído |
| **#2** | **Crash (`TypeError`)** | Factory | `DetectorConstructionCfg.py`, `GALTIC/DetectorConstruction.py`, `ATLAS/v2/DetectorConstruction.py` | Concluído |
| **#3** | **Silencioso** | `simu_trf` | `DetectorConstructionCfg.py`, `simu_trf.py` | Concluído |
| **#4** | **Estrutural** | `GeoKernel` / `GALTIC` | `GeoKernel/python/Layer.py`, `GALTIC/python/Layer.py` | Concluído |
| **#5** | **CRÍTICO (0 hits)** | `simu_trf` | `GeoKernel/python/Layer.py` (`EtaBins`, `PhiBins`, `ZMin`, `ZMax`, `compute_eta_bins`, `compute_phi_bins`) | Concluído |
| **#6** | **CRÍTICO (Colisão)** | `simu_trf` / `digit_trf` | `GALTIC/python/Layer.py` (`TileCalBuilder`), `galtic_v1_geometry.json`, `galtic_v2_geometry.json` | Concluído |
| **#7** | **CRÍTICO (Geometria)** | `simu_trf` | `GALTIC/python/GalticCfg_v2.py`, `GALTIC/python/Layer.py`, `GeoKernel/python/Layer.py` | Concluído |
| **#8** | **Arquitetura / Path** | Build / Runtime | `InstallGaugiFunctions.cmake`, `lzt_setup.sh`, `GaugiKernel/python/DataPath.py`, `*/CMakeLists.txt`, `generate_galtic_geometry.py`, `../lorenzetti-files/` | Concluído |

---

## Detalhamento dos Itens Concluídos (#1 a #8)

### Item #1 — Seleção da versão V2 do GALTIC na CLI, Factory e `GalticDetectorConstruction`

#### Onde ocorre
- `geometry/GALTIC/python/DetectorConstruction.py` (linhas 16, 34–75)
- `kernel/GeoKernel/python/DetectorConstructionCfg.py` (linhas 13–18, 42–97)
- `reconstruction/reco/scripts/simu_trf.py` (linhas 31, 57–70)
- `reconstruction/reco/scripts/digit_trf.py` (linhas 35, 65–66)

#### Como está hoje

```python
# geometry/GALTIC/python/DetectorConstruction.py (linhas 16, 34-75)
from GALTIC.GalticCfg import getGalticAllSamplings, getGalticAllDeadMaterials

class GalticDetectorConstruction(Configurable):
    def __init__(
        self,
        name: str = "ATLAS",
        UseMagneticField: bool = False,
        CutOnPhi: bool = False,
        GeometryFile: str = "",
        geometry_file: Optional[str] = None,
    ) -> None:
        if geometry_file is not None:
            self.geometry_file = geometry_file
        elif GeometryFile:
            self.geometry_file = GeometryFile
        else:
            self.geometry_file = _default_geo_file()
        ...
        if self.geometry_file and os.path.isfile(self.geometry_file):
            self.load(self.geometry_file)
        else:
            self.samplings.extend(getGalticAllSamplings())
            self.dead_materials.extend(getGalticAllDeadMaterials())
```

```python
# kernel/GeoKernel/python/DetectorConstructionCfg.py (linhas 13-18, 56-75)
AVAILABLE_DETECTORS: Dict[str, str] = {
    "GALTIC": "General Argon Liquid and Tile Integrated Calorimeter (Fast Parametric)",
    "ATLAS": "Full High-Fidelity ATLAS Detector (v1 default / v2 modern JSON)",
    "ATLAS_V1": "ATLAS Detector v1 (Imperative / GeoModel SQLite)",
    "ATLAS_V2": "ATLAS Detector v2 (Modern Declarative JSON)",
}
...
    upper_name = effective_name.upper()
    if upper_name in ("V1", "GEOV1", "V2", "GEOV2"):
        raise ValueError(...)
    elif upper_name == "GALTIC":
        chosen = "GALTIC"
```

```python
# reconstruction/reco/scripts/simu_trf.py (linhas 57-70)
is_v2 = (detector.upper() in ["ATLAS", "V2"])
...
det = DetectorConstructionCfg("ATLAS", version=detector)  # Se detector="v2" -> ValueError!
```

```python
# reconstruction/reco/scripts/digit_trf.py (linhas 65-66)
is_v2 = (detector.upper() in ["ATLAS", "V2"])
det = DetectorConstructionCfg("ATLAS", version="ATLAS" if is_v2 else "GALTIC")
```

#### Como deve ficar

Definir o enumerador **`DetectorType`** (`DetectorType.GALTIC`, `DetectorType.ATLAS`) em `GeoKernel` e usar exclusivamente inteiros **`1` ou `2`** (`Version: int = 1`) para distinguir as versões em toda a API Python (`GalticDetectorConstruction`, `DetectorConstructionCfg`, `DetectorFlags`) e na CLI (`--detector GALTIC --version 2`), mantendo `v1` e `v2` **apenas nos nomes de arquivos** (`GalticCfg_v1.py`, `GalticCfg_v2.py`, `galtic_v1_geometry.json`, `galtic_v2_geometry.json`):

```python
# kernel/GeoKernel/python/DetectorFlags.py
from enum import Enum
from typing import Any, Dict, Union


class DetectorType(str, Enum):
    """Supported top-level detector geometry models in Lorenzetti."""

    GALTIC = "GALTIC"
    ATLAS = "ATLAS"

    @classmethod
    def fromstring(cls, Value: Union["DetectorType", str]) -> "DetectorType":
        """Converts a string or DetectorType into a canonical DetectorType member."""
        if isinstance(Value, cls):
            return Value
        normalized = str(Value).strip().upper()
        try:
            return cls[normalized]
        except KeyError:
            allowed = [m.value for m in cls]
            raise ValueError(
                f"Unknown Detector='{Value}'. Expected one of {allowed} (DetectorType enum)."
            )


class DetectorFlags:
    """Global configuration flags for detector geometry selection."""

    Detector: DetectorType = DetectorType.GALTIC
    Version: int = 1

    @classmethod
    def reset(cls) -> None:
        cls.Detector = DetectorType.GALTIC
        cls.Version = 1

    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        return {"Detector": cls.Detector.value, "Version": cls.Version}
```

```python
# geometry/GALTIC/python/DetectorConstruction.py
def _default_geo_file(Version: int = 1) -> str:
    """Returns the canonical JSON path in build/data/GALTIC/ for Version (1 or 2)."""
    from GaugiKernel.DataPath import get_data_file
    if Version not in (1, 2):
        raise ValueError(f"Unsupported GALTIC Version={Version!r}. Expected integer 1 or 2.")
    filename = f"galtic_v{Version}_geometry.json"
    return get_data_file(Package="GALTIC", Filename=filename)


class GalticDetectorConstruction(Configurable):
    def __init__(
        self,
        Name: str = "GALTIC",
        Version: int = 1,
        UseMagneticField: bool = False,
        CutOnPhi: bool = False,
        GeometryFile: Optional[str] = None,
        CheckOverlaps: bool = True,
    ) -> None:
        if not isinstance(Version, int) or isinstance(Version, bool) or Version not in (1, 2):
            raise ValueError(f"Unsupported GALTIC Version={Version!r}. Expected integer 1 or 2.")
        self.Version: int = Version

        if GeometryFile is not None:
            self.geometry_file = GeometryFile
        else:
            self.geometry_file = _default_geo_file(Version=self.Version)

        super().__init__(
            ROOT.DetectorConstruction_v1,
            Name,
            UseMagneticField=UseMagneticField,
            CutOnPhi=CutOnPhi,
            GeometryFile=self.geometry_file if os.path.isfile(self.geometry_file) else "",
        )

        self.CheckOverlaps: bool = bool(CheckOverlaps)
        self.samplings: List[CaloSamplingLayer] = []
        self.dead_materials: List[DeadMaterialVolume] = []

        if self.geometry_file and os.path.isfile(self.geometry_file):
            self.load(self.geometry_file)
        else:
            if self.Version == 2:
                from GALTIC.GalticCfg_v2 import getGalticAllSamplings, getGalticAllDeadMaterials
            else:
                from GALTIC.GalticCfg_v1 import getGalticAllSamplings, getGalticAllDeadMaterials
            self.samplings.extend(getGalticAllSamplings())
            self.dead_materials.extend(getGalticAllDeadMaterials())
```

```python
# kernel/GeoKernel/python/DetectorConstructionCfg.py
from GeoKernel.DetectorFlags import DetectorFlags, DetectorType

AVAILABLE_DETECTORS: Dict[DetectorType, str] = {
    DetectorType.GALTIC: "GALTIC Parametric Calorimeter (Version=1 canonical / Version=2 compact)",
    DetectorType.ATLAS: "Full High-Fidelity ATLAS Detector (Version=1 GeoModel / Version=2 JSON)",
}

def get_available_detectors() -> List[DetectorType]:
    """Returns the list of registered DetectorType enum values."""
    return list(AVAILABLE_DETECTORS.keys())

def DetectorConstructionCfg(
    Name: str = "ATLAS",
    Detector: Optional[DetectorType] = None,
    Version: int = 1,
    UseMagneticField: Optional[bool] = None,
    UseSolenoidField: Optional[bool] = None,
    CutOnPhi: bool = False,
    GeometryFile: Optional[str] = None,
    CheckOverlaps: bool = False,
) -> Any:
    if not isinstance(Version, int) or isinstance(Version, bool) or Version not in (1, 2):
        raise ValueError(f"Unsupported Version={Version!r}. Expected integer 1 or 2.")

    chosen: DetectorType = (
        DetectorType.fromstring(Detector) if Detector is not None else DetectorFlags.Detector
    )

    if chosen == DetectorType.GALTIC:
        from GALTIC import GalticDetectorConstruction
        return GalticDetectorConstruction(
            Name=Name,
            Version=Version,
            UseMagneticField=bool(UseMagneticField if UseMagneticField is not None else MagFieldFlags.EnableField),
            CutOnPhi=bool(CutOnPhi),
            GeometryFile=GeometryFile,
            CheckOverlaps=bool(CheckOverlaps),
        )
```

*(Exportar `DetectorType` também em `kernel/GeoKernel/python/__init__.py` para permitir `from GeoKernel import DetectorConstructionCfg, DetectorFlags, DetectorType`.)*

Nos dois transforms (`simu_trf.py` e `digit_trf.py`), o Typer aceita `DetectorType(str, Enum)` nativamente com validação automática e `--help` tipado (`[GALTIC|ATLAS]`):

```python
# reconstruction/reco/scripts/simu_trf.py e digit_trf.py
from GeoKernel import DetectorConstructionCfg, DetectorType

detector: Annotated[
    DetectorType,
    typer.Option("--detector", case_sensitive=False, help="Detector geometry model.")
] = DetectorType.GALTIC,
version: Annotated[
    int,
    typer.Option("--version", help="Detector geometry version (1 or 2).")
] = 1,

is_atlas = (detector == DetectorType.ATLAS)
det = DetectorConstructionCfg(detector.value, Detector=detector, Version=version)
```

---

### Item #2 — Descasamento de kwargs (`snake_case` vs `CamelCase`) em `DetectorConstructionCfg` → `GalticDetectorConstruction`

#### Onde ocorre
- `kernel/GeoKernel/python/DetectorConstructionCfg.py` (linhas 81–96 e 108–123)
- `geometry/GALTIC/python/DetectorConstruction.py` (linhas 34–41)
- `geometry/ATLAS/python/v2/DetectorConstruction.py` (linhas 34–42)

#### Como está hoje

```python
# kernel/GeoKernel/python/DetectorConstructionCfg.py (linhas 81-96)
        galtic_kwargs: Dict[str, Any] = {}
        if UseMagneticField is not None:
            galtic_kwargs["use_magnetic_field"] = UseMagneticField   # <-- TypeError!
        if UseSolenoidField is not None:
            galtic_kwargs["use_solenoid_field"] = UseSolenoidField   # <-- TypeError!
        if CutOnPhi is not None:
            galtic_kwargs["cut_on_phi"] = CutOnPhi                   # <-- TypeError!
        if geo_file:
            galtic_kwargs["geometry_file"] = geo_file                # <-- snake_case!
        if check_overlaps:
            galtic_kwargs["check_overlaps"] = check_overlaps         # <-- TypeError!

        for k, v in kwargs.items():
            galtic_kwargs[k] = v

        return GalticDetectorConstruction(name, **galtic_kwargs)
```

*(O mesmo bug ocorre no bloco `ATLAS_V2` nas linhas 108–123 de `DetectorConstructionCfg.py`, onde `AtlasDetectorConstruction.__init__` também espera `UseMagneticField`, `UseSolenoidField`, `CutOnPhi`, `GeometryFile`.)*

#### Como deve ficar

Eliminar completamente `**kwargs` e dicionários intermediários (`galtic_kwargs`, `atlas_kwargs`, `v1_kwargs`), passando **todos os argumentos explícitos diretamente em `CamelCase`** para `GalticDetectorConstruction` e `AtlasDetectorConstruction` (v1 e v2):

```python
# kernel/GeoKernel/python/DetectorConstructionCfg.py
    use_mag: bool = bool(UseMagneticField if UseMagneticField is not None else MagFieldFlags.EnableField)
    use_sol: bool = bool(UseSolenoidField if UseSolenoidField is not None else MagFieldFlags.EnableSolenoidOnly)
    cut_phi: bool = bool(CutOnPhi)

    if chosen == DetectorType.GALTIC:
        from GALTIC import GalticDetectorConstruction

        return GalticDetectorConstruction(
            Name=Name,
            Version=Version,
            UseMagneticField=use_mag,
            CutOnPhi=cut_phi,
            GeometryFile=GeometryFile,
            CheckOverlaps=bool(CheckOverlaps),
        )

    elif chosen == DetectorType.ATLAS:
        if Version == 2:
            from ATLAS.v2 import AtlasDetectorConstruction

            return AtlasDetectorConstruction(
                Name=Name,
                UseMagneticField=use_mag,
                UseSolenoidField=use_sol,
                CutOnPhi=cut_phi,
                GeometryFile=GeometryFile,
            )
        else:
            from ATLAS.v1 import DetectorConstruction as AtlasDetectorConstructionV1

            return AtlasDetectorConstructionV1(
                Name=Name,
                UseMagneticField=use_mag,
                UseSolenoidField=use_sol,
                CutOnPhi=cut_phi,
            )
```

---

### Item #3 — Flag `--enable-magnetic-field` ignorada pelo GALTIC no `simu_trf.py`

#### Onde ocorre
- `reconstruction/reco/scripts/simu_trf.py` (linhas 47–48, 70)
- `kernel/GeoKernel/python/DetectorConstructionCfg.py` (linhas 9, 81–96)

#### Como está hoje

```python
# reconstruction/reco/scripts/simu_trf.py (linhas 47-48, 70)
    if enable_magnetic_field:
        MagFieldFlags.EnableField = True
    ...
    # 4. Instancia a geometria via Factory Cfg
    det = DetectorConstructionCfg("ATLAS", version=detector)
```

`MagFieldFlags.EnableField` é alterado, mas `DetectorConstructionCfg` nunca lê `MagFieldFlags.EnableField`, mantendo `UseMagneticField=False` no `GalticDetectorConstruction`.

#### Como deve ficar

Com o ajuste do Item #2 em `DetectorConstructionCfg.py`:

```python
use_mag: bool = bool(UseMagneticField if UseMagneticField is not None else MagFieldFlags.EnableField)
return GalticDetectorConstruction(
    Name=Name,
    Version=Version,
    UseMagneticField=use_mag,
    CutOnPhi=cut_phi,
    GeometryFile=GeometryFile,
    CheckOverlaps=bool(CheckOverlaps),
)
```

Assim, tanto `--enable-magnetic-field` quanto `--pre-init "from magfield import MagFieldFlags; MagFieldFlags.EnableField = True"` ativam `UseMagneticField=True` no `DetectorConstruction_v1` (campo axial uniforme de 2 T em `ConstructSDandField()`).

---

### Item #4 — Duas versões divergentes de `Layer.py` (`GeoKernel` vs `GALTIC`) com schemas JSON incompatíveis

#### Onde ocorre
- `kernel/GeoKernel/python/Layer.py` (linhas 296–388, 438–473)
- `geometry/GALTIC/python/Layer.py` (linhas 144–491)
- `geometry/GALTIC/src/DetectorConstruction_v1.cxx` (linhas 85–129)
- `kernel/GeoKernel/python/visualizer/VectorPdfExporter.py` (linhas 66–83)

#### Como está hoje

`GeoKernel/python/Layer.py` serializa um JSON que **nem o C++ (`DetectorConstruction_v1.cxx` / `DetectorConstruction_v2.cxx`) nem o `VectorPdfExporter.py` conseguem ler**:

```python
# kernel/GeoKernel/python/Layer.py (linhas 298-335) — SCHEMA INCOMPATÍVEL COM C++ E VISUALIZER
{
    "name": self.Name,
    "type": "CaloSamplingLayer",
    "sampling": int(self.Sampling),
    "detector": self.detector_name,
    "geometry": {
        "plates": int(self.Plates),       # C++ espera top-level "plates": "Horizontal"|"Vertical"
        "r_min": self.RMin,               # C++ e Visualizer esperam "rmin"
        "r_max": self.RMax,               # C++ e Visualizer esperam "rmax"
        "absorber_material": ...,         # C++ espera "materials": {"absorber": ..., "gap": ...}
        "gap_material": ...,
    },
    "readout": {
        "noise_sigma": self.Noise,        # GALTIC espera "noise"
        "shaper_file": self.PulseFile,    # GALTIC espera "shaper"
    },
    "electronics": { ... },               # GALTIC coloca dentro de "readout"
    "cuts": {"electron_cut": ...}         # C++ espera {"electron": ..., "proton": ...}
}
```

#### Como deve ficar

Adotar **uma única fonte da verdade** para as primitivas (`Plates`, `ProductionCuts`, `ReadoutSegment`, `CaloSamplingLayer`, `DeadMaterialVolume`) em `kernel/GeoKernel/python/Layer.py` usando:
1. **Construtores 100% em CamelCase** (ver Item #16).
2. **Schema JSON canônico** compatível com o C++ (`DetectorConstruction_v1::LoadGeometryFile` e `DetectorConstruction_v2::LoadGeometryFile`) e com o `VectorPdfExporter.py`.

E em `geometry/GALTIC/python/Layer.py`, reexportar as primitivas de `GeoKernel.Layer`, mantendo apenas os builders fluentes específicos do GALTIC:

```python
# geometry/GALTIC/python/Layer.py
from GeoKernel.Layer import (
    Plates,
    ProductionCuts,
    ReadoutSegment,
    CaloSamplingLayer,
    DeadMaterialVolume,
)
# Apenas os builders específicos do GALTIC permanecem neste módulo:
# LArBarrelBuilder, TileCalBuilder, LArEMECBuilder, HECBuilder, DeadMaterialBuilder
```

---

### Item #5 — [CRÍTICO] `CaloSamplingLayer` não expõe `EtaBins`, `PhiBins`, `ZMin`, `ZMax` → `simu_trf.py` gera 0 hits

#### Onde ocorre
- `geometry/GALTIC/python/Layer.py` (linhas 144–300)
- `reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py` (linhas 65–84)
- `tools/calorimeter/CaloHitTools/src/CaloGridCellTool.cxx` (linhas 33–101)

#### Como está hoje

```python
# reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py (linhas 65-84)
    sensitive = sampling.sensitive() if hasattr(sampling, "sensitive") else None
    volume = sampling.volume() if hasattr(sampling, "volume") else None

    maker.CellIdentifier = CaloGridCellToolCfg(
        f"{name}_GridCellTool",
        EtaBins=getattr(sensitive, "EtaBins", []) if sensitive else [],   # -> [] !
        PhiBins=getattr(sensitive, "PhiBins", []) if sensitive else [],   # -> [] !
        Sampling=getattr(sampling, "Sampling", 0),
        Segment=getattr(sensitive, "Segment", 0) if sensitive else 0,
        Detector=getattr(sampling, "Detector", 0),
        ZMin=float(getattr(volume, "ZMin", 0.0)) if volume else 0.0,      # -> 0.0 !
        ZMax=float(getattr(volume, "ZMax", 0.0)) if volume else 0.0,      # -> 0.0 !
        RMin=float(getattr(volume, "RMin", 0.0)) if volume else 0.0,
        RMax=float(getattr(volume, "RMax", 0.0)) if volume else 0.0,
        ...
    )
```

Em `CaloGridCellTool.cxx`:
```cpp
if( m_etaBins.size() < 2 || m_phiBins.size() < 2 ) return StatusCode::SUCCESS; // pré-aloca 0 hits!
...
if( !(rpos.z() > m_zMin && rpos.z() <= m_zMax) ) return cell;                  // 0 < z <= 0 -> sempre falso!
```
**100% dos steps do Geant4 são descartados silenciosamente.**

#### Como deve ficar

Implementar o cálculo geométrico exato de `ZMin`, `ZMax`, `EtaBins` e `PhiBins` (seguindo a convenção de `geometry/ATLAS/python/v1/legacy/SensitiveDetector.py`) diretamente em `CaloSamplingLayer`:

```python
# kernel/GeoKernel/python/Layer.py
import numpy as np
from typing import List, Optional

def _xy_z_to_eta(r_xy: float, z: float) -> float:
    theta = np.arctan2(r_xy, z) if z != 0.0 else np.pi / 2.0
    if theta <= 0.0:
        theta += np.pi
    return float(-np.log(np.tan(theta / 2.0)))


def compute_phi_bins(DeltaPhi: float, PhiShift: float = 0.0) -> List[float]:
    """Computes azimuthal bin edges covering [-pi, pi], applying optional LAr PhiShift."""
    base = np.round(np.arange(-np.pi, np.pi + DeltaPhi, step=DeltaPhi), 4)
    if PhiShift != 0.0:
        n = len(base) - 1
        dphi = 2.0 * np.pi / n
        return [round(-np.pi + k * dphi + PhiShift, 7) for k in range(n + 1)]
    return base.tolist()


def compute_eta_bins(
    RMin: float,
    RMax: float,
    ZMin: float,
    ZMax: float,
    DeltaEta: float,
    EtaMinOverride: Optional[float] = None,
    EtaMaxOverride: Optional[float] = None,
) -> List[float]:
    """Computes pseudorapidity bin edges matching Lorenzetti SensitiveDetector convention."""
    if ZMin > 0.0:  # Lado A (positivo)
        e_min = round(_xy_z_to_eta(RMax, ZMin), 4) if EtaMinOverride is None else abs(EtaMinOverride)
        e_max = round(_xy_z_to_eta(RMin, ZMax), 4) if EtaMaxOverride is None else abs(EtaMaxOverride)
        return np.round(np.arange(e_min, e_max, step=DeltaEta), 4).tolist()
    elif ZMax < 0.0:  # Lado B/C (negativo)
        e_min = round(_xy_z_to_eta(RMax, ZMax), 4) if EtaMinOverride is None else -abs(EtaMinOverride)
        e_max = round(_xy_z_to_eta(RMin, ZMin), 4) if EtaMaxOverride is None else -abs(EtaMaxOverride)
        return np.flip(np.round(np.arange(e_min, e_max, step=-DeltaEta), 4)).tolist()
    else:  # Barrel (cruza z = 0)
        e_min_pos = round(_xy_z_to_eta(RMax, 0.0), 4) if EtaMinOverride is None else EtaMinOverride
        e_max_pos = round(_xy_z_to_eta(RMin, ZMax), 4) if EtaMaxOverride is None else EtaMaxOverride
        right = np.round(np.arange(e_min_pos, e_max_pos, step=DeltaEta), 4)

        e_min_neg = round(_xy_z_to_eta(RMax, 0.0), 4) if EtaMinOverride is None else -EtaMinOverride
        e_max_neg = round(_xy_z_to_eta(RMin, ZMin), 4) if EtaMaxOverride is None else -EtaMaxOverride
        left = np.flip(np.round(np.arange(e_min_neg, e_max_neg, step=-DeltaEta), 4))
        return np.concatenate((left, right[1:])).tolist()
```

E na classe `CaloSamplingLayer`, expor as propriedades diretamente:

```python
    @property
    def ZMin(self) -> float:
        return self.Z - self.ZSize / 2.0

    @property
    def ZMax(self) -> float:
        return self.Z + self.ZSize / 2.0

    @property
    def PhiBins(self) -> List[float]:
        return compute_phi_bins(DeltaPhi=self.DeltaPhi, PhiShift=self.PhiShift)

    @property
    def EtaBins(self) -> List[float]:
        seg = self.segments[0] if self.segments else None
        return compute_eta_bins(
            RMin=self.RMin,
            RMax=self.RMax,
            ZMin=self.ZMin,
            ZMax=self.ZMax,
            DeltaEta=self.DeltaEta,
            EtaMinOverride=seg.EtaMin if seg else None,
            EtaMaxOverride=seg.EtaMax if seg else None,
        )
```

---

### Item #6 — [CRÍTICO] Colisão de `CollectionKey` no Tile Extended (`Collection_A` / `Collection_B`)

#### Onde ocorre
- `geometry/GALTIC/python/Layer.py` (linhas 603–608)
- `geometry/GALTIC/python/GalticCfg_v1.py` (linhas 208–230) e `GalticCfg_v2.py` (linhas 158–177)
- `geometry/GALTIC/data/galtic_geometry.json`

#### Como está hoje

```python
# geometry/GALTIC/python/GalticCfg_v2.py (linhas 158-177)
TileCalBuilder(f"TILE::TileCalExt1::{side_tag}", CaloSampling.TileExt1)...
TileCalBuilder(f"TILE::TileCalExt2::{side_tag}", CaloSampling.TileExt2)...
TileCalBuilder(f"TILE::TileCalExt3::{side_tag}", CaloSampling.TileExt3)...
```

```python
# geometry/GALTIC/python/Layer.py (linhas 603-608)
    def build(self) -> CaloSamplingLayer:
        samp_name = self._name.split("::")[-1]          # <-- "A" ou "B" !!
        return CaloSamplingLayer(
            name=self._name,
            collection_key=f"Collection_{samp_name}",   # <-- "Collection_A" para Ext1, Ext2 e Ext3!
```

#### Como deve ficar

Preservar tanto o nome da camada quanto o sufixo de lado (`A`/`B`), removendo apenas o prefixo de subsistema (`TILE::`):

```python
# geometry/GALTIC/python/Layer.py — TileCalBuilder.build()
    def build(self) -> CaloSamplingLayer:
        parts = self._name.split("::")
        # "TILE::TileCal1"       -> "TileCal1"
        # "TILE::TileCalExt1::A" -> "TileCalExt1_A"
        samp_name = "_".join(parts[1:]) if len(parts) > 1 else parts[0]
        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey=f"Collection_{samp_name}",
            Sampling=self._sampling,
            Detector=Detector.TILE,
            ...
        )
```

Resultado garantido (6 chaves únicas): `Collection_TileCalExt1_A`, `Collection_TileCalExt2_A`, `Collection_TileCalExt3_A`, `Collection_TileCalExt1_B`, `Collection_TileCalExt2_B`, `Collection_TileCalExt3_B`.

---

### Item #7 — [CRÍTICO] Overlaps e espessuras geométricas inválidas em `GalticCfg_v2.py` + `Detector.TILE` errado no `HECBuilder`

#### Onde ocorre
- `geometry/GALTIC/python/GalticCfg_v2.py` (linhas 63–242)
- `geometry/GALTIC/python/Layer.py` (linhas 568, 636, 731, 798)
- `geometry/GALTIC/src/DetectorConstruction_v1.cxx` (linhas 335–343, 478–486)

#### Como está hoje

1. **`DetectorConstruction_v1.cxx` (linhas 335–343)** calcula o raio externo de `Horizontal` por `calorRmin + nofLayers * (absoThickness + gapThickness)` ignorando `rMax`:
```cpp
G4double layerThickness=absoThickness+gapThickness; 
G4VSolid* calorimeterS = new G4Tubs( name,
                               calorRmin,
                               calorRmin+ nofLayers*layerThickness, // <-- ignora volume.rMax!
                               calorZ/2, 0*deg, (!m_cutOnPhi)?(360*deg):(235*deg));
```

2. **`GalticCfg_v2.py`** viola `RMax == RMin + NofLayers * (AbsorberThickness + GapThickness)` e `ZSize == NofLayers * (AbsorberThickness + GapThickness)`:
```python
# PSB sem .materials(Absorber="Vacuum", Gap="liquidArgon") -> usa G4_Pb!
# EMB1: 1500 + 16*(1.53+4.5) = 1596.48 mm -> OVERLAP de 21.48 mm dentro de EMB2 (rmin=1575.0)!
# EMB2: 1575 + 16*(1.53+4.5) = 1671.48 mm (vs rmax=1875.0 -> 203.52 mm vazios!)
# EMB3: 1875 + 16*(1.53+4.5) = 1971.48 mm (vs rmax=1960.0 -> 11.48 mm fora de RMax!)
# TileCal1/2/3, TileExt1/2/3, EMEC1/2/3, HEC1/2/3: .segmentation(...) OMITIDO -> NofLayers=1!
```

3. **`HECBuilder.build()` (`geometry/GALTIC/python/Layer.py`, linha 798):**
```python
detector=Detector.TILE,   # <-- ERRADO! HEC é LAr/Cu (Detector.TTHEC)
```

#### Como deve ficar

1. **Corrigir `HECBuilder.build()` em `geometry/GALTIC/python/Layer.py`:**
```python
Detector=Detector.TTHEC,
```

2. **Fechar exatamente todas as dimensões radiais e longitudinais em `GalticCfg_v2.py` (já usando CamelCase nos argumentos dos builders):**

```python
# geometry/GALTIC/python/GalticCfg_v2.py
def getGalticLArBarrelCfg() -> List[CaloSamplingLayer]:
    # Período compactado V2: 1.53 mm Pb + 4.50 mm LAr = 6.03 mm sem overlaps nem vãos:
    # - PSB:  1460.00 -> 1471.01 mm (1  * (0.01 Vacuum + 11.00 LAr))
    # - EMB1: 1500.00 -> 1572.36 mm (12 * 6.03 mm =  72.36 mm)
    # - EMB2: 1572.36 -> 1873.86 mm (50 * 6.03 mm = 301.50 mm)
    # - EMB3: 1873.86 -> 1958.28 mm (14 * 6.03 mm =  84.42 mm) [< DM::Cryo::Outer em 1980.0 mm]
    return [
        LArBarrelBuilder("LAr::PSB", CaloSampling.PSB)
        .radii(RMin=1460.0, RMax=1471.01)
        .z_length(ZSize=6800.0)
        .materials(Absorber="Vacuum", Gap="liquidArgon")
        .segmentation(NofLayers=1, AbsorberThickness=0.01, GapThickness=11.0)
        .granularity(DeltaEta=0.025, DeltaPhi=np.pi / 32.0)
        .electronics(Noise=90.0, ShaperFile=_lar_pulse())
        .build(),

        LArBarrelBuilder("LAr::EMB1", CaloSampling.EMB1)
        .radii(RMin=1500.0, RMax=1572.36)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=12, AbsorberThickness=1.53, GapThickness=4.50)
        .granularity(DeltaEta=0.003125, DeltaPhi=np.pi / 32.0)
        .electronics(Noise=26.0, ShaperFile=_lar_pulse())
        .build(),

        LArBarrelBuilder("LAr::EMB2", CaloSampling.EMB2)
        .radii(RMin=1572.36, RMax=1873.86)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=50, AbsorberThickness=1.53, GapThickness=4.50)
        .granularity(DeltaEta=0.025, DeltaPhi=np.pi / 128.0)
        .electronics(Noise=40.0, ShaperFile=_lar_pulse())
        .build(),

        LArBarrelBuilder("LAr::EMB3", CaloSampling.EMB3)
        .radii(RMin=1873.86, RMax=1958.28)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=14, AbsorberThickness=1.53, GapThickness=4.50)
        .granularity(DeltaEta=0.05, DeltaPhi=np.pi / 128.0)
        .electronics(Noise=20.0, ShaperFile=_lar_pulse())
        .build(),
    ]
```

E adicionar `.segmentation(...)` explícita em **todos** os módulos de `TileCal`, `TileExt`, `EMEC` e `HEC` em `GalticCfg_v2.py`:

```python
# TileCal1/2/3 e TileCalExt1/2/3 (fecha exatamente 400 / 1100 / 500 mm):
# TileCal1 / Ext1: .segmentation(NofLayers=4,  AbsorberThickness=60.0, GapThickness=40.0)  # 400 mm
# TileCal2 / Ext2: .segmentation(NofLayers=11, AbsorberThickness=62.0, GapThickness=38.0)  # 1100 mm
# TileCal3 / Ext3: .segmentation(NofLayers=5,  AbsorberThickness=62.0, GapThickness=38.0)  # 500 mm

# EMEC (fecha exatamente ZSize = 5 / 96 / 330 / 54 mm):
# PSE:   .materials(Absorber="Vacuum", Gap="liquidArgon").segmentation(NofLayers=1,  AbsorberThickness=0.01, GapThickness=4.99)
# EMEC1: .materials(Absorber="G4_Pb",  Gap="liquidArgon").segmentation(NofLayers=16, AbsorberThickness=2.27, GapThickness=3.73)
# EMEC2: .materials(Absorber="G4_Pb",  Gap="liquidArgon").segmentation(NofLayers=55, AbsorberThickness=2.27, GapThickness=3.73)
# EMEC3: .materials(Absorber="G4_Pb",  Gap="liquidArgon").segmentation(NofLayers=9,  AbsorberThickness=2.41, GapThickness=3.59)

# HEC (fecha exatamente ZSize = 189 / 336 / 936 mm, usando _lar_pulse() pois HEC é LAr/Cu):
# HEC1: .segmentation(NofLayers=9,  AbsorberThickness=12.5, GapThickness=8.5)  # 189 mm
# HEC2: .segmentation(NofLayers=16, AbsorberThickness=12.5, GapThickness=8.5)  # 336 mm
# HEC3: .segmentation(NofLayers=16, AbsorberThickness=50.0, GapThickness=8.5)  # 936 mm
```

3. **Adicionar validação preventiva em `CaloSamplingLayer.__init__`**:

```python
span = self.NofLayers * (self.AbsorberThickness + self.GapThickness)
if self.Plates == Plates.Horizontal:
    expected = self.RMax - self.RMin
    if abs(span - expected) > 1e-2:
        raise ValueError(
            f"[{self.Name}] Radial thickness mismatch: NofLayers*(AbsorberThickness+GapThickness)={span:.3f} mm "
            f"!= (RMax - RMin)={expected:.3f} mm"
        )
elif self.Plates == Plates.Vertical:
    if abs(span - self.ZSize) > 1e-2:
        raise ValueError(
            f"[{self.Name}] Longitudinal thickness mismatch: NofLayers*(AbsorberThickness+GapThickness)={span:.3f} mm "
            f"!= ZSize={self.ZSize:.3f} mm"
        )
```

---

### Item #8 — Centralização de Arquivos de Configuração em `lorenzetti-files` + `gaugi_download()` em `build/data/<pacote>/`

#### Onde ocorre
- `kernel/GaugiKernel/cmake/InstallGaugiFunctions.cmake` (linhas 31–38)
- `kernel/GaugiKernel/cmake/lzt_setup.sh` (linhas 69–71)
- `geometry/GALTIC/CMakeLists.txt` (linha 15)
- `geometry/ATLAS/CMakeLists.txt` (linha 26)
- `kernel/GeoKernel/CMakeLists.txt` (linha 4)
- `kernel/GenKernel/CMakeLists.txt` (linha 21)
- `geometry/GALTIC/python/DetectorConstruction.py` (linhas 21–25)
- `geometry/GALTIC/python/GalticCfg_v1.py` (linhas 35–43) e `GalticCfg_v2.py` (linhas 40–48)
- `geometry/GALTIC/data/galtic_geometry.json` (todas as entradas `"shaper"`)

#### Como está hoje

1. Os arquivos de configuração (JSONs de geometria, curvas de pulso `pulseLar.dat` / `pulseTile.dat` duplicadas em 3 pacotes, cartões `.cmnd` do Pythia8, tabelas CSV/DAT do ATLAS) ficam espalhados dentro do repositório de código-fonte (`*/data/`) e instalados por symlink via `gaugi_install_data_modules`:
```cmake
# kernel/GaugiKernel/cmake/InstallGaugiFunctions.cmake (linhas 31-38)
function(gaugi_install_data_modules filepath module)
  get_filename_component(module_dir ${module} DIRECTORY)
  if(module_dir)
    file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/data/${module_dir})
  endif()
  message(STATUS "${filepath} -> ${CMAKE_BINARY_DIR}/data/${module}")
  execute_process(COMMAND ${CMAKE_COMMAND} -E create_symlink ${filepath} ${CMAKE_BINARY_DIR}/data/${module})
endfunction(gaugi_install_data_modules)
```

2. O código Python tenta localizar esses arquivos subindo `../data` a partir de `__file__`, o que falha porque `build/python/GALTIC` é symlink para `geometry/GALTIC/python` (resolvendo para `build/python/data/`, que **não existe**):
```python
# geometry/GALTIC/python/DetectorConstruction.py (linhas 21-25)
def _default_geo_file() -> str:
    return os.path.abspath(
        os.path.join(os.path.dirname(__file__), "../data/galtic_geometry.json")
    )
```
```json
// geometry/GALTIC/data/galtic_geometry.json (linha 37)
"shaper": "/home/joao.pinto/git_repos/lorenzetti/build/python/data/pulseLar.dat"
```
```bash
# kernel/GaugiKernel/cmake/lzt_setup.sh (linhas 70-71)
export LORENZETTI_EVTGEN_DATA_DIR=$PWD/data/evtgen
export LORENZETTI_GEOMETRY_DATA_DIR=$PWD/data/geometry   # <-- diretório inexistente!
```

#### Como deve ficar

Desacoplar todos os arquivos de dados/configuração para o repositório dedicado **`https://github.com/lorenzetti-ufrj-br/lorenzetti-files`** (clonado localmente em `../lorenzetti-files`), baixando-os no momento do `cmake` / build para **`build/data/<nome_do_pacote>/<arquivo>`** através da nova função CMake **`gaugi_download()`**, e usando `LORENZETTI_DATA_DIR` (`build/data`) como base única em todo o framework.

##### 8.1. Estrutura proposta no repositório `lorenzetti-files`

```text
lorenzetti-files/
├── calorimeter/
│   └── pulses/
│       ├── pulseLar.dat
│       └── pulseTile.dat
├── geometry/
│   ├── GALTIC/
│   │   ├── galtic_v1_geometry.json       # GALTIC versão 1 (sufixo v1 apenas no nome do arquivo)
│   │   └── galtic_v2_geometry.json       # GALTIC versão 2 (sufixo v2 apenas no nome do arquivo)
│   └── ATLAS/
│       ├── atlas_geometry.json
│       ├── EmecTables-ATLAS-P2-RUN4-01-01-00.csv
│       ├── HVEMECMap_v02.dat
│       ├── LArFCalElectrodes-06.csv
│       └── LArG4ShowerLibData/
│           └── MC23_v1/
│               └── README.md             # (e .root se versionados / LFS)
└── generator/
    └── pythia8/
        ├── jet_config.cmnd
        ├── llp_config.cmnd
        ├── minbias_config.cmnd
        ├── minbias_jet_config.cmnd
        ├── minbias_zee_config.cmnd
        ├── single_particle_config.cmnd
        └── zee_config.cmnd
```

##### 8.2. Função `gaugi_download()` em `kernel/GaugiKernel/cmake/InstallGaugiFunctions.cmake`

Assinatura: `gaugi_download(<filename> <github_path> [package_name])`
- **`filename`**: nome do arquivo de destino (pode conter subdiretório relativo, ex.: `galtic_v2_geometry.json` ou `LArG4ShowerLibData/MC23_v1/README.md`).
- **`github_path`**: caminho relativo dentro do repositório `lorenzetti-files` (ex.: `geometry/GALTIC/galtic_v2_geometry.json`) ou URL completa `https://...`.
- **`package_name`** *(opcional)*: nome do pacote em `build/data/<package_name>/`. Se omitido, é inferido automaticamente pelo nome da pasta atual do `CMakeLists.txt` (`GALTIC`, `ATLAS`, `GeoKernel`, `GenKernel`, etc.).
- **Suporte a cache, release/branch e modo offline/local**:
  - `LORENZETTI_FILES_REF` (default `"main"`): permite travar uma tag/commit para builds 100% reprodutíveis.
  - `LORENZETTI_FILES_LOCAL_DIR` (ou env `LORENZETTI_FILES_DIR`): se definido e o arquivo existir localmente (ex.: `../lorenzetti-files`), copia de lá sem precisar de acesso à rede (ideal para desenvolvimento local e clusters HPC/Singularity offline).
  - Não refaz o download se `build/data/<pacote>/<arquivo>` já existir (a menos que `-DLORENZETTI_FILES_FORCE_DOWNLOAD=ON`).

```cmake
# kernel/GaugiKernel/cmake/InstallGaugiFunctions.cmake

set(LORENZETTI_FILES_REPO "lorenzetti-ufrj-br/lorenzetti-files" CACHE STRING "GitHub owner/repo for lorenzetti-files")
set(LORENZETTI_FILES_REF  "main" CACHE STRING "Git branch, tag, or commit in lorenzetti-files")
set(LORENZETTI_FILES_BASE_URL "https://raw.githubusercontent.com/${LORENZETTI_FILES_REPO}/${LORENZETTI_FILES_REF}" CACHE STRING "Base raw URL for lorenzetti-files")
set(LORENZETTI_FILES_LOCAL_DIR "$ENV{LORENZETTI_FILES_DIR}" CACHE PATH "Optional local clone of lorenzetti-files for offline/dev builds")
option(LORENZETTI_FILES_FORCE_DOWNLOAD "Re-download files even if they already exist in build/data" OFF)

function(gaugi_download filename github_path)
  # 3º argumento opcional: nome do pacote; default = nome do diretório do CMakeLists.txt atual
  if(ARGC GREATER 2)
    set(_pkg "${ARGV2}")
  else()
    get_filename_component(_pkg "${CMAKE_CURRENT_SOURCE_DIR}" NAME)
  endif()

  set(_dest "${CMAKE_BINARY_DIR}/data/${_pkg}/${filename}")
  get_filename_component(_dest_dir "${_dest}" DIRECTORY)
  file(MAKE_DIRECTORY "${_dest_dir}")

  if(EXISTS "${_dest}" AND NOT LORENZETTI_FILES_FORCE_DOWNLOAD)
    message(STATUS "[gaugi_download] Cached: data/${_pkg}/${filename}")
    return()
  endif()

  # Modo local/offline (ex: -DLORENZETTI_FILES_LOCAL_DIR=../lorenzetti-files)
  if(LORENZETTI_FILES_LOCAL_DIR AND EXISTS "${LORENZETTI_FILES_LOCAL_DIR}/${github_path}")
    message(STATUS "[gaugi_download] Copying local: ${LORENZETTI_FILES_LOCAL_DIR}/${github_path} -> data/${_pkg}/${filename}")
    configure_file("${LORENZETTI_FILES_LOCAL_DIR}/${github_path}" "${_dest}" COPYONLY)
    return()
  endif()

  # Monta URL final (aceita URL absoluta ou caminho relativo no lorenzetti-files)
  if(github_path MATCHES "^https?://")
    set(_url "${github_path}")
  else()
    set(_url "${LORENZETTI_FILES_BASE_URL}/${github_path}")
  endif()

  message(STATUS "[gaugi_download] Downloading ${_url} -> data/${_pkg}/${filename}")
  file(DOWNLOAD
    "${_url}"
    "${_dest}"
    STATUS _dl_status
    TLS_VERIFY ON
    SHOW_PROGRESS
  )
  list(GET _dl_status 0 _status_code)
  list(GET _dl_status 1 _status_msg)
  if(NOT _status_code EQUAL 0)
    file(REMOVE "${_dest}")
    message(FATAL_ERROR "[gaugi_download] Failed to download '${_url}' to '${_dest}': (${_status_code}) ${_status_msg}")
  endif()
endfunction(gaugi_download)
```

##### 8.3. Uso de `gaugi_download()` no `CMakeLists.txt` de cada pacote

```cmake
# geometry/GALTIC/CMakeLists.txt
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python GALTIC)
gaugi_install_scripts_modules(${CMAKE_CURRENT_SOURCE_DIR}/scripts GALTIC)

# Baixa automaticamente para build/data/GALTIC/<arquivo>
gaugi_download(galtic_v1_geometry.json  geometry/GALTIC/galtic_v1_geometry.json)
gaugi_download(galtic_v2_geometry.json  geometry/GALTIC/galtic_v2_geometry.json)
gaugi_download(pulseLar.dat             calorimeter/pulses/pulseLar.dat)
gaugi_download(pulseTile.dat            calorimeter/pulses/pulseTile.dat)
```

```cmake
# geometry/ATLAS/CMakeLists.txt
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python ATLAS)
gaugi_install_scripts_modules(${CMAKE_CURRENT_SOURCE_DIR}/scripts ATLAS)

# Baixa automaticamente para build/data/ATLAS/<arquivo>
gaugi_download(atlas_geometry.json                       geometry/ATLAS/atlas_geometry.json)
gaugi_download(EmecTables-ATLAS-P2-RUN4-01-01-00.csv     geometry/ATLAS/EmecTables-ATLAS-P2-RUN4-01-01-00.csv)
gaugi_download(HVEMECMap_v02.dat                         geometry/ATLAS/HVEMECMap_v02.dat)
gaugi_download(LArFCalElectrodes-06.csv                  geometry/ATLAS/LArFCalElectrodes-06.csv)
gaugi_download(pulseLar.dat                              calorimeter/pulses/pulseLar.dat)
gaugi_download(pulseTile.dat                             calorimeter/pulses/pulseTile.dat)
```

```cmake
# kernel/GeoKernel/CMakeLists.txt
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python GeoKernel)
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python/visualizer visualizer)
gaugi_install_scripts_modules(${CMAKE_CURRENT_SOURCE_DIR}/scripts visualizer_trf.py)

# Baixa automaticamente para build/data/GeoKernel/<arquivo>
gaugi_download(pulseLar.dat   calorimeter/pulses/pulseLar.dat)
gaugi_download(pulseTile.dat  calorimeter/pulses/pulseTile.dat)
```

```cmake
# kernel/GenKernel/CMakeLists.txt
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python GenKernel)

# Baixa automaticamente para build/data/GenKernel/<arquivo> (ou 3º arg 'evtgen' p/ compatibilidade)
gaugi_download(jet_config.cmnd              generator/pythia8/jet_config.cmnd              GenKernel)
gaugi_download(llp_config.cmnd              generator/pythia8/llp_config.cmnd              GenKernel)
gaugi_download(minbias_config.cmnd          generator/pythia8/minbias_config.cmnd          GenKernel)
gaugi_download(minbias_jet_config.cmnd      generator/pythia8/minbias_jet_config.cmnd      GenKernel)
gaugi_download(minbias_zee_config.cmnd      generator/pythia8/minbias_zee_config.cmnd      GenKernel)
gaugi_download(single_particle_config.cmnd  generator/pythia8/single_particle_config.cmnd  GenKernel)
gaugi_download(zee_config.cmnd              generator/pythia8/zee_config.cmnd              GenKernel)
```

##### 8.4. Base única `LORENZETTI_DATA_DIR` em `lzt_setup.sh` e helper central em Python

1. Em `kernel/GaugiKernel/cmake/lzt_setup.sh`:
```bash
export LORENZETTI_DATA_DIR=$PWD/data
export LORENZETTI_GALTIC_DATA_DIR=$LORENZETTI_DATA_DIR/GALTIC
export LORENZETTI_ATLAS_DATA_DIR=$LORENZETTI_DATA_DIR/ATLAS
export LORENZETTI_GEOKERNEL_DATA_DIR=$LORENZETTI_DATA_DIR/GeoKernel
export LORENZETTI_GEOMETRY_DATA_DIR=$LORENZETTI_DATA_DIR/GeoKernel
export LORENZETTI_EVTGEN_DATA_DIR=$LORENZETTI_DATA_DIR/GenKernel
```

2. Novo módulo utilitário `kernel/GaugiKernel/python/DataPath.py` (usado por `GALTIC`, `ATLAS`, `GeoKernel` e `CaloHitFlags`), sempre usando `build/data/<Package>/<Filename>` como base:
```python
# kernel/GaugiKernel/python/DataPath.py
from pathlib import Path
from typing import Optional
import os

__all__ = ["get_data_root", "get_package_data_dir", "get_data_file"]


def get_data_root() -> str:
    """Returns the base build/data directory (LORENZETTI_DATA_DIR)."""
    env_dir = os.environ.get("LORENZETTI_DATA_DIR")
    if env_dir and os.path.isdir(env_dir):
        return os.path.abspath(env_dir)

    # Fallback para <repo>/build/data quando executado sem lzt_setup.sh (ex: testes unitários)
    repo_root = Path(__file__).resolve().parents[3]
    build_data = repo_root / "build" / "data"
    if build_data.is_dir():
        return str(build_data)
    return str(build_data)


def get_package_data_dir(Package: str) -> str:
    """Returns build/data/<Package>."""
    return os.path.join(get_data_root(), Package)


def get_data_file(Package: str, Filename: str, MustExist: bool = False) -> str:
    """
    Resolves a configuration/data file under build/data/<Package>/<Filename>.
    If Filename is already an existing absolute/relative path, returns it directly.
    """
    if not Filename:
        return ""
    if os.path.isfile(Filename):
        return os.path.abspath(Filename)

    basename = os.path.basename(Filename)
    candidates = [
        os.path.join(get_package_data_dir(Package), Filename),
        os.path.join(get_package_data_dir(Package), basename),
        os.path.join(get_package_data_dir("GeoKernel"), basename),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return os.path.abspath(path)

    default_path = os.path.join(get_package_data_dir(Package), Filename)
    if MustExist:
        raise FileNotFoundError(
            f"Data file '{Filename}' not found for package '{Package}' under '{get_data_root()}'. "
            f"Run 'cmake' / 'make' to download assets via gaugi_download()."
        )
    return default_path
```

3. Nos JSONs (`galtic_v1_geometry.json`, `galtic_v2_geometry.json`, `atlas_geometry.json`) e em `GalticCfg_v1.py` / `GalticCfg_v2.py`:
   - Armazenar **apenas o nome relativo** (`"shaper": "pulseLar.dat"` ou `"pulseTile.dat"`), **nunca** caminhos absolutos específicos de máquina!
   - Em `CaloSamplingLayer.Shaper`, resolver dinamicamente com `get_data_file(Package="GALTIC", Filename=self.PulseFile)` → retorna sempre `build/data/GALTIC/pulseLar.dat` (ou `build/data/GeoKernel/pulseLar.dat`).
   - Em `GalticDetectorConstruction._default_geo_file(Version)`: usar `get_data_file(Package="GALTIC", Filename=f"galtic_v{Version}_geometry.json")` → retorna sempre `build/data/GALTIC/galtic_v1_geometry.json` (`Version=1`) ou `build/data/GALTIC/galtic_v2_geometry.json` (`Version=2`).
   - Em `geometry/GALTIC/scripts/generate_galtic_geometry.py`: gerar ambos `galtic_v1_geometry.json` (`Version=1`) e `galtic_v2_geometry.json` (`Version=2`) com destino configurável (`--output-dir`, podendo exportar direto para `../lorenzetti-files/geometry/GALTIC/` para commit no repositório de arquivos!).

---
