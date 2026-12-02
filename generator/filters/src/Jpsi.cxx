#include <cmath>
#include <vector>
#include "Jpsi.h"
#include "helper.h"

using namespace generator;

namespace {

  float wrapPhi(float phi)
  {
    while (phi >  M_PI) phi -= 2*M_PI;
    while (phi < -M_PI) phi += 2*M_PI;
    return phi;
  }

}

Jpsi::Jpsi(const std::string& name, IGenerator* gen)
  : IMsgService(name),
    IAlgorithm(gen)
{
  declareProperty("EtaMax", m_etaMax = 2.5);
  declareProperty("MinPt", m_minPt = 0.0);
  declareProperty("ZeroVertexParticles", m_zeroVertexParticles = false);
  declareProperty("EnableMuons", m_enableMuons = true);
  declareProperty("EnableElectrons", m_enableElectrons = false);
}

Jpsi::~Jpsi() {}

bool Jpsi::isSelectedLepton(int abs_pid) const
{
  return (m_enableMuons && abs_pid == 13) || (m_enableElectrons && abs_pid == 11);
}

StatusCode Jpsi::initialize()
{
  setMsgLevel(m_outputLevel);

  if (!m_enableMuons && !m_enableElectrons) {
    MSG_FATAL("EnableMuons and EnableElectrons are both false. Nothing to select.");
    return StatusCode::FAILURE;
  }

  if (generator()->initialize().isFailure()) {
    MSG_FATAL("Unable to initialize the Jpsi generator. Abort!");
  }
  return StatusCode::SUCCESS;
}

StatusCode Jpsi::execute(generator::Event& ctx)
{
  HepMC3::GenEvent evt(HepMC3::Units::GEV, HepMC3::Units::MM);

  if (generator()->execute(evt).isFailure()) {
    return StatusCode::FAILURE;
  }

  const auto main_event_t = sample_t();
  const auto main_event_z = sample_z();

  // First J/psi decaying to an enabled lepton flavor with both leptons
  // inside the acceptance.
  const HepMC3::GenParticle* lep1 = nullptr;
  const HepMC3::GenParticle* lep2 = nullptr;

  for (auto part : evt.particles()) {
    if (part->pid() != 443) continue;

    std::vector<const HepMC3::GenParticle*> leptons;
    for (auto child : part->children()) {
      if (!isSelectedLepton(child->abs_pid())) continue;

      const auto& p = child->momentum();
      if (std::abs(p.eta()) < m_etaMax && p.pt() > m_minPt) {
        leptons.push_back(child.get());
      } else {
        MSG_DEBUG("Lepton " << child->pid() << " failed cuts: eta=" << p.eta()
                  << ", pt=" << p.pt());
      }
    }

    if (leptons.size() == 2 && leptons[0]->pid() == -leptons[1]->pid()) {
      lep1 = leptons[0];
      lep2 = leptons[1];
      break;
    }
  }

  if (!lep1) {
    MSG_DEBUG("No J/psi -> l+ l- pair inside the acceptance in this event");
    throw NotInterestingEvent();
  }

  const auto vtx1 = lep1->production_vertex();
  const auto vtx2 = lep2->production_vertex();

  float vz1 = vtx1->position().z();
  float vz2 = vtx2->position().z();
  if (!m_zeroVertexParticles) {
    vz1 += main_event_z;
    vz2 += main_event_z;
  }

  const auto& p1 = lep1->momentum();
  const auto& p2 = lep2->momentum();

  const float eta1 = p1.eta();
  const float eta2 = p2.eta();
  const float phi1 = p1.phi();
  const float phi2 = p2.phi();

  const float delta_eta = eta1 - eta2;
  const float delta_phi = wrapPhi(phi1 - phi2);
  const float delta_r   = std::sqrt(delta_eta*delta_eta + delta_phi*delta_phi);

  const HepMC3::FourVector jpsi(p1.px() + p2.px(),
                                p1.py() + p2.py(),
                                p1.pz() + p2.pz(),
                                p1.e()  + p2.e());

  // Seed center: midpoint of the two leptons (phi handled across the +-pi edge)
  const float eta_avg = (eta1 + eta2) / 2.0;
  const float phi_avg = wrapPhi(phi2 + delta_phi / 2.0);

  auto seed = generator::Seed(eta_avg, phi_avg);

  seed.emplace_back(1, 0, lep1->pid(),
                    p1.px(), p1.py(), p1.pz(), eta1, phi1,
                    vtx1->position().x(), vtx1->position().y(), vz1,
                    vtx1->position().t() + main_event_t,
                    p1.e(), p1.pt());

  seed.emplace_back(2, 0, lep2->pid(),
                    p2.px(), p2.py(), p2.pz(), eta2, phi2,
                    vtx2->position().x(), vtx2->position().y(), vz2,
                    vtx2->position().t() + main_event_t,
                    p2.e(), p2.pt());

  seed.emplace_back(3, 0, 443,
                    jpsi.px(), jpsi.py(), jpsi.pz(), jpsi.eta(), jpsi.phi(),
                    0.0, 0.0, 0.0,
                    main_event_t,
                    jpsi.e(), jpsi.pt());

  ctx.push_back(seed);

  const char* flavor = (lep1->abs_pid() == 13) ? "mumu" : "ee";
  MSG_INFO("J/psi -> " << flavor << ": m=" << jpsi.m() << " GeV, pT=" << jpsi.pt()
           << " GeV, eta=" << jpsi.eta() << ", dR=" << delta_r);

  ctx.setEventNumber(evt.event_number());
  return StatusCode::SUCCESS;
}

StatusCode Jpsi::finalize()
{
  MSG_INFO("Finalize the Jpsi Event.");
  if (generator()->finalize().isFailure()) {
    MSG_FATAL("Unable to finalize the Jpsi generator. Abort!");
  }
  return StatusCode::SUCCESS;
}
