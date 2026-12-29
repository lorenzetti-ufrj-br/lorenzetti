import math
import unittest
import ROOT


_CPP_TEST_HELPERS = r"""
#include "MagField/FiniteSolenoidField.h"
#include "MagField/MagFieldBuilder.h"
#include "G4SystemOfUnits.hh"
#include <array>

namespace test_magfield_helpers {

struct FieldSample {
  double br;
  double bz;
  double bx;
  double by;
};

FieldSample query_solenoid(double x_mm, double y_mm, double z_mm, double bz_center = 2.0) {
  MagField::SolenoidConfig cfg;
  cfg.fieldBz = bz_center;
  cfg.solenoidRIn = 1200.0;
  cfg.solenoidROut = 1250.0;
  cfg.solenoidHalfZ = 2650.0;
  cfg.fieldRMax = 4500.0;
  cfg.fieldZMax = 6500.0;

  MagField::FiniteSolenoidField field(cfg);
  double pt[4] = {x_mm * mm, y_mm * mm, z_mm * mm, 0.0};
  double b[3] = {0.0, 0.0, 0.0};
  field.GetFieldValue(pt, b);

  double br = 0.0, bz = 0.0;
  field.getFieldRZ(std::hypot(x_mm, y_mm), z_mm, br, bz);
  return FieldSample{br, bz, b[0] / tesla, b[1] / tesla};
}

double numerical_divergence_rz(double r_mm, double z_mm) {
  MagField::SolenoidConfig cfg;
  MagField::FiniteSolenoidField field(cfg);

  const double h = 25.0; // mm
  double br_rp = 0, bz_rp = 0, br_rm = 0, bz_rm = 0;
  double br_zp = 0, bz_zp = 0, br_zm = 0, bz_zm = 0;
  field.getFieldRZ(r_mm + h, z_mm, br_rp, bz_rp);
  field.getFieldRZ(r_mm - h, z_mm, br_rm, bz_rm);
  field.getFieldRZ(r_mm, z_mm + h, br_zp, bz_zp);
  field.getFieldRZ(r_mm, z_mm - h, br_zm, bz_zm);

  const double d_rBr_dr = ((r_mm + h) * br_rp - (r_mm - h) * br_rm) / (2.0 * h * r_mm);
  const double d_Bz_dz = (bz_zp - bz_zm) / (2.0 * h);
  return d_rBr_dr + d_Bz_dz;
}

void attach_invalid_mode() {
  MagField::FieldConfig cfg;
  cfg.mode = "UNIFORM";
  MagField::attachMagneticField(cfg);
}

} // namespace test_magfield_helpers
"""


class TestFiniteSolenoidField(unittest.TestCase):
    """Physics and numerical validation for MagField::FiniteSolenoidField."""

    @classmethod
    def setUpClass(cls):
        ROOT.gROOT.SetBatch(True)
        ROOT.gSystem.Load("liblorenzetti")
        ROOT.gInterpreter.Declare(_CPP_TEST_HELPERS)

    def test_central_field_exact(self):
        s = ROOT.test_magfield_helpers.query_solenoid(0.0, 0.0, 0.0, 2.0)
        self.assertAlmostEqual(s.bz, 2.0, delta=2e-3)
        self.assertAlmostEqual(s.br, 0.0, delta=1e-6)
        self.assertAlmostEqual(s.bx, 0.0, delta=1e-6)
        self.assertAlmostEqual(s.by, 0.0, delta=1e-6)

    def test_end_falloff_on_axis(self):
        # At z = +-HalfZ on axis, Bz drops to ~half of the central field
        s_pos = ROOT.test_magfield_helpers.query_solenoid(0.0, 0.0, 2650.0, 2.0)
        s_neg = ROOT.test_magfield_helpers.query_solenoid(0.0, 0.0, -2650.0, 2.0)
        self.assertGreater(s_pos.bz, 0.95)
        self.assertLess(s_pos.bz, 1.15)
        self.assertAlmostEqual(s_pos.bz, s_neg.bz, delta=1e-5)

    def test_fringe_field_symmetry_and_direction(self):
        # Midplane: Br == 0
        s_mid = ROOT.test_magfield_helpers.query_solenoid(600.0, 0.0, 0.0, 2.0)
        self.assertAlmostEqual(s_mid.br, 0.0, delta=1e-5)

        # Near z = +HalfZ inside bore: field lines flare outward (Br > 0);
        # near z = -HalfZ: field lines converge inward (Br < 0) with exact antisymmetry
        s_pos = ROOT.test_magfield_helpers.query_solenoid(600.0, 0.0, 2650.0, 2.0)
        s_neg = ROOT.test_magfield_helpers.query_solenoid(600.0, 0.0, -2650.0, 2.0)
        self.assertGreater(s_pos.br, 0.1)
        self.assertAlmostEqual(s_pos.br, -s_neg.br, delta=1e-5)
        self.assertAlmostEqual(s_pos.bz, s_neg.bz, delta=1e-5)

        # Azimuthal projection: at (x=0, y=600) Bx==0 and By==Br
        s_y = ROOT.test_magfield_helpers.query_solenoid(0.0, 600.0, 2650.0, 2.0)
        self.assertAlmostEqual(s_y.bx, 0.0, delta=1e-6)
        self.assertAlmostEqual(s_y.by, s_pos.br, delta=1e-5)

    def test_return_flux_outside_coil(self):
        # Outside coil wall (r > 1250 mm) at z=0, return flux must be negative (Bz < 0)
        s_out = ROOT.test_magfield_helpers.query_solenoid(1800.0, 0.0, 0.0, 2.0)
        self.assertLess(s_out.bz, -0.05)

    def test_divergence_free(self):
        # div(B) = (1/r) d(r Br)/dr + dBz/dz must be ~0 inside the bore and in the outer region
        for r, z in [(500.0, 1000.0), (800.0, 2000.0), (2000.0, 1000.0)]:
            div_b = ROOT.test_magfield_helpers.numerical_divergence_rz(r, z)
            self.assertLess(abs(div_b), 2e-5, f"Non-zero div(B)={div_b} at (r={r}, z={z})")

    def test_zero_outside_envelope(self):
        s_far_r = ROOT.test_magfield_helpers.query_solenoid(4600.0, 0.0, 0.0, 2.0)
        s_far_z = ROOT.test_magfield_helpers.query_solenoid(500.0, 0.0, 6600.0, 2.0)
        self.assertEqual(s_far_r.bz, 0.0)
        self.assertEqual(s_far_r.br, 0.0)
        self.assertEqual(s_far_z.bz, 0.0)
        self.assertEqual(s_far_z.br, 0.0)

    def test_invalid_mode_rejected(self):
        with self.assertRaises(Exception):
            ROOT.test_magfield_helpers.attach_invalid_mode()


if __name__ == "__main__":
    unittest.main()
