#include "MagField/MagFieldBuilder.h"
#include "MagField/AtlasMagneticField.h"
#include "MagField/G4AtlasRK4.h"
#include "MagField/SwitchingFieldManager.h"
#include "MagField/TightMuonSteppingFieldManager.h"

#include "G4AutoDelete.hh"
#include "G4ChordFinder.hh"
#include "G4FieldManager.hh"
#include "G4IntegrationDriver.hh"
#include "G4LogicalVolume.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4Mag_UsualEqRhs.hh"
#include "G4SystemOfUnits.hh"
#include "G4TransportationManager.hh"

#include <cmath>
#include <iostream>
#include <map>
#include <memory>
#include <mutex>
#include <stdexcept>

namespace MagField {

namespace {

class AtlasCaloBoundedField : public G4MagneticField
{
public:
  AtlasCaloBoundedField(G4MagneticField* field, double rMax, double zMax)
    : m_field(field), m_r2(rMax * rMax), m_zMax(zMax) {}

  void GetFieldValue(const double* point, double* b) const override
  {
    if (point[0] * point[0] + point[1] * point[1] > m_r2 || std::fabs(point[2]) > m_zMax) {
      b[0] = b[1] = b[2] = 0.0;
      return;
    }
    m_field->GetFieldValue(point, b);
  }

private:
  G4MagneticField* m_field;
  double m_r2;
  double m_zMax;
};

void attachAtlasFieldMap(const FieldConfig& cfg,
                         const std::vector<G4LogicalVolume*>& tightEnvelopes)
{
  static std::mutex mapMutex;
  static std::map<std::string, std::shared_ptr<MagField::AtlasFieldMap>> mapCache;

  if (cfg.atlasFieldMap.empty()) {
    throw std::runtime_error(
        "MagFieldMode=ATLAS_MAP requires a valid AtlasFieldMap ROOT file path.");
  }

  std::shared_ptr<MagField::AtlasFieldMap> fieldMap;
  {
    std::lock_guard<std::mutex> lock(mapMutex);
    auto it = mapCache.find(cfg.atlasFieldMap);
    if (it == mapCache.end()) {
      auto loaded = AtlasMagneticField::loadMap(cfg.atlasFieldMap, 7730.0, 20400.0);
      if (!loaded) {
        throw std::runtime_error("Cannot load ATLAS magnetic field map: " + cfg.atlasFieldMap);
      }
      it = mapCache.emplace(cfg.atlasFieldMap, std::move(loaded)).first;
    }
    fieldMap = it->second;
  }

  auto* atlasField = new AtlasMagneticField(fieldMap.get(), 1.0, 1.0);
  G4AutoDelete::Register(atlasField);

  G4MagneticField* field = atlasField;
  if (!cfg.atlasFullField) {
    field = new AtlasCaloBoundedField(atlasField, 3860.0 * mm, 6780.5 * mm);
    G4AutoDelete::Register(field);
  }

  const G4double minStep = 1.0e-2 * mm;
  auto driverFor = [&](G4MagneticField* f) -> G4VIntegrationDriver* {
    auto* eq = new G4Mag_UsualEqRhs(f);
    auto* stepper = new G4AtlasRK4(eq);
    return new G4IntegrationDriver<G4AtlasRK4>(minStep, stepper, stepper->GetNumberOfVariables());
  };

  auto* transport = G4TransportationManager::GetTransportationManager();
  auto* global = new TightMuonSteppingFieldManager();
  transport->SetFieldManager(global);
  global->SetDetectorField(field);
  global->CreateChordFinder(field);
  global->GetChordFinder()->SetIntegrationDriver(driverFor(field));

  for (auto* lv : tightEnvelopes) {
    if (!lv) continue;
    auto* fm = new G4FieldManager();
    fm->SetDetectorField(field);
    fm->CreateChordFinder(field);
    fm->SetDeltaOneStep(0.0001 * mm);
    fm->SetDeltaIntersection(0.00001 * mm);
    fm->SetMinimumEpsilonStep(0.00001);
    fm->SetMaximumEpsilonStep(0.001);
    fm->CreateChordFinder(field);
    fm->GetChordFinder()->SetIntegrationDriver(driverFor(field));
    lv->SetFieldManager(fm, true);
  }

  if (cfg.atlasFullField) {
    int n = 0;
    for (auto* lv : *G4LogicalVolumeStore::GetInstance()) {
      const std::string name = lv->GetName();
      if (name != "LAr::EMB1" && name != "LAr::EMB2" && name != "LAr::EMB3") continue;
      auto* fm = new SwitchingFieldManager(field);
      fm->CreateChordFinder(field);
      fm->SetDeltaOneStep(0.000001 * mm);
      fm->SetDeltaIntersection(0.00000002 * mm);
      fm->SetMinimumEpsilonStep(0.000001);
      fm->SetMaximumEpsilonStep(0.0000009);
      fm->CreateChordFinder(field);
      fm->GetChordFinder()->SetIntegrationDriver(driverFor(field));
      lv->SetFieldManager(fm, true);
      ++n;
    }
    if (!n) {
      throw std::runtime_error(
          "AtlasFullField: no LAr::EMB1-3 logical volumes found for SwitchingFieldManager.");
    }
  }
}

} // namespace

void attachMagneticField(const FieldConfig& cfg,
                         const std::vector<G4LogicalVolume*>& tightEnvelopes)
{
  if (cfg.mode.empty() || cfg.mode == "NONE") {
    return;
  }
  if (cfg.mode == "SOLENOID") {
    FiniteSolenoidField::attachToGlobalManager(cfg.solenoid);
    return;
  }
  if (cfg.mode == "ATLAS_MAP") {
    attachAtlasFieldMap(cfg, tightEnvelopes);
    return;
  }
  throw std::runtime_error("Unsupported MagFieldMode: '" + cfg.mode +
                           "'. Expected 'NONE', 'SOLENOID', or 'ATLAS_MAP'.");
}

} // namespace MagField
