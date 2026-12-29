"""
G4Flags module.

Provides dataclass-based steering flags for Geant4 physics list selection,
neutron time cut, variance-reduction stacking actions, and stepping controls.
Applies to both GALTIC and ATLAS simulations.
"""

from dataclasses import dataclass
from typing import Optional

from GaugiKernel import JobFlags
from GeoKernel.DetectorFlags import DetectorType

__all__ = ["G4Flags"]


@dataclass(init=False)
class G4Flags(JobFlags):
    """Steering flags for Geant4 physics and user-action optimizations."""

    # Geant4 physics list ('FTFP_BERT' or 'FTFP_BERT_ATL')
    PhysicsList: str = "FTFP_BERT"

    # Maximum time in nanoseconds to track slow neutrons before killing them (0 = Geant4 default 10 us)
    NeutronTimeCut: Optional[float] = None

    # Kill all neutrinos (nu_e, nu_mu, nu_tau) in StackingAction
    KillNeutrinos: Optional[bool] = None

    # Kill photons below 50 eV in StackingAction
    KillLowEnergyPhotons: Optional[bool] = None

    # Neutron Russian roulette (E_kin < 2 MeV, survival 1/10, weight 10)
    NeutronRussianRoulette: Optional[bool] = None

    # Photon Russian roulette in LAr tree volumes (E_kin < 0.5 MeV, survival 1/10, weight 10)
    PhotonRussianRoulette: Optional[bool] = None

    # Looper killer maximum step count per track (0 = disabled; Athena default 1_000_000)
    MaxTrackSteps: Optional[int] = None

    # Number of diagnostic steps logged after MaxTrackSteps before killing the looper (Athena default 100)
    PrintSteps: Optional[int] = None

    # Optional override for detector-declared fast simulation requirement
    FastSimulation: Optional[bool] = None

    # Optional override for ATLAS Geant4 production profile (FTFP_BERT_ATL, 1 mm cuts, GeneralProcess)
    AtlasG4: Optional[bool] = None

    @classmethod
    def apply_defaults(cls, Detector: DetectorType = DetectorType.GALTIC) -> None:
        """Applies detector-aware Geant4 simulation defaults."""
        is_atlas = DetectorType.fromstring(Detector) == DetectorType.ATLAS
        if cls.NeutronTimeCut is None:
            # 150 ns for ATLAS (Athena); 200 ns for GALTIC to cover Tile up to BC=+7 (187.5 ns)
            cls.NeutronTimeCut = 150.0 if is_atlas else 200.0
        if cls.KillNeutrinos is None:
            cls.KillNeutrinos = True
        if cls.KillLowEnergyPhotons is None:
            cls.KillLowEnergyPhotons = True
        if cls.NeutronRussianRoulette is None:
            cls.NeutronRussianRoulette = True
        if cls.PhotonRussianRoulette is None:
            cls.PhotonRussianRoulette = is_atlas
        if cls.MaxTrackSteps is None:
            cls.MaxTrackSteps = 1000000
        if cls.PrintSteps is None:
            cls.PrintSteps = 100
