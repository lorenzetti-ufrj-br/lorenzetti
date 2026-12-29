#ifndef G4SimulationSettings_h
#define G4SimulationSettings_h

#include <string>
#include <vector>

/**
 * @struct G4SimulationSettings
 * @brief Shared Geant4 action and variance-reduction settings populated by RunManager
 *        (and geometry-specific volume prefixes) before the event loop starts, and
 *        read concurrently by worker threads in StackingAction and SteppingAction.
 */
struct G4SimulationSettings
{
  bool killNeutrinos          = false;
  bool killLowEnergyPhotons   = false; // gamma < 50 eV
  bool neutronRussianRoulette = false; // neutron E_kin < 2 MeV, survival 1/10, weight 10
  bool photonRussianRoulette  = false; // gamma E_kin < 0.5 MeV in larTreeVolumes, survival 1/10, weight 10
  int  maxTrackSteps          = 0;     // 0 = disabled; looper killer threshold
  int  printSteps             = 0;     // diagnostic steps printed before killing looper

  /// Prefixes of logical volumes in the LAr tree where photon Russian roulette applies (ATLAS).
  std::vector<std::string> larTreeVolumes;

  bool needsStackingAction() const
  {
    return killNeutrinos || killLowEnergyPhotons || neutronRussianRoulette || photonRussianRoulette;
  }

  static G4SimulationSettings& instance()
  {
    static G4SimulationSettings s;
    return s;
  }
};

#endif
