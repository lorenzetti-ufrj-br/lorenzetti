#ifndef MagField_MagFieldBuilder_h
#define MagField_MagFieldBuilder_h

#include "MagField/FiniteSolenoidField.h"
#include <string>
#include <vector>

class G4LogicalVolume;

namespace MagField {

/**
 * @struct FieldConfig
 * @brief Unified magnetic field configuration shared across GALTIC and ATLAS detectors.
 *
 * mode:
 *  - "NONE":      No magnetic field.
 *  - "SOLENOID":  FiniteSolenoidField (exact Biot-Savart R-Z table with fringe field and return flux).
 *  - "ATLAS_MAP": Full 3D ATLAS field map loaded from a ROOT file (AtlasFieldMap).
 */
struct FieldConfig {
  std::string    mode          = "NONE";
  SolenoidConfig solenoid;
  std::string    atlasFieldMap = "";
  bool           atlasFullField = false;
};

/**
 * @brief Attaches the configured magnetic field to Geant4 for the calling worker thread.
 *
 * @param cfg             Field configuration (mode + solenoid or ATLAS map parameters).
 * @param tightEnvelopes  Optional logical volumes (e.g. BeamPipe, ITk envelopes in ATLAS v1)
 *                        that receive dedicated high-precision field managers in ATLAS_MAP mode.
 */
void attachMagneticField(const FieldConfig& cfg,
                         const std::vector<G4LogicalVolume*>& tightEnvelopes = {});

} // namespace MagField

#endif
