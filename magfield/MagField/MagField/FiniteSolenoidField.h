#ifndef MagField_FiniteSolenoidField_h
#define MagField_FiniteSolenoidField_h

#include "G4MagneticField.hh"
#include <memory>
#include <vector>

namespace MagField {

/**
 * @struct SolenoidConfig
 * @brief Physical and numerical parameters of a finite-thickness cylindrical solenoid.
 */
struct SolenoidConfig {
  double fieldBz       = 2.0;    // Tesla — central axial field Bz(0, 0)
  double solenoidRIn   = 1200.0; // mm — coil inner radius
  double solenoidROut  = 1250.0; // mm — coil outer radius
  double solenoidHalfZ = 2650.0; // mm — coil half-length
  double fieldRMax     = 4500.0; // mm — radial evaluation envelope
  double fieldZMax     = 6500.0; // mm — |z| evaluation envelope
  int    nR            = 250;    // grid nodes along R
  int    nZ            = 350;    // grid nodes along |Z|
};

/**
 * @class FiniteSolenoidField
 * @brief Realistic divergence-free finite cylindrical solenoid magnetic field for Geant4.
 *
 * Precomputes an axisymmetric (R, |Z|) field table using the exact Biot-Savart solution
 * for a finite-thickness solenoid (Derby & Olbert 2010, Bulirsch generalized elliptic
 * integral cel), reproducing central field Bz(0,0)=fieldBz, smooth end falloff, radial
 * fringe field Br(r,z), and outer return flux (Bz < 0 for r > R_out).
 *
 * The shared immutable table is built once across worker threads and evaluated in O(1)
 * via thread-safe bilinear interpolation in GetFieldValue().
 */
class FiniteSolenoidField : public G4MagneticField
{
public:
  explicit FiniteSolenoidField(const SolenoidConfig& cfg);
  ~FiniteSolenoidField() override = default;

  /// Geant4 field query: point[0..2] in mm, Bfield[0..2] in Geant4 magnetic field units.
  void GetFieldValue(const double point[4], double* Bfield) const override;

  /// Direct (Br, Bz) lookup in Tesla at cylindrical coordinates (r_mm, z_mm).
  void getFieldRZ(double r_mm, double z_mm, double& br_tesla, double& bz_tesla) const;

  /// Evaluates the exact analytic Biot-Savart field (without table interpolation) in Tesla.
  static void evalAnalyticRZ(const SolenoidConfig& cfg, double r_mm, double z_mm,
                             double& br_tesla, double& bz_tesla);

  /// Attaches a FiniteSolenoidField with G4AtlasRK4 stepper to the global G4FieldManager
  /// of the calling Geant4 thread.
  static void attachToGlobalManager(const SolenoidConfig& cfg);

private:
  struct Table {
    double rMax = 0.0;
    double zMax = 0.0;
    double dr   = 1.0;
    double dz   = 1.0;
    int    nR   = 0;
    int    nZ   = 0;
    std::vector<float> br; // Geant4 units (tesla), indexed [iz * nR + ir]
    std::vector<float> bz; // Geant4 units (tesla), indexed [iz * nR + ir]
  };

  static std::shared_ptr<const Table> getOrBuildTable(const SolenoidConfig& cfg);
  std::shared_ptr<const Table> m_table;
};

} // namespace MagField

#endif
