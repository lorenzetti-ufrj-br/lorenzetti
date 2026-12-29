#ifndef ATLAS_DetectorConstruction_h
#define ATLAS_DetectorConstruction_h

#include "GaugiKernel/MsgStream.h"
#include "GaugiKernel/Property.h"
#include "MagField/MagFieldBuilder.h"
#include "G4VUserDetectorConstruction.hh"
#include "G4Material.hh"
#include "G4ThreeVector.hh"
#include "G4Region.hh"
#include "globals.hh"
#include <memory>
#include <string>
#include <vector>

class G4VPhysicalVolume;
class G4LogicalVolume;

namespace ATLAS {

/**
 * @class DetectorConstruction
 * @brief Modern, declarative Geant4 detector construction for the ATLAS calorimeter.
 *
 * Loads detector geometry directly from a canonical JSON specification via LoadGeometryFile,
 * eliminating runtime PyROOT loops and constructing the geometry in native C++ (~1 ms).
 */
class DetectorConstruction : public G4VUserDetectorConstruction, public MsgService, public Gaugi::PropertyService
{
public:
    struct PolyconePlanes {
        std::vector<double> z;
        std::vector<double> rmin;
        std::vector<double> rmax;
    };

    struct Mixture {
        std::string name;
        double density; // g/cm3
        std::vector<std::string> symbols;
        std::vector<double> fractions;
    };

    struct AbsorberSplit {
        bool enabled = false;
        double zSplit = 0.0;        // mm
        std::string material;
        double thickness = 0.0;     // mm
    };

    struct Volume {
        std::string name;
        int plates; // 0 = Horizontal, 1 = Vertical, 2 = Polycone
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
        AbsorberSplit absorberSplit;

        // Production cuts
        double electronCut;
        double positronCut;
        double gammaCut;
        double photonCut;
    };

    DetectorConstruction(std::string name);
    virtual ~DetectorConstruction();

    virtual G4VPhysicalVolume* Construct() override;
    virtual void ConstructSDandField() override;

    bool LoadGeometryFile(const std::string& filepath);

    const G4VPhysicalVolume* GetAbsorberPV() const { return m_absorberPV; }
    const G4VPhysicalVolume* GetGapPV() const { return m_gapPV; }

private:
    std::vector<Volume> m_volumes;
    std::vector<Mixture> m_mixtures;

    void DefineMaterials();
    G4VPhysicalVolume* DefineVolumes();

    void CreateHorizontalPlates(G4LogicalVolume* worldLV,
                                const Volume& vol,
                                G4Material* defaultMaterial,
                                G4Material* absorberMaterial,
                                G4Material* gapMaterial,
                                G4Region* region);

    void CreateVerticalPlates(G4LogicalVolume* worldLV,
                              const Volume& vol,
                              G4Material* defaultMaterial,
                              G4Material* absorberMaterial,
                              G4Material* gapMaterial,
                              G4Region* region);

    void CreatePolycone(G4LogicalVolume* worldLV,
                        const Volume& vol,
                        G4Material* material,
                        G4Region* region);

    G4Region* GetRegion(const std::string& name);

    bool m_checkOverlaps;
    bool m_cutOnPhi;
    int m_outputLevel;
    std::string m_geometryFile;

    G4VPhysicalVolume* m_absorberPV;
    G4VPhysicalVolume* m_gapPV;

    bool m_enableMagneticField;
    std::string m_magFieldModeOverride;
    double m_fieldBzOverride;
    bool m_hasJsonMagneticField;
    std::string m_magFieldVolumeName;
    MagField::FieldConfig m_magField;
};

} // namespace ATLAS

#endif
