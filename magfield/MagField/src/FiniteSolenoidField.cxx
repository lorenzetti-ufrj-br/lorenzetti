#include "MagField/FiniteSolenoidField.h"
#include "MagField/G4AtlasRK4.h"

#include "G4AutoDelete.hh"
#include "G4ChordFinder.hh"
#include "G4FieldManager.hh"
#include "G4IntegrationDriver.hh"
#include "G4Mag_UsualEqRhs.hh"
#include "G4SystemOfUnits.hh"
#include "G4TransportationManager.hh"

#include <algorithm>
#include <cmath>
#include <map>
#include <mutex>
#include <tuple>

namespace MagField {

namespace {

/// Bulirsch's generalized complete elliptic integral cel(kc, p, c, s)
/// (R. Bulirsch, Numer. Math. 13, 305 (1969); Derby & Olbert, Am. J. Phys. 78, 229 (2010)).
double bulirschCel(double kc, double p, double c, double s)
{
  if (kc == 0.0) return 0.0;
  constexpr double errtol = 1.0e-12;
  double k = std::fabs(kc);
  double pp = p;
  double cc = c;
  double ss = s;
  double em = 1.0;

  if (pp > 0.0) {
    pp = std::sqrt(pp);
    ss /= pp;
  } else {
    double f = k * k;
    double q = 1.0 - f;
    double g = 1.0 - pp;
    f -= pp;
    q *= (ss - cc * pp);
    pp = std::sqrt(f / g);
    cc = (cc - ss) / g;
    ss = -q / (g * g * pp) + cc * pp;
  }

  double e = k;
  for (int iter = 0; iter < 64; ++iter) {
    double f = cc;
    cc += ss / pp;
    double g = e / pp;
    ss = 2.0 * (ss + f * g);
    pp += g;
    g = em;
    em += k;
    if (std::fabs(g - k) <= g * errtol) break;
    k = 2.0 * std::sqrt(e);
    e = k * em;
  }
  return (M_PI / 2.0) * (ss + cc * em) / (em * (em + pp));
}

/// Evaluates normalized (Br, Bz) for a single thin cylindrical current sheet of radius a and half-length b
/// with unit B_inf = mu0 * K = 1.
void thinSheetFieldRZ(double a, double b, double rho, double z, double& br, double& bz)
{
  const double zp = z + b;
  const double zm = z - b;

  const double sumR = a + rho;
  const double diffR = a - rho;
  const double dp = std::sqrt(zp * zp + sumR * sumR);
  const double dm = std::sqrt(zm * zm + sumR * sumR);

  const double alphaP = a / dp;
  const double alphaM = a / dm;
  const double betaP = zp / dp;
  const double betaM = zm / dm;
  const double gamma = diffR / sumR;

  const double kp = std::max(std::sqrt(zp * zp + diffR * diffR) / dp, 1.0e-9);
  const double km = std::max(std::sqrt(zm * zm + diffR * diffR) / dm, 1.0e-9);

  constexpr double invPi = 1.0 / M_PI;
  br = invPi * (alphaP * bulirschCel(kp, 1.0, 1.0, -1.0) -
                alphaM * bulirschCel(km, 1.0, 1.0, -1.0));

  // When rho == a (gamma == 0), p = gamma^2 = 0; guard with small epsilon to keep cel well-conditioned.
  const double gamma2 = (std::fabs(gamma) < 1.0e-9) ? 1.0e-18 : (gamma * gamma);
  bz = invPi * (a / sumR) * (betaP * bulirschCel(kp, gamma2, 1.0, gamma) -
                             betaM * bulirschCel(km, gamma2, 1.0, gamma));
}

} // namespace

void FiniteSolenoidField::evalAnalyticRZ(const SolenoidConfig& cfg, double r_mm, double z_mm,
                                         double& br_tesla, double& bz_tesla)
{
  const double rIn = std::max(1.0, std::min(cfg.solenoidRIn, cfg.solenoidROut));
  const double rOut = std::max(rIn, std::max(cfg.solenoidRIn, cfg.solenoidROut));
  const double halfZ = std::max(1.0, cfg.solenoidHalfZ);

  // Average over M radial current sheets spanning [rIn, rOut] to model finite coil thickness
  // smoothly without any sheet singularity.
  constexpr int nLayers = 5;
  const double thickness = rOut - rIn;

  double centerSum = 0.0;
  double brSum = 0.0;
  double bzSum = 0.0;

  for (int m = 0; m < nLayers; ++m) {
    const double a = (thickness > 1.0e-6)
        ? (rIn + (static_cast<double>(m) + 0.5) * thickness / static_cast<double>(nLayers))
        : rIn;
    centerSum += halfZ / std::sqrt(a * a + halfZ * halfZ);

    double brL = 0.0;
    double bzL = 0.0;
    thinSheetFieldRZ(a, halfZ, std::fabs(r_mm), z_mm, brL, bzL);
    brSum += brL;
    bzSum += bzL;
  }

  const double scale = (centerSum > 0.0) ? (cfg.fieldBz / centerSum) : 0.0;
  br_tesla = scale * brSum;
  bz_tesla = scale * bzSum;
}

std::shared_ptr<const FiniteSolenoidField::Table>
FiniteSolenoidField::getOrBuildTable(const SolenoidConfig& cfg)
{
  using CacheKey = std::tuple<double, double, double, double, double, double, int, int>;
  static std::mutex cacheMutex;
  static std::map<CacheKey, std::shared_ptr<const Table>> cache;

  const int nR = std::max(8, cfg.nR);
  const int nZ = std::max(8, cfg.nZ);
  const CacheKey key{
      cfg.fieldBz, cfg.solenoidRIn, cfg.solenoidROut, cfg.solenoidHalfZ,
      cfg.fieldRMax, cfg.fieldZMax, nR, nZ
  };

  std::lock_guard<std::mutex> lock(cacheMutex);
  auto it = cache.find(key);
  if (it != cache.end()) {
    return it->second;
  }

  auto table = std::make_shared<Table>();
  table->rMax = std::max(1.0, cfg.fieldRMax);
  table->zMax = std::max(1.0, cfg.fieldZMax);
  table->nR = nR;
  table->nZ = nZ;
  table->dr = table->rMax / static_cast<double>(nR - 1);
  table->dz = table->zMax / static_cast<double>(nZ - 1);
  table->br.resize(static_cast<size_t>(nR) * static_cast<size_t>(nZ));
  table->bz.resize(static_cast<size_t>(nR) * static_cast<size_t>(nZ));

  for (int iz = 0; iz < nZ; ++iz) {
    const double z = static_cast<double>(iz) * table->dz;
    for (int ir = 0; ir < nR; ++ir) {
      const double r = static_cast<double>(ir) * table->dr;
      double brT = 0.0;
      double bzT = 0.0;
      evalAnalyticRZ(cfg, r, z, brT, bzT);
      const size_t idx = static_cast<size_t>(iz) * static_cast<size_t>(nR) + static_cast<size_t>(ir);
      table->br[idx] = static_cast<float>(brT * tesla);
      table->bz[idx] = static_cast<float>(bzT * tesla);
    }
  }

  cache.emplace(key, table);
  return table;
}

FiniteSolenoidField::FiniteSolenoidField(const SolenoidConfig& cfg)
  : m_table(getOrBuildTable(cfg))
{
}

void FiniteSolenoidField::getFieldRZ(double r_mm, double z_mm, double& br_tesla, double& bz_tesla) const
{
  const double r = std::fabs(r_mm);
  const double az = std::fabs(z_mm);
  if (!m_table || r >= m_table->rMax || az >= m_table->zMax) {
    br_tesla = 0.0;
    bz_tesla = 0.0;
    return;
  }

  const double fr = r / m_table->dr;
  const double fz = az / m_table->dz;
  const int ir = std::min(static_cast<int>(fr), m_table->nR - 2);
  const int iz = std::min(static_cast<int>(fz), m_table->nZ - 2);
  const double tr = fr - static_cast<double>(ir);
  const double tz = fz - static_cast<double>(iz);

  const int stride = m_table->nR;
  const size_t i00 = static_cast<size_t>(iz) * stride + ir;
  const size_t i10 = i00 + 1;
  const size_t i01 = i00 + stride;
  const size_t i11 = i01 + 1;

  const double w00 = (1.0 - tr) * (1.0 - tz);
  const double w10 = tr * (1.0 - tz);
  const double w01 = (1.0 - tr) * tz;
  const double w11 = tr * tz;

  const double brG4 = w00 * m_table->br[i00] + w10 * m_table->br[i10] +
                      w01 * m_table->br[i01] + w11 * m_table->br[i11];
  const double bzG4 = w00 * m_table->bz[i00] + w10 * m_table->bz[i10] +
                      w01 * m_table->bz[i01] + w11 * m_table->bz[i11];

  // Br is odd in z, Bz is even in z
  const double zSign = (z_mm < 0.0) ? -1.0 : 1.0;
  br_tesla = zSign * (brG4 / tesla);
  bz_tesla = bzG4 / tesla;
}

void FiniteSolenoidField::GetFieldValue(const double point[4], double* Bfield) const
{
  const double x = point[0] / mm;
  const double y = point[1] / mm;
  const double z = point[2] / mm;
  const double r = std::hypot(x, y);

  double brT = 0.0;
  double bzT = 0.0;
  getFieldRZ(r, z, brT, bzT);

  const double brG4 = brT * tesla;
  const double bzG4 = bzT * tesla;

  if (r > 1.0e-12) {
    Bfield[0] = brG4 * (x / r);
    Bfield[1] = brG4 * (y / r);
  } else {
    Bfield[0] = 0.0;
    Bfield[1] = 0.0;
  }
  Bfield[2] = bzG4;
}

void FiniteSolenoidField::attachToGlobalManager(const SolenoidConfig& cfg)
{
  auto* field = new FiniteSolenoidField(cfg);
  G4AutoDelete::Register(field);

  auto* eq = new G4Mag_UsualEqRhs(field);
  auto* stepper = new G4AtlasRK4(eq);
  auto* driver = new G4IntegrationDriver<G4AtlasRK4>(0.01 * mm, stepper, stepper->GetNumberOfVariables());

  auto* fm = G4TransportationManager::GetTransportationManager()->GetFieldManager();
  fm->SetDetectorField(field);
  fm->CreateChordFinder(field);
  fm->GetChordFinder()->SetIntegrationDriver(driver);
}

} // namespace MagField
