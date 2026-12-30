#include "GALTIC/DetectorConstruction.h"
#include "G4Material.hh"
#include "G4NistManager.hh"
#include "G4Box.hh"
#include "G4Tubs.hh"
#include "G4Polycone.hh"
#include "G4LogicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4PVReplica.hh"
#include "G4ProductionCuts.hh"
#include "G4GeometryManager.hh"
#include "G4PhysicalVolumeStore.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4SolidStore.hh"
#include "G4VisAttributes.hh"
#include "G4Colour.hh"
#include "G4PhysicalConstants.hh"
#include "G4SystemOfUnits.hh"
#include "G4RegionStore.hh"
#include "GALTIC/json.hpp"
#include <fstream>
#include <string>
#include <sstream>

namespace{
template <typename T> int sign(T val) {
    return (T(0) < val) - (val < T(0));
}
}

namespace GALTIC {


/**
 * @class DetectorConstruction
 * @brief Defines the full detector geometry for the simulation.
 * 
 * This class implements the G4VUserDetectorConstruction interface to build the 
 * Lorenzetti detector (calorimeters) using Geant4 geometry primitives.
 * It manages materials, logical volumes, and placements for both horizontal 
 * and vertical calorimeter plates.
 * 
 * Properties:
 * - EnableMagneticField: Master switch to activate the magnetic field declared on DM::Solenoid.
 * - CutOnPhi: Restrict the detector to a phi wedge (used for debugging/visualization).
 */
DetectorConstruction::DetectorConstruction(std::string name)
 : 
  IMsgService(name), 
   G4VUserDetectorConstruction(),
   m_checkOverlaps(true),
   m_hasJsonMagneticField(false)
{
  declareProperty( "EnableMagneticField" , m_enableMagneticField = false   );
  declareProperty( "CutOnPhi"            , m_cutOnPhi=false                );
  declareProperty( "OutputLevel"         , m_outputLevel=0                 ); 
  declareProperty( "GeometryFile"        , m_geometryFile=""               );
}


DetectorConstruction::~DetectorConstruction()
{;}



bool DetectorConstruction::LoadGeometryFile(const std::string& filepath)
{
  std::ifstream f(filepath);
  if (!f.is_open()) {
    MSG_ERROR("Cannot open geometry file: " << filepath);
    return false;
  }
  try {
    nlohmann::json j;
    f >> j;
    if (!j.contains("volumes") || !j["volumes"].is_array()) {
      MSG_ERROR("Geometry file has no valid 'volumes' array: " << filepath);
      return false;
    }
    m_volumes.clear();
    m_hasJsonMagneticField = false;
    m_magFieldVolumeName.clear();
    m_magField.mode = "NONE";
    for (const auto& vol : j["volumes"]) {
      Volume v;
      v.name = vol.value("name", "");
      std::string platesStr = vol.value("plates", "Horizontal");
      if (platesStr == "Vertical") v.plates = 1;
      else if (platesStr == "Polycone") v.plates = 2;
      else v.plates = 0;

      if (vol.contains("materials")) {
        v.absorberMaterial = vol["materials"].value("absorber", "");
        v.gapMaterial = vol["materials"].value("gap", "");
      } else {
        v.absorberMaterial = "";
        v.gapMaterial = "";
      }
      if (vol.contains("geometry")) {
        const auto& geom = vol["geometry"];
        v.nofLayers = geom.value("nof_layers", 1);
        v.absoThickness = geom.value("absorber_thickness", 1.0);
        v.gapThickness = geom.value("gap_thickness", 1.0);
        v.rMin = geom.value("rmin", 0.0);
        v.rMax = geom.value("rmax", 0.0);
        v.zSize = geom.value("z_size", 0.0);
        if (geom.contains("center") && geom["center"].is_array() && geom["center"].size() >= 3) {
          v.x = geom["center"][0].get<double>();
          v.y = geom["center"][1].get<double>();
          v.z = geom["center"][2].get<double>();
        } else {
          v.x = v.y = v.z = 0.0;
        }
      } else {
        v.nofLayers = 1;
        v.absoThickness = v.gapThickness = 1.0;
        v.rMin = v.rMax = v.zSize = 0.0;
        v.x = v.y = v.z = 0.0;
      }
      if (v.plates == 2 && vol.contains("polycone")) {
        const auto& pcon = vol["polycone"];
        if (pcon.contains("z") && pcon["z"].is_array()) {
          for (const auto& val : pcon["z"]) v.polyconePlanes.z.push_back(val.get<double>() * mm);
        }
        if (pcon.contains("rmin") && pcon["rmin"].is_array()) {
          for (const auto& val : pcon["rmin"]) v.polyconePlanes.rmin.push_back(val.get<double>() * mm);
        }
        if (pcon.contains("rmax") && pcon["rmax"].is_array()) {
          for (const auto& val : pcon["rmax"]) v.polyconePlanes.rmax.push_back(val.get<double>() * mm);
        }
      }
      if (vol.contains("cuts")) {
        const auto& cuts = vol["cuts"];
        v.electronCut = cuts.value("electron", 1.0);
        v.positronCut = cuts.value("positron", 1.0);
        v.gammaCut = cuts.value("gamma", 1.0);
        v.photonCut = cuts.value("proton", 1.0);
      } else {
        v.electronCut = v.positronCut = v.gammaCut = v.photonCut = 1.0;
      }
      if (vol.contains("magnetic_field") && vol["magnetic_field"].is_object()) {
        const auto& mf = vol["magnetic_field"];
        m_hasJsonMagneticField = true;
        m_magFieldVolumeName = v.name;
        m_magField.mode = mf.value("type", "SOLENOID");
        m_magField.solenoid.fieldBz = mf.value("bz", 2.0);
        m_magField.solenoid.solenoidRIn = v.rMin;
        m_magField.solenoid.solenoidROut = v.rMax;
        m_magField.solenoid.solenoidHalfZ = v.zSize / 2.0;
        m_magField.solenoid.fieldRMax = mf.value("field_r_max", 4500.0);
        m_magField.solenoid.fieldZMax = mf.value("field_z_max", 6500.0);
      }
      m_volumes.push_back(v);
    }
    MSG_INFO("Successfully loaded " << m_volumes.size() << " volumes from " << filepath);
    return true;
  } catch (const std::exception& e) {
    MSG_ERROR("Error parsing geometry file " << filepath << ": " << e.what());
    return false;
  }
}



G4VPhysicalVolume* DetectorConstruction::Construct()
{
  if (m_volumes.empty()) {
    if (!m_geometryFile.empty()) {
      MSG_INFO("Loading geometry directly from file: " << m_geometryFile);
      if (!LoadGeometryFile(m_geometryFile)) {
        MSG_FATAL("Failed to load geometry file: " << m_geometryFile);
      }
    } else {
      MSG_FATAL("No geometry file specified for GALTIC DetectorConstruction and no volumes loaded!");
    }
  }

  // Define materials
  DefineMaterials();
  // Define volumes

  G4Material* defaultMaterial  = G4Material::GetMaterial("G4_AIR");

  //
  // World
  //
  G4VSolid* worldS = new G4Tubs( "World",     // its name
                                 0,           // R min
                                 6*m,         // R max
                                 10*m,        // Z max
                                 0*deg,       // phi_min
                                 (!m_cutOnPhi)?(360*deg):(235*deg)      // phi_max
                                 );

  G4LogicalVolume* worldLV = new G4LogicalVolume(
                                 worldS,           // its solid
                                 defaultMaterial,  // its material
                                 "World");         // its name

  G4VPhysicalVolume* worldPV = new G4PVPlacement(
                 0,                // no rotation
                 G4ThreeVector(),  // at (0,0,0)
                 worldLV,          // its logical volume
                 "World",          // its name
                 0,                // its mother  volume
                 false,            // no boolean operation
                 0,                // copy number
                 m_checkOverlaps);  // checking overlaps

  

  for (auto &volume : m_volumes){

    MSG_INFO( "Creating Volume with name " << volume.name );

    if(volume.plates == 0){ //Plates::Horizontal){

      auto region = GetRegion(volume.name);


      // Create a region
      CreateHorizontalPlates( worldLV,
                    volume.name,
                    defaultMaterial, // default
                    G4Material::GetMaterial(volume.absorberMaterial), // absorber
                    G4Material::GetMaterial(volume.gapMaterial), // gap
                    volume.nofLayers, // ATLAS-like
                    volume.absoThickness, // abso
                    volume.gapThickness, // gap
                    volume.rMin, // start radio,
                    volume.zSize ,// z
                    G4ThreeVector(volume.x,volume.y,volume.z),
                    region );
      G4ProductionCuts* cuts=new G4ProductionCuts();
      cuts->SetProductionCut(volume.gammaCut,"gamma");
      cuts->SetProductionCut(volume.electronCut,"e-");
      cuts->SetProductionCut(volume.positronCut,"e+");
      cuts->SetProductionCut(volume.photonCut,"proton");
      // assign cuts to the region and return succesfully
      region->SetProductionCuts(cuts);
      
    }else if (volume.plates == 1){ //Plates::Vertical){

      auto region = GetRegion(volume.name);
      // Create a region
      CreateVerticalPlates( worldLV,
                    volume.name,
                    defaultMaterial, // default
                    G4Material::GetMaterial(volume.absorberMaterial), // absorber
                    G4Material::GetMaterial(volume.gapMaterial), // gap
                    volume.nofLayers, // ATLAS-like
                    volume.absoThickness, // abso
                    volume.gapThickness, // gap
                    volume.rMin, // start radio,
                    volume.rMax,
                    volume.zSize ,// z
                    G4ThreeVector(volume.x,volume.y,volume.z),
                    region );


      G4ProductionCuts* cuts=new G4ProductionCuts();
      cuts->SetProductionCut(volume.gammaCut,"gamma");
      cuts->SetProductionCut(volume.electronCut,"e-");
      cuts->SetProductionCut(volume.positronCut,"e+");
      cuts->SetProductionCut(volume.photonCut,"proton");
      // assign cuts to the region and return succesfully
      region->SetProductionCuts(cuts);

    }else if (volume.plates == 2){ //Plates::Polycone
      auto region = GetRegion(volume.name);
      CreatePolycone( worldLV,
                      volume,
                      G4Material::GetMaterial(volume.absorberMaterial),
                      region );
      G4ProductionCuts* cuts=new G4ProductionCuts();
      cuts->SetProductionCut(volume.gammaCut,"gamma");
      cuts->SetProductionCut(volume.electronCut,"e-");
      cuts->SetProductionCut(volume.positronCut,"e+");
      cuts->SetProductionCut(volume.photonCut,"proton");
      region->SetProductionCuts(cuts);

    }else{
      MSG_FATAL("Volume type is not recognize. Abort!");
    }
  }// Loop over volumes

  return worldPV;
}


void DetectorConstruction::DefineMaterials()
{
  // Lead material defined using NIST Manager
  G4NistManager* nistManager = G4NistManager::Instance();
  nistManager->FindOrBuildMaterial("G4_AIR");
  nistManager->FindOrBuildMaterial("G4_Cu");
  nistManager->FindOrBuildMaterial("G4_Pb");
  nistManager->FindOrBuildMaterial("G4_Fe");
  nistManager->FindOrBuildMaterial("G4_Al");
  nistManager->FindOrBuildMaterial("G4_W");
  nistManager->FindOrBuildMaterial("G4_Si");
  nistManager->FindOrBuildMaterial("G4_CESIUM_IODIDE");
  nistManager->FindOrBuildMaterial("G4_PLASTIC_SC_VINYLTOLUENE");
  nistManager->FindOrBuildMaterial("PLASTIC SCINTILLATOR");
  G4Element* elH = new G4Element("Hydrogen", "H", 1., 1.0079 * g/mole);
  G4Element* elC = new G4Element("Carbon", "C", 6., 12.011 * g/mole);
  G4Material* scinti = new G4Material("PLASTIC SCINTILLATOR", 1.032 * g/cm3, 2); // Organic plastic scintillator, polystyrene
  scinti->AddElement(elH, 8.5*perCent);
  scinti->AddElement(elC, 91.5*perCent);
  if (!G4Material::GetMaterial("G4_PLASTIC_SC_VINYLTOLUENE", false)) {
    new G4Material("G4_PLASTIC_SC_VINYLTOLUENE", 1.032 * g/cm3, scinti);
  }
  if (!G4Material::GetMaterial("Scintillator", false)) {
    new G4Material("Scintillator", 1.032 * g/cm3, scinti);
  }

  // Liquid argon material
  G4double a;  // mass of a mole;
  G4double z;  // z=mean number of protons;
  G4double density;
  // The argon by NIST Manager is a gas with a different density
  new G4Material("liquidArgon", z=18., a= 39.95*g/mole, density= 1.390*g/cm3);

  // Vacuum
  new G4Material("Vacuum", z=1., a=1.01*g/mole,density= universe_mean_density,kStateGas, 2.73*kelvin, 3.e-18*pascal);

  // Print materials
  G4cout << *(G4Material::GetMaterialTable()) << G4endl;
}







/**
 * @brief Constructs the horizontal plates of a calorimeter module (Barrel).
 * 
 * Creates a "sandwich" structure of absorber, gap, and absorber layers arranged 
 * radially (for cylindrical/barrel geometry).
 * 
 * @param worldLV Mother logical volume.
 * @param name Unique name for the volume.
 * @param defaultMaterial Envelope material (usually G4_AIR).
 * @param absorberMaterial Absorber material (e.g., Pb, Fe).
 * @param gapMaterial Active material (e.g., LAr, Scintillator).
 * @param nofLayers Number of repeating layers.
 * @param absoThickness Thickness of the absorber plate.
 * @param gapThickness Thickness of the active gap.
 * @param calorRmin Inner radius.
 * @param calorZ Total length in Z.
 * @param center_pos Center position (displacement).
 * @param region G4Region associated with this detector part.
 */
void DetectorConstruction::CreateHorizontalPlates(  G4LogicalVolume *worldLV, 
                                                    std::string name,  
                                                    G4Material *defaultMaterial,
                                                    G4Material *absorberMaterial,
                                                    G4Material *gapMaterial,
                                                    int nofLayers,
                                                    double absoThickness,
                                                    double gapThickness,
                                                    double calorRmin,
                                                    double calorZ,
                                                    const G4ThreeVector &center_pos,
                                                    G4Region *region
                                                    ) 

{
  if ( ! defaultMaterial || ! absorberMaterial || ! gapMaterial ) {
    G4ExceptionDescription msg;
    msg << "Cannot retrieve materials already defined.";
    G4Exception("DetectorConstruction::DefineVolumes()", "MyCode0001", FatalException, msg);
  }


  G4double layerThickness=absoThickness+gapThickness; 

  G4VSolid* calorimeterS = new G4Tubs( name,// its name
                                 calorRmin, // R min 1700mm
                                 calorRmin+ nofLayers*layerThickness, // R max 48cm+1700mm
                                 calorZ/2,    // Z max, +250cm
                                 0*deg,     // phi_min
                                 (!m_cutOnPhi)?(360*deg):(235*deg)    // phi_max
                                 ) ;




  G4LogicalVolume* calorLV = new G4LogicalVolume( calorimeterS,     // its solid
                                                  defaultMaterial,  // its material
                                                  name);   // its name
  new G4PVPlacement(
                 0,                 // no rotation
                 center_pos,        // at (0,0,0)
                 calorLV,           // its logical volume
                 name,              // its name
                 worldLV,           // its mother  volume
                 false,             // no boolean operation
                 0,                 // copy number
                 m_checkOverlaps);  // checking overlaps
  
  region->AddRootLogicalVolume(calorLV);



  for (G4int layer=0; layer < nofLayers; ++layer){

    G4VSolid* layerS = new G4Tubs(name+ "_Layer",// its name
                                 calorRmin + layer*layerThickness,        // R min 1700mm
                                 calorRmin + (layer+1)*layerThickness,   // R max 48cm+1700mm
                                 calorZ/2,            // Z max, +250cm
                                 0*deg,             // phi_min
                                 (!m_cutOnPhi)?(360*deg):(235*deg)            // phi_max
                                 ) ;

    G4LogicalVolume* layerLV = new G4LogicalVolume(
                                                  layerS,           // its solid
                                                  defaultMaterial,  // its material
                                                  name+"_Layer");   // its name


    new G4PVPlacement(
                 0,                 // no rotation
                 G4ThreeVector(0,0,0),
                 //center_pos,        // at (0,0,0)
                 layerLV,           // its logical volume
                 name+"_Layer",     // its name
                 calorLV,           // its mother  volume
                 false,             // no boolean operation
                 0,                 // copy number
                 m_checkOverlaps);  // checking overlaps
    


    G4VSolid* absorverS = new G4Tubs( name+"_Abso",// its name
                                 calorRmin + layer*(absoThickness + gapThickness) ,     // R min 1700mm
                                 calorRmin + layer*(absoThickness + gapThickness) + absoThickness,   // R max 48cm+1700mm
                                 calorZ/2,          // Z max, +250cm
                                 0*deg,                 // phi_min
                                 (!m_cutOnPhi)?(360*deg):(235*deg)             // phi_max
                                 ) ;

    G4LogicalVolume* absorverLV = new G4LogicalVolume(
                                                  absorverS,           // its solid
                                                  absorberMaterial,  // its material
                                                  name+"_Abso");         // its name


    new G4PVPlacement(
                 0,                 // no rotation
                 G4ThreeVector(0,0,0),
                 //center_pos,        // at (0,0,0)
                 absorverLV,        // its logical volume
                 name+"_Abso",      // its name
                 layerLV,           // its mother  volume
                 false,             // no boolean operation
                 0,                 // copy number
                 m_checkOverlaps);  // checking overlaps




    if (gapThickness > 1e-5) {
      G4VSolid* gapS = new G4Tubs( name+"_Gap",// its name
                                   calorRmin + layer*(absoThickness + gapThickness) + absoThickness,   // R min 1700mm
                                   calorRmin + (layer+1)*(absoThickness + gapThickness),   // R max 48cm+1700mm
                                   calorZ/2,          // Z max, +250cm
                                   0*deg,           // phi_min
                                   (!m_cutOnPhi)?(360*deg):(235*deg)          // phi_max
          ); 

      G4LogicalVolume* gapLV = new G4LogicalVolume(
                                                    gapS,           // its solid
                                                    gapMaterial,  // its material
                                                    name+"_Gap");         // its name


      new G4PVPlacement(
                   0,                 // no rotation
                   G4ThreeVector(0,0,0),
                   //center_pos,        // at (0,0,0)
                   gapLV,             // its logical volume
                   name+"_Gap",       // its name
                   layerLV,           // its mother  volume
                   false,             // no boolean operation
                   0,                 // copy number
                   m_checkOverlaps);  // checking overlaps
    }


  }// Loop over calorimeter layers
}


void DetectorConstruction::CreateVerticalPlates(  G4LogicalVolume *worldLV, 
                                                  std::string name,  
                                                  G4Material *defaultMaterial,
                                                  G4Material *absorberMaterial,
                                                  G4Material *gapMaterial,
                                                  int nofLayers,
                                                  double absoThickness,
                                                  double gapThickness,
                                                  double calorRmin,
                                                  double calorRmax,
                                                  double calorZ,
                                                  const G4ThreeVector &center_pos,
                                                  G4Region *region
                                                  ) 
{
  if ( ! defaultMaterial || ! absorberMaterial || ! gapMaterial ) {
    G4ExceptionDescription msg;
    msg << "Cannot retrieve materials already defined.";
    G4Exception("DetectorConstruction::DefineVolumes()", "MyCode0001", FatalException, msg);
  }

  const bool evenNofLayers = !(nofLayers % 2);
  const bool invertOrder = center_pos.z() < 0.;

  G4double layerThickness=absoThickness+gapThickness; 

  G4VSolid* calorimeterS = new G4Tubs( name,// its name
                                 calorRmin,
                                 calorRmax,
                                 calorZ/2, // Size in z
                                 0*deg,     // phi_min
                                 (!m_cutOnPhi)?(360*deg):(235*deg)    // phi_max
                                 ) ;

  G4LogicalVolume* calorLV = new G4LogicalVolume( calorimeterS,     // its solid
                                                  defaultMaterial,  // its material
                                                  name);   // its name


  new G4PVPlacement(
                 0,                 // no rotation
                 center_pos,        // at (0,0,0)
                 calorLV,           // its logical volume
                 name,              // its name
                 worldLV,           // its mother  volume
                 false,             // no boolean operation
                 0,                 // copy number
                 m_checkOverlaps);  // checking overlaps
  
  region->AddRootLogicalVolume(calorLV);

  for (G4int layer=-nofLayers/2; layer <= nofLayers/2; ++layer){
    if ( layer == 0 && evenNofLayers){
      continue;
    }

    G4VSolid* layerS = new G4Tubs(name+ "_Layer",// its name
                                 calorRmin,
                                 calorRmax,
                                 layerThickness/2,
                                 0*deg,
                                 (!m_cutOnPhi)?(360*deg):(235*deg)
                                 );

    G4LogicalVolume* layerLV = new G4LogicalVolume(
                                                  layerS,           // its solid
                                                  defaultMaterial,  // its material
                                                  name+"_Layer");   // its name

    const auto layerLVCenter = G4ThreeVector(0,0,
                   ((invertOrder)?-1.:+1.) * 
                   (sign(-layer)*((evenNofLayers)?0.5:0.) + (layer))
                   *layerThickness // center at with respect to the calorimeter center
                 );

    //G4cout << "Creating layer " << layer << " for: " << layerLVCenter << ". Size: " << layerThickness << std::endl;

    new G4PVPlacement(
                 0,                 // no rotation
                 layerLVCenter,     // center
                 layerLV,           // its logical volume
                 name+"_Layer",     // its name
                 calorLV,           // its mother  volume
                 false,             // no boolean operation
                 0,                 // copy number
                 m_checkOverlaps);  // checking overlaps



    G4VSolid* absorverS = new G4Tubs( name+"_Abso",// its name
                                 calorRmin,     // R min
                                 calorRmax,     // R max
                                 absoThickness/2,  // 
                                 0*deg,         // phi_min
                                 (!m_cutOnPhi)?(360*deg):(235*deg)        // phi_max
                                 ) ;

    G4LogicalVolume* absorverLV = new G4LogicalVolume(
                                                  absorverS,           // its solid
                                                  absorberMaterial,  // its material
                                                  name+"_Abso");         // its name


    new G4PVPlacement(
                 0,                 // no rotation
                 G4ThreeVector(0,0,
                   ((invertOrder)?-1.:+1) * 
                   layerThickness/2
                   + ((invertOrder)?+1.:-1)/2 * 
                    absoThickness
                 ),
                 absorverLV,        // its logical volume
                 name+"_Abso",      // its name
                 layerLV,           // its mother  volume
                 false,             // no boolean operation
                 0,                 // copy number
                 m_checkOverlaps);  // checking overlaps




    if (gapThickness > 1e-5) {
      G4VSolid* gapS = new G4Tubs( name+"_Gap",// its name
                                   calorRmin,   // R max
                                   calorRmax,   // R max
                                   gapThickness/2,   // Z max,
                                   0*deg,           // phi_min
                                   (!m_cutOnPhi)?(360*deg):(235*deg)          // phi_max
          ); 

      G4LogicalVolume* gapLV = new G4LogicalVolume(
                                                    gapS,           // its solid
                                                    gapMaterial,  // its material
                                                    name+"_Gap");         // its name


      new G4PVPlacement(
                   0,                 // no rotation
                   G4ThreeVector(0,0,
                     ((invertOrder)?+1.:-1) * 
                     layerThickness/2
                     + ((invertOrder)?-1.:+1) * 
                      gapThickness/2
                   ),
                   gapLV,             // its logical volume
                   name+"_Gap",       // its name
                   layerLV,           // its mother  volume
                   false,             // no boolean operation
                   0,                 // copy number
                   m_checkOverlaps);  // checking overlaps
    }
  }// Loop over calorimeter layers

}





void DetectorConstruction::ConstructSDandField()
{
  if (!m_enableMagneticField) {
    return;
  }
  if (!m_hasJsonMagneticField) {
    MSG_FATAL("EnableMagneticField=true, but no volume in '"
              << m_geometryFile << "' defines a 'magnetic_field' section (e.g. DM::Solenoid).");
  }
  MSG_INFO("Configuring " << m_magField.mode << " magnetic field from volume '"
           << m_magFieldVolumeName << "' (Bz=" << m_magField.solenoid.fieldBz
           << " T, R=[" << m_magField.solenoid.solenoidRIn << ", "
           << m_magField.solenoid.solenoidROut << "] mm, HalfZ="
           << m_magField.solenoid.solenoidHalfZ << " mm)");
  MagField::attachMagneticField(m_magField);
}



void DetectorConstruction::CreatePolycone(G4LogicalVolume* worldLV,
                                          const Volume& vol,
                                          G4Material* material,
                                          G4Region* region)
{
  if (!material || vol.polyconePlanes.z.size() < 2) return;
  G4double dPhi = (!m_cutOnPhi) ? (360 * deg) : (235 * deg);
  auto* solid = new G4Polycone(vol.name, 0 * deg, dPhi, (G4int)vol.polyconePlanes.z.size(),
                               vol.polyconePlanes.z.data(),
                               vol.polyconePlanes.rmin.data(),
                               vol.polyconePlanes.rmax.data());
  auto* lv = new G4LogicalVolume(solid, material, vol.name);
  new G4PVPlacement(0, G4ThreeVector(vol.x * mm, vol.y * mm, vol.z * mm), lv, vol.name, worldLV, false, 0, m_checkOverlaps);
  region->AddRootLogicalVolume(lv);
}

G4Region* DetectorConstruction::GetRegion( std::string name ){
  auto reg = G4RegionStore::GetInstance()->GetRegion(name, false);
  return reg ? reg : new G4Region(name);
}

} // namespace GALTIC
