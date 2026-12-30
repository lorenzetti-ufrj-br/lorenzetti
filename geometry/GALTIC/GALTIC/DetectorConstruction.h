#ifndef GALTIC_DetectorConstruction_h
#define GALTIC_DetectorConstruction_h

#include "GaugiKernel/MsgStream.h"
#include "GaugiKernel/Property.h"
#include "MagField/MagFieldBuilder.h"
#include "G4VUserDetectorConstruction.hh"
#include "G4Material.hh"
#include "G4ThreeVector.hh"
#include "G4Region.hh"
#include "globals.hh"
#include "G4Cache.hh"


//enum Plates{
//    Horizontal       = 0,
//    Vertical         = 1,
//};

class G4VPhysicalVolume;

namespace GALTIC {

class DetectorConstruction : public G4VUserDetectorConstruction, public MsgService, public Gaugi::PropertyService
{
  public:


    struct PolyconePlanes {
      std::vector<double> z;
      std::vector<double> rmin;
      std::vector<double> rmax;
    };

    struct Volume{
      std::string name;
      int plates; // 0: Horizontal, 1: Vertical, 2: Polycone
      std::string absorberMaterial;
      std::string gapMaterial;
      int nofLayers;
      double absoThickness;
      double gapThickness;
      double rMin;
      double rMax;
      double zSize;
      double x;
      double y;
      double z;

      PolyconePlanes polyconePlanes;

      double electronCut;
      double positronCut;
      double gammaCut;
      double photonCut;
    };

    DetectorConstruction(std::string);
    virtual ~DetectorConstruction();
    virtual G4VPhysicalVolume* Construct();
    virtual void ConstructSDandField();

    // get methods
    const G4VPhysicalVolume* GetAbsorberPV() const;
    const G4VPhysicalVolume* GetGapPV() const;

    bool LoadGeometryFile(const std::string& filepath);

  private:

    std::vector<Volume> m_volumes;

    // methods
    void DefineMaterials();
    
    G4VPhysicalVolume* DefineVolumes();


    void CreateHorizontalPlates(  G4LogicalVolume *worldLV, 
                                  std::string name,  
                                  G4Material *defaltMaterial,
                                  G4Material *absorberMaterial,
                                  G4Material *gapMaterial,
                                  int nofLayers,
                                  double absoThickness,
                                  double gapThickness,
                                  double calorRmin,
                                  double calorZ,
                                  const G4ThreeVector &center_pos,
                                  G4Region* region);

    void CreateVerticalPlates(  G4LogicalVolume *worldLV, 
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
                                G4Region *region);

    void CreatePolycone( G4LogicalVolume *worldLV,
                         const Volume& vol,
                         G4Material *material,
                         G4Region *region );

    G4Region* GetRegion( std::string name );


    bool m_checkOverlaps; // option to activate checking of volumes overlaps
    bool m_cutOnPhi;
    int m_outputLevel;
    std::string m_geometryFile;

    bool m_enableMagneticField;
    bool m_hasJsonMagneticField;
    std::string m_magFieldVolumeName;
    MagField::FieldConfig m_magField;
};

} // namespace GALTIC

#endif

