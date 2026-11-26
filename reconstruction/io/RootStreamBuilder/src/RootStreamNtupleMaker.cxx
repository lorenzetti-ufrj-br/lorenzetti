/**
 * @class RootStreamNtupleMaker
 * @brief Flat ntuple maker. Calo/electron + FULL muon set.
 */
#include "CaloCell/CaloCellContainer.h"
#include "EventInfo/EventInfoContainer.h"
#include "TruthParticle/TruthParticleContainer.h"
#include "CaloCluster/CaloClusterContainer.h"
#include "CaloRings/CaloRingsContainer.h"
#include "Egamma/ElectronContainer.h"
#include "CaloCell/CaloCellConverter.h"
#include "CaloCell/CaloDetDescriptorConverter.h"
#include "EventInfo/EventInfoConverter.h"
#include "TruthParticle/TruthParticleConverter.h"
#include "CaloCluster/CaloClusterConverter.h"
#include "CaloRings/CaloRingsConverter.h"
#include "Egamma/ElectronConverter.h"

// --- Muon ---
#include "Muon/MuonContainer.h"
#include "Muon/MuonConverter.h"
#include "MuonCluster/MuonClusterContainer.h"
#include "MuonCluster/MuonClusterConverter.h"
#include "MuonCell/MuonChamberCellContainer.h"
#include "MuonCell/MuonChamberConverter.h"
#include "MuonCell/MuonChamberDescriptorConverter.h"

#include "RootStreamNtupleMaker.h"
#include "GaugiKernel/EDM.h"

#include <cmath>       // std::cosh, std::asinh, std::atan2, std::sqrt
#include <optional>    // handles criados somente quando a colecao e esperada
#include <exception>

using namespace SG;
using namespace Gaugi;

RootStreamNtupleMaker::RootStreamNtupleMaker(std::string name)
  : IMsgService(name), Algorithm()
{
  // Oficiais
  declareProperty("InputEventKey", m_eventKey = "EventInfo");
  declareProperty("InputTruthKey", m_truthKey = "Particles");
  declareProperty("InputSeedsKey", m_seedsKey = "Seeds");
  declareProperty("InputClusterKey", m_clusterKey = "Clusters");
  declareProperty("InputRingerKeys", m_ringerKeys = {"Rings"});
  declareProperty("InputRingerL0Key", m_ringerL0Key = "RingsL0");
  declareProperty("InputTruthClusterKey", m_truthClusterKey = "TruthClusters");
  declareProperty("InputTruthRingerKeys", m_truthRingerKeys = {"TruthRings"});
  declareProperty("InputTruthElectronKey", m_truthElectronKey = "TruthElectrons");
  declareProperty("InputElectronKey", m_electronKey = "Electrons");
  declareProperty("OutputLevel", m_outputLevel = 0);
  declareProperty("OutputNtupleName", m_outputNtupleName = "events");

  // Muon
  declareProperty("InputMuonKey", m_muonKey = "Muons");
  declareProperty("InputMuonClusterKey", m_muonClusterKey = "MuonClusters");
  declareProperty("InputMuonCellsKey", m_muonCellsKey = "MuonCells");
  declareProperty("EnableCaloOutput", m_enableCaloOutput = true);
  declareProperty("EnableMuonOutput", m_enableMuonOutput = true);
  declareProperty("DumpMuonClusters", m_dumpMuonClusters = true);
  declareProperty("DumpMuonCells", m_dumpMuonCells = true);
}

RootStreamNtupleMaker::~RootStreamNtupleMaker() {}

StatusCode RootStreamNtupleMaker::initialize()
{
  CHECK_INIT();
  return StatusCode::SUCCESS;
}

StatusCode RootStreamNtupleMaker::finalize()
{
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode RootStreamNtupleMaker::bookHistograms(EventContext &ctx) const
{
  MSG_INFO("Booking ttree...");
  auto store = ctx.getStoreGateSvc();
  store->cd();

  // ----- oficiais -----
  int eventNumber = -1;
  int runNumber = -1;
  float avgmu = -1;
  float cl_eta = 0, cl_phi = 0, cl_e = 0, cl_et = 0, cl_deta = 0, cl_dphi = 0;
  float cl_e0 = 0, cl_e1 = 0, cl_e2 = 0, cl_e3 = 0;
  float cl_ehad1 = 0, cl_ehad2 = 0, cl_ehad3 = 0, cl_etot = 0;
  float cl_e233 = 0, cl_e237 = 0, cl_e277 = 0;
  float cl_emaxs1 = 0, cl_emaxs2 = 0, cl_e2tsts1 = 0;
  float cl_reta = 0, cl_rphi = 0, cl_rhad = 0, cl_rhad1 = 0, cl_eratio = 0;
  float cl_f0 = 0, cl_f1 = 0, cl_f2 = 0, cl_f3 = 0, cl_weta2 = 0;
  float cl_secondR = 0, cl_lambdaCenter = 0, cl_secondLambda = 0;
  float cl_fracMax = 0, cl_lateralMom = 0, cl_longitudinalMom = 0;
  std::vector<float> *cl_rings = nullptr;
  std::vector<float> *cl_ringsL0 = nullptr;
  float truth_cl_eta = 0, truth_cl_phi = 0, truth_cl_e = 0, truth_cl_et = 0;
  float truth_cl_deta = 0, truth_cl_dphi = 0;
  float truth_cl_e0 = 0, truth_cl_e1 = 0, truth_cl_e2 = 0, truth_cl_e3 = 0;
  float truth_cl_ehad1 = 0, truth_cl_ehad2 = 0, truth_cl_ehad3 = 0, truth_cl_etot = 0;
  float truth_cl_e233 = 0, truth_cl_e237 = 0, truth_cl_e277 = 0;
  float truth_cl_emaxs1 = 0, truth_cl_emaxs2 = 0, truth_cl_e2tsts1 = 0;
  float truth_cl_reta = 0, truth_cl_rphi = 0, truth_cl_rhad = 0, truth_cl_rhad1 = 0, truth_cl_eratio = 0;
  float truth_cl_f0 = 0, truth_cl_f1 = 0, truth_cl_f2 = 0, truth_cl_f3 = 0, truth_cl_weta2 = 0;
  float truth_cl_secondR = 0, truth_cl_lambdaCenter = 0, truth_cl_secondLambda = 0;
  float truth_cl_fracMax = 0, truth_cl_lateralMom = 0, truth_cl_longitudinalMom = 0;
  std::vector<float> *truth_cl_rings = nullptr;
  float truth_el_eta = -1, truth_el_et = -1, truth_el_phi = -1;
  bool truth_el_tight = false, truth_el_medium = false, truth_el_loose = false, truth_el_vloose = false;
  float el_eta = -1, el_et = -1, el_phi = -1;
  bool el_tight = false, el_medium = false, el_loose = false, el_vloose = false;
  float seed_eta = 0, seed_phi = 0;
  std::vector<float> *mc_pdgid = nullptr;
  std::vector<float> *mc_eta = nullptr;
  std::vector<float> *mc_phi = nullptr;
  std::vector<float> *mc_e = nullptr;
  std::vector<float> *mc_et = nullptr;
  std::vector<std::vector<float> *> ring_holders(m_ringerKeys.size(), nullptr);
  std::vector<std::vector<float> *> truth_ring_holders(m_truthRingerKeys.size(), nullptr);

  // ----- muon flat -----
  int mu_n = 0;
  std::vector<float> *mu_pt = nullptr;
  std::vector<float> *mu_eta = nullptr;
  std::vector<float> *mu_phi = nullptr;
  std::vector<float> *mu_e = nullptr;
  std::vector<float> *mu_charge = nullptr;
  // mu_author removido: xAOD::Muon nao possui author()

  // ----- muon cluster flat -----
  int mu_cluster_n = 0;
  std::vector<float> *mu_cluster_e = nullptr;
  std::vector<float> *mu_cluster_et = nullptr;
  std::vector<float> *mu_cluster_eta = nullptr;
  std::vector<float> *mu_cluster_phi = nullptr;
  std::vector<float> *mu_cluster_pt = nullptr;

  // ----- muon chamber cell flat -----
  int mu_cell_n = 0;
  std::vector<float> *mu_cell_e = nullptr;
  std::vector<float> *mu_cell_et = nullptr;
  std::vector<float> *mu_cell_eta = nullptr;
  std::vector<float> *mu_cell_phi = nullptr;
  std::vector<float> *mu_cell_pt = nullptr;
  std::vector<float> *mu_cell_layer = nullptr;
  std::vector<float> *mu_cell_chamber = nullptr;
  std::vector<float> *mu_cell_sector = nullptr;

  // ----- muon chamber descriptor flat -----
  std::vector<float> *mu_cell_det_eta = nullptr;
  std::vector<float> *mu_cell_det_phi = nullptr;
  std::vector<float> *mu_cell_det_r = nullptr;
  std::vector<float> *mu_cell_det_z = nullptr;

  TTree *tree = new TTree(m_outputNtupleName.c_str(), "");

  // ===== branches oficiais =====
  tree->Branch("EventNumber", &eventNumber);
  tree->Branch("RunNumber", &runNumber);
  tree->Branch("avgmu", &avgmu);
  tree->Branch("cl_eta", &cl_eta);
  tree->Branch("cl_phi", &cl_phi);
  tree->Branch("cl_e", &cl_e);
  tree->Branch("cl_et", &cl_et);
  tree->Branch("cl_deta", &cl_deta);
  tree->Branch("cl_dphi", &cl_dphi);
  tree->Branch("cl_e0", &cl_e0);
  tree->Branch("cl_e1", &cl_e1);
  tree->Branch("cl_e2", &cl_e2);
  tree->Branch("cl_e3", &cl_e3);
  tree->Branch("cl_ehad1", &cl_ehad1);
  tree->Branch("cl_ehad2", &cl_ehad2);
  tree->Branch("cl_ehad3", &cl_ehad3);
  tree->Branch("cl_etot", &cl_etot);
  tree->Branch("cl_e233", &cl_e233);
  tree->Branch("cl_e237", &cl_e237);
  tree->Branch("cl_e277", &cl_e277);
  tree->Branch("cl_emaxs1", &cl_emaxs1);
  tree->Branch("cl_emaxs2", &cl_emaxs2);
  tree->Branch("cl_e2tsts1", &cl_e2tsts1);
  tree->Branch("cl_reta", &cl_reta);
  tree->Branch("cl_rphi", &cl_rphi);
  tree->Branch("cl_rhad", &cl_rhad);
  tree->Branch("cl_rhad1", &cl_rhad1);
  tree->Branch("cl_eratio", &cl_eratio);
  tree->Branch("cl_f0", &cl_f0);
  tree->Branch("cl_f1", &cl_f1);
  tree->Branch("cl_f2", &cl_f2);
  tree->Branch("cl_f3", &cl_f3);
  tree->Branch("cl_weta2", &cl_weta2);
  for (size_t i = 0; i < m_ringerKeys.size(); ++i)
    tree->Branch(("cl_rings_" + m_ringerKeys[i]).c_str(), &ring_holders[i]);
  tree->Branch("cl_ringsL0", &cl_ringsL0);
  tree->Branch("cl_secondR", &cl_secondR);
  tree->Branch("cl_lambdaCenter", &cl_lambdaCenter);
  tree->Branch("cl_secondLambda", &cl_secondLambda);
  tree->Branch("cl_fracMax", &cl_fracMax);
  tree->Branch("cl_lateralMom", &cl_lateralMom);
  tree->Branch("cl_longitudinalMom", &cl_longitudinalMom);
  tree->Branch("el_eta", &el_eta);
  tree->Branch("el_et", &el_et);
  tree->Branch("el_phi", &el_phi);
  tree->Branch("el_tight", &el_tight);
  tree->Branch("el_medium", &el_medium);
  tree->Branch("el_loose", &el_loose);
  tree->Branch("el_vloose", &el_vloose);
  tree->Branch("truth_cl_eta", &truth_cl_eta);
  tree->Branch("truth_cl_phi", &truth_cl_phi);
  tree->Branch("truth_cl_e", &truth_cl_e);
  tree->Branch("truth_cl_et", &truth_cl_et);
  tree->Branch("truth_cl_deta", &truth_cl_deta);
  tree->Branch("truth_cl_dphi", &truth_cl_dphi);
  tree->Branch("truth_cl_e0", &truth_cl_e0);
  tree->Branch("truth_cl_e1", &truth_cl_e1);
  tree->Branch("truth_cl_e2", &truth_cl_e2);
  tree->Branch("truth_cl_e3", &truth_cl_e3);
  tree->Branch("truth_cl_ehad1", &truth_cl_ehad1);
  tree->Branch("truth_cl_ehad2", &truth_cl_ehad2);
  tree->Branch("truth_cl_ehad3", &truth_cl_ehad3);
  tree->Branch("truth_cl_etot", &truth_cl_etot);
  tree->Branch("truth_cl_e233", &truth_cl_e233);
  tree->Branch("truth_cl_e237", &truth_cl_e237);
  tree->Branch("truth_cl_e277", &truth_cl_e277);
  tree->Branch("truth_cl_emaxs1", &truth_cl_emaxs1);
  tree->Branch("truth_cl_emaxs2", &truth_cl_emaxs2);
  tree->Branch("truth_cl_e2tsts1", &truth_cl_e2tsts1);
  tree->Branch("truth_cl_reta", &truth_cl_reta);
  tree->Branch("truth_cl_rphi", &truth_cl_rphi);
  tree->Branch("truth_cl_rhad", &truth_cl_rhad);
  tree->Branch("truth_cl_rhad1", &truth_cl_rhad1);
  tree->Branch("truth_cl_eratio", &truth_cl_eratio);
  tree->Branch("truth_cl_f0", &truth_cl_f0);
  tree->Branch("truth_cl_f1", &truth_cl_f1);
  tree->Branch("truth_cl_f2", &truth_cl_f2);
  tree->Branch("truth_cl_f3", &truth_cl_f3);
  tree->Branch("truth_cl_weta2", &truth_cl_weta2);
  for (size_t i = 0; i < m_truthRingerKeys.size(); ++i)
    tree->Branch(("truth_cl_rings_" + m_truthRingerKeys[i]).c_str(), &truth_ring_holders[i]);
  tree->Branch("truth_cl_secondR", &truth_cl_secondR);
  tree->Branch("truth_cl_lambdaCenter", &truth_cl_lambdaCenter);
  tree->Branch("truth_cl_secondLambda", &truth_cl_secondLambda);
  tree->Branch("truth_cl_fracMax", &truth_cl_fracMax);
  tree->Branch("truth_cl_lateralMom", &truth_cl_lateralMom);
  tree->Branch("truth_cl_longitudinalMom", &truth_cl_longitudinalMom);
  tree->Branch("truth_el_eta", &truth_el_eta);
  tree->Branch("truth_el_et", &truth_el_et);
  tree->Branch("truth_el_phi", &truth_el_phi);
  tree->Branch("truth_el_tight", &truth_el_tight);
  tree->Branch("truth_el_medium", &truth_el_medium);
  tree->Branch("truth_el_loose", &truth_el_loose);
  tree->Branch("truth_el_vloose", &truth_el_vloose);
  tree->Branch("seed_eta", &seed_eta);
  tree->Branch("seed_phi", &seed_phi);
  tree->Branch("mc_pdgid", &mc_pdgid);
  tree->Branch("mc_eta", &mc_eta);
  tree->Branch("mc_phi", &mc_phi);
  tree->Branch("mc_e", &mc_e);
  tree->Branch("mc_et", &mc_et);

  // ===== muon flat =====
  if (m_enableMuonOutput) {
    tree->Branch("mu_n", &mu_n);
    tree->Branch("mu_pt", &mu_pt);
    tree->Branch("mu_eta", &mu_eta);
    tree->Branch("mu_phi", &mu_phi);
    tree->Branch("mu_e", &mu_e);
    tree->Branch("mu_charge", &mu_charge);
    // tree->Branch("mu_author", &mu_author);  // removido: xAOD::Muon nao possui author()
  }

  // ===== muon cluster flat =====
  if (m_enableMuonOutput && m_dumpMuonClusters) {
    tree->Branch("mu_cluster_n", &mu_cluster_n);
    tree->Branch("mu_cluster_e", &mu_cluster_e);
    tree->Branch("mu_cluster_et", &mu_cluster_et);
    tree->Branch("mu_cluster_eta", &mu_cluster_eta);
    tree->Branch("mu_cluster_phi", &mu_cluster_phi);
    tree->Branch("mu_cluster_pt", &mu_cluster_pt);
  }

  // ===== muon chamber cells + descriptor flat =====
  if (m_enableMuonOutput && m_dumpMuonCells) {
    tree->Branch("mu_cell_n", &mu_cell_n);
    tree->Branch("mu_cell_e", &mu_cell_e);
    tree->Branch("mu_cell_et", &mu_cell_et);
    tree->Branch("mu_cell_eta", &mu_cell_eta);
    tree->Branch("mu_cell_phi", &mu_cell_phi);
    tree->Branch("mu_cell_pt", &mu_cell_pt);
    tree->Branch("mu_cell_layer", &mu_cell_layer);
    tree->Branch("mu_cell_chamber", &mu_cell_chamber);
    tree->Branch("mu_cell_sector", &mu_cell_sector);
    tree->Branch("mu_cell_det_eta", &mu_cell_det_eta);
    tree->Branch("mu_cell_det_phi", &mu_cell_det_phi);
    tree->Branch("mu_cell_det_r", &mu_cell_det_r);
    tree->Branch("mu_cell_det_z", &mu_cell_det_z);
  }

  store->add(tree);
  return StatusCode::SUCCESS;
}

StatusCode RootStreamNtupleMaker::pre_execute(EventContext & /*ctx*/) const { return StatusCode::SUCCESS; }
StatusCode RootStreamNtupleMaker::execute(EventContext & /*ctx*/, const G4Step * /*step*/) const { return StatusCode::SUCCESS; }
StatusCode RootStreamNtupleMaker::execute(EventContext &ctx, int evt) const { return StatusCode::SUCCESS; }
StatusCode RootStreamNtupleMaker::post_execute(EventContext & /*ctx*/) const { return StatusCode::SUCCESS; }

//!=====================================================================

StatusCode RootStreamNtupleMaker::fillHistograms(EventContext &ctx) const
{
  MSG_INFO("fill ttree...");

  // Os handles abaixo so sao construidos quando a colecao e esperada
  // (calo ou muon). Construir um ReadHandle para uma chave que o AODReader
  // nao gravou no contexto pode lancar excecao.
  auto try_emplace = [&](auto &opt, const std::string &key) {
    try {
      opt.emplace(key, ctx);
    } catch (const std::exception &ex) {
      MSG_WARNING("Could not create ReadHandle for key '" << key << "': " << ex.what());
    } catch (...) {
      MSG_WARNING("Could not create ReadHandle for key '" << key << "' (unknown exception)");
    }
  };
  auto valid = [](auto &opt) -> bool { return opt.has_value() && opt->isValid(); };

  // EventInfo: obrigatorio no modo calo/eletron, OPCIONAL no modo muon standalone.
  // Se o AODReader nao gravou a chave no contexto, o construtor do ReadHandle
  // lanca runtime_error; por isso usamos try_emplace (captura a excecao).
  std::optional<SG::ReadHandle<xAOD::EventInfoContainer>> event_opt;
  try_emplace(event_opt, m_eventKey);
  if (m_enableCaloOutput && !valid(event_opt)) {
    MSG_FATAL("It's not possible to read the xAOD::EventInfoContainer from this Context using this key " << m_eventKey);
  }
  const bool has_event = valid(event_opt) && !(**event_opt->ptr()).empty();

  std::vector<SG::ReadHandle<xAOD::CaloRingsContainer>> ringer_containers;
  std::vector<SG::ReadHandle<xAOD::CaloRingsContainer>> truth_ringer_containers;
  std::vector<std::vector<float> *> cl_ring_vecs(m_ringerKeys.size(), nullptr);
  std::vector<std::vector<float> *> truth_cl_ring_vecs(m_truthRingerKeys.size(), nullptr);

  // ----- Calo handles (somente se EnableCaloOutput) -----
  std::optional<SG::ReadHandle<xAOD::ElectronContainer>> electron_container;
  std::optional<SG::ReadHandle<xAOD::SeedContainer>> seed_container;
  std::optional<SG::ReadHandle<xAOD::TruthParticleContainer>> truth_container;
  std::optional<SG::ReadHandle<xAOD::CaloRingsContainer>> ringerL0_container;
  std::optional<SG::ReadHandle<xAOD::CaloClusterContainer>> truth_cluster_container;
  std::optional<SG::ReadHandle<xAOD::ElectronContainer>> truth_electron_container;

  if (m_enableCaloOutput) {
    try_emplace(electron_container, m_electronKey);
    try_emplace(seed_container, m_seedsKey);
    try_emplace(truth_container, m_truthKey);
    try_emplace(ringerL0_container, m_ringerL0Key);
    try_emplace(truth_cluster_container, m_truthClusterKey);
    try_emplace(truth_electron_container, m_truthElectronKey);

    // Cada MSG_FATAL em um if proprio (evita "conflicting declaration 'auto e'")
    if (!valid(electron_container)) {
      MSG_FATAL("It's not possible to read the xAOD::ElectronContainer from this Context using this key " << m_electronKey);
    }
    if (!valid(seed_container)) {
      MSG_FATAL("It's not possible to read the xAOD::SeedContainer from this Context using this key " << m_seedsKey);
    }
    if (!valid(truth_container)) {
      MSG_FATAL("It's not possible to read the xAOD::TruthParticleContainer from this Context using this key " << m_truthKey);
    }
    for (const auto &key : m_ringerKeys)
      ringer_containers.emplace_back(key, ctx);
    for (const auto &key : m_truthRingerKeys)
      truth_ringer_containers.emplace_back(key, ctx);
  }

  // ----- Muon handles (somente se EnableMuonOutput) -----
  std::optional<SG::ReadHandle<xAOD::MuonContainer>> muon_container;
  std::optional<SG::ReadHandle<xAOD::MuonClusterContainer>> muon_cluster_container;
  std::optional<SG::ReadHandle<xAOD::MuonChamberCellContainer>> muon_cell_container;

  if (m_enableMuonOutput) {
    try_emplace(muon_container, m_muonKey);
    if (m_dumpMuonClusters) try_emplace(muon_cluster_container, m_muonClusterKey);
    if (m_dumpMuonCells)    try_emplace(muon_cell_container, m_muonCellsKey);
  }

  auto store = ctx.getStoreGateSvc();
  store->cd();
  TTree *tree = store->tree(m_outputNtupleName.c_str());

  MSG_INFO("Link all branches..." << tree);

  // ===== oficiais =====
  int runNumber = 0, eventNumber = 0;
  float avgmu = 0;
  float cl_eta = 0, cl_phi = 0, cl_e = 0, cl_et = 0, cl_deta = 0, cl_dphi = 0;
  float cl_e0 = 0, cl_e1 = 0, cl_e2 = 0, cl_e3 = 0;
  float cl_ehad1 = 0, cl_ehad2 = 0, cl_ehad3 = 0, cl_etot = 0;
  float cl_e233 = 0, cl_e237 = 0, cl_e277 = 0;
  float cl_emaxs1 = 0, cl_emaxs2 = 0, cl_e2tsts1 = 0;
  float cl_reta = 0, cl_rphi = 0, cl_rhad = 0, cl_rhad1 = 0, cl_eratio = 0;
  float cl_f0 = 0, cl_f1 = 0, cl_f2 = 0, cl_f3 = 0, cl_weta2 = 0;
  float cl_secondR = 0, cl_lambdaCenter = 0, cl_secondLambda = 0;
  float cl_fracMax = 0, cl_lateralMom = 0, cl_longitudinalMom = 0;
  float el_eta = -1, el_et = -1, el_phi = -1;
  bool el_tight = false, el_medium = false, el_loose = false, el_vloose = false;
  float seed_eta = 0, seed_phi = 0;
  std::vector<float> *mc_pdgid = nullptr;
  std::vector<float> *mc_eta = nullptr;
  std::vector<float> *mc_phi = nullptr;
  std::vector<float> *mc_e = nullptr;
  std::vector<float> *mc_et = nullptr;
  std::vector<float> *cl_ringsL0 = nullptr;
  float truth_cl_eta = 0, truth_cl_phi = 0, truth_cl_e = 0, truth_cl_et = 0;
  float truth_cl_deta = 0, truth_cl_dphi = 0;
  float truth_cl_e0 = 0, truth_cl_e1 = 0, truth_cl_e2 = 0, truth_cl_e3 = 0;
  float truth_cl_ehad1 = 0, truth_cl_ehad2 = 0, truth_cl_ehad3 = 0, truth_cl_etot = 0;
  float truth_cl_e233 = 0, truth_cl_e237 = 0, truth_cl_e277 = 0;
  float truth_cl_emaxs1 = 0, truth_cl_emaxs2 = 0, truth_cl_e2tsts1 = 0;
  float truth_cl_reta = 0, truth_cl_rphi = 0, truth_cl_rhad = 0, truth_cl_rhad1 = 0, truth_cl_eratio = 0;
  float truth_cl_f0 = 0, truth_cl_f1 = 0, truth_cl_f2 = 0, truth_cl_f3 = 0, truth_cl_weta2 = 0;
  float truth_cl_secondR = 0, truth_cl_lambdaCenter = 0, truth_cl_secondLambda = 0;
  float truth_cl_fracMax = 0, truth_cl_lateralMom = 0, truth_cl_longitudinalMom = 0;
  float truth_el_eta = -1, truth_el_et = -1, truth_el_phi = -1;
  bool truth_el_tight = false, truth_el_medium = false, truth_el_loose = false, truth_el_vloose = false;

  // ===== muon flat =====
  int mu_n = 0;
  std::vector<float> *mu_pt = nullptr;
  std::vector<float> *mu_eta = nullptr;
  std::vector<float> *mu_phi = nullptr;
  std::vector<float> *mu_e = nullptr;
  std::vector<float> *mu_charge = nullptr;

  // ===== muon cluster flat =====
  int mu_cluster_n = 0;
  std::vector<float> *mu_cluster_e = nullptr;
  std::vector<float> *mu_cluster_et = nullptr;
  std::vector<float> *mu_cluster_eta = nullptr;
  std::vector<float> *mu_cluster_phi = nullptr;
  std::vector<float> *mu_cluster_pt = nullptr;

  // ===== muon chamber flat =====
  int mu_cell_n = 0;
  std::vector<float> *mu_cell_e = nullptr;
  std::vector<float> *mu_cell_et = nullptr;
  std::vector<float> *mu_cell_eta = nullptr;
  std::vector<float> *mu_cell_phi = nullptr;
  std::vector<float> *mu_cell_pt = nullptr;
  std::vector<float> *mu_cell_layer = nullptr;
  std::vector<float> *mu_cell_chamber = nullptr;
  std::vector<float> *mu_cell_sector = nullptr;
  std::vector<float> *mu_cell_det_eta = nullptr;
  std::vector<float> *mu_cell_det_phi = nullptr;
  std::vector<float> *mu_cell_det_r = nullptr;
  std::vector<float> *mu_cell_det_z = nullptr;

  // ===== InitBranch oficiais =====
  InitBranch(tree, "avgmu", &avgmu);
  InitBranch(tree, "EventNumber", &eventNumber);
  InitBranch(tree, "RunNumber", &runNumber);
  InitBranch(tree, "cl_eta", &cl_eta);
  InitBranch(tree, "cl_phi", &cl_phi);
  InitBranch(tree, "cl_e", &cl_e);
  InitBranch(tree, "cl_et", &cl_et);
  InitBranch(tree, "cl_deta", &cl_deta);
  InitBranch(tree, "cl_dphi", &cl_dphi);
  InitBranch(tree, "cl_e0", &cl_e0);
  InitBranch(tree, "cl_e1", &cl_e1);
  InitBranch(tree, "cl_e2", &cl_e2);
  InitBranch(tree, "cl_e3", &cl_e3);
  InitBranch(tree, "cl_ehad1", &cl_ehad1);
  InitBranch(tree, "cl_ehad2", &cl_ehad2);
  InitBranch(tree, "cl_ehad3", &cl_ehad3);
  InitBranch(tree, "cl_etot", &cl_etot);
  InitBranch(tree, "cl_e233", &cl_e233);
  InitBranch(tree, "cl_e237", &cl_e237);
  InitBranch(tree, "cl_e277", &cl_e277);
  InitBranch(tree, "cl_emaxs1", &cl_emaxs1);
  InitBranch(tree, "cl_emaxs2", &cl_emaxs2);
  InitBranch(tree, "cl_e2tsts1", &cl_e2tsts1);
  InitBranch(tree, "cl_reta", &cl_reta);
  InitBranch(tree, "cl_rphi", &cl_rphi);
  InitBranch(tree, "cl_rhad", &cl_rhad);
  InitBranch(tree, "cl_rhad1", &cl_rhad1);
  InitBranch(tree, "cl_eratio", &cl_eratio);
  InitBranch(tree, "cl_f0", &cl_f0);
  InitBranch(tree, "cl_f1", &cl_f1);
  InitBranch(tree, "cl_f2", &cl_f2);
  InitBranch(tree, "cl_f3", &cl_f3);
  InitBranch(tree, "cl_weta2", &cl_weta2);
  InitBranch(tree, "cl_secondR", &cl_secondR);
  InitBranch(tree, "cl_lambdaCenter", &cl_lambdaCenter);
  InitBranch(tree, "cl_secondLambda", &cl_secondLambda);
  InitBranch(tree, "cl_fracMax", &cl_fracMax);
  InitBranch(tree, "cl_lateralMom", &cl_lateralMom);
  InitBranch(tree, "cl_longitudinalMom", &cl_longitudinalMom);
  for (size_t i = 0; i < m_ringerKeys.size(); ++i)
    InitBranch(tree, ("cl_rings_" + m_ringerKeys[i]).c_str(), &cl_ring_vecs[i]);
  InitBranch(tree, "el_eta", &el_eta);
  InitBranch(tree, "el_et", &el_et);
  InitBranch(tree, "el_phi", &el_phi);
  InitBranch(tree, "el_tight", &el_tight);
  InitBranch(tree, "el_medium", &el_medium);
  InitBranch(tree, "el_loose", &el_loose);
  InitBranch(tree, "el_vloose", &el_vloose);
  InitBranch(tree, "seed_eta", &seed_eta);
  InitBranch(tree, "seed_phi", &seed_phi);
  InitBranch(tree, "mc_pdgid", &mc_pdgid);
  InitBranch(tree, "mc_eta", &mc_eta);
  InitBranch(tree, "mc_phi", &mc_phi);
  InitBranch(tree, "mc_e", &mc_e);
  InitBranch(tree, "mc_et", &mc_et);
  InitBranch(tree, "cl_ringsL0", &cl_ringsL0);
  InitBranch(tree, "truth_cl_eta", &truth_cl_eta);
  InitBranch(tree, "truth_cl_phi", &truth_cl_phi);
  InitBranch(tree, "truth_cl_e", &truth_cl_e);
  InitBranch(tree, "truth_cl_et", &truth_cl_et);
  InitBranch(tree, "truth_cl_deta", &truth_cl_deta);
  InitBranch(tree, "truth_cl_dphi", &truth_cl_dphi);
  InitBranch(tree, "truth_cl_e0", &truth_cl_e0);
  InitBranch(tree, "truth_cl_e1", &truth_cl_e1);
  InitBranch(tree, "truth_cl_e2", &truth_cl_e2);
  InitBranch(tree, "truth_cl_e3", &truth_cl_e3);
  InitBranch(tree, "truth_cl_ehad1", &truth_cl_ehad1);
  InitBranch(tree, "truth_cl_ehad2", &truth_cl_ehad2);
  InitBranch(tree, "truth_cl_ehad3", &truth_cl_ehad3);
  InitBranch(tree, "truth_cl_etot", &truth_cl_etot);
  InitBranch(tree, "truth_cl_e233", &truth_cl_e233);
  InitBranch(tree, "truth_cl_e237", &truth_cl_e237);
  InitBranch(tree, "truth_cl_e277", &truth_cl_e277);
  InitBranch(tree, "truth_cl_emaxs1", &truth_cl_emaxs1);
  InitBranch(tree, "truth_cl_emaxs2", &truth_cl_emaxs2);
  InitBranch(tree, "truth_cl_e2tsts1", &truth_cl_e2tsts1);
  InitBranch(tree, "truth_cl_reta", &truth_cl_reta);
  InitBranch(tree, "truth_cl_rphi", &truth_cl_rphi);
  InitBranch(tree, "truth_cl_rhad", &truth_cl_rhad);
  InitBranch(tree, "truth_cl_rhad1", &truth_cl_rhad1);
  InitBranch(tree, "truth_cl_eratio", &truth_cl_eratio);
  InitBranch(tree, "truth_cl_f0", &truth_cl_f0);
  InitBranch(tree, "truth_cl_f1", &truth_cl_f1);
  InitBranch(tree, "truth_cl_f2", &truth_cl_f2);
  InitBranch(tree, "truth_cl_f3", &truth_cl_f3);
  InitBranch(tree, "truth_cl_weta2", &truth_cl_weta2);
  for (size_t i = 0; i < m_truthRingerKeys.size(); ++i)
    InitBranch(tree, ("truth_cl_rings_" + m_truthRingerKeys[i]).c_str(), &truth_cl_ring_vecs[i]);
  InitBranch(tree, "truth_cl_secondR", &truth_cl_secondR);
  InitBranch(tree, "truth_cl_lambdaCenter", &truth_cl_lambdaCenter);
  InitBranch(tree, "truth_cl_secondLambda", &truth_cl_secondLambda);
  InitBranch(tree, "truth_cl_fracMax", &truth_cl_fracMax);
  InitBranch(tree, "truth_cl_lateralMom", &truth_cl_lateralMom);
  InitBranch(tree, "truth_cl_longitudinalMom", &truth_cl_longitudinalMom);
  InitBranch(tree, "truth_el_eta", &truth_el_eta);
  InitBranch(tree, "truth_el_et", &truth_el_et);
  InitBranch(tree, "truth_el_phi", &truth_el_phi);
  InitBranch(tree, "truth_el_tight", &truth_el_tight);
  InitBranch(tree, "truth_el_medium", &truth_el_medium);
  InitBranch(tree, "truth_el_loose", &truth_el_loose);
  InitBranch(tree, "truth_el_vloose", &truth_el_vloose);

  // ===== InitBranch muon =====
  if (m_enableMuonOutput) {
    InitBranch(tree, "mu_n", &mu_n);
    InitBranch(tree, "mu_pt", &mu_pt);
    InitBranch(tree, "mu_eta", &mu_eta);
    InitBranch(tree, "mu_phi", &mu_phi);
    InitBranch(tree, "mu_e", &mu_e);
    InitBranch(tree, "mu_charge", &mu_charge);
    // InitBranch(tree, "mu_author", &mu_author);  // removido
  }
  if (m_enableMuonOutput && m_dumpMuonClusters) {
    InitBranch(tree, "mu_cluster_n", &mu_cluster_n);
    InitBranch(tree, "mu_cluster_e", &mu_cluster_e);
    InitBranch(tree, "mu_cluster_et", &mu_cluster_et);
    InitBranch(tree, "mu_cluster_eta", &mu_cluster_eta);
    InitBranch(tree, "mu_cluster_phi", &mu_cluster_phi);
    InitBranch(tree, "mu_cluster_pt", &mu_cluster_pt);
  }
  if (m_enableMuonOutput && m_dumpMuonCells) {
    InitBranch(tree, "mu_cell_n", &mu_cell_n);
    InitBranch(tree, "mu_cell_e", &mu_cell_e);
    InitBranch(tree, "mu_cell_et", &mu_cell_et);
    InitBranch(tree, "mu_cell_eta", &mu_cell_eta);
    InitBranch(tree, "mu_cell_phi", &mu_cell_phi);
    InitBranch(tree, "mu_cell_pt", &mu_cell_pt);
    InitBranch(tree, "mu_cell_layer", &mu_cell_layer);
    InitBranch(tree, "mu_cell_chamber", &mu_cell_chamber);
    InitBranch(tree, "mu_cell_sector", &mu_cell_sector);
    InitBranch(tree, "mu_cell_det_eta", &mu_cell_det_eta);
    InitBranch(tree, "mu_cell_det_phi", &mu_cell_det_phi);
    InitBranch(tree, "mu_cell_det_r", &mu_cell_det_r);
    InitBranch(tree, "mu_cell_det_z", &mu_cell_det_z);
  }

  // ==================================================================
  // MODO CALO/ELETRON (1 entry por elétron)
  // ==================================================================
  if (m_enableCaloOutput) {
    if (!has_event) {
      MSG_WARNING("EventInfoContainer is empty for this event; skipping it.");
      return StatusCode::SUCCESS;
    }
    auto evt = (**event_opt->ptr()).front();

    for (auto el : **electron_container->ptr())
    {
      mc_pdgid->clear(); mc_eta->clear(); mc_phi->clear(); mc_e->clear(); mc_et->clear();
      cl_ringsL0->clear();

      truth_cl_eta = truth_cl_phi = truth_cl_e = truth_cl_et = 0;
      truth_cl_deta = truth_cl_dphi = 0;
      truth_cl_e0 = truth_cl_e1 = truth_cl_e2 = truth_cl_e3 = 0;
      truth_cl_ehad1 = truth_cl_ehad2 = truth_cl_ehad3 = truth_cl_etot = 0;
      truth_cl_e233 = truth_cl_e237 = truth_cl_e277 = 0;
      truth_cl_emaxs1 = truth_cl_emaxs2 = truth_cl_e2tsts1 = 0;
      truth_cl_reta = truth_cl_rphi = truth_cl_rhad = truth_cl_rhad1 = truth_cl_eratio = 0;
      truth_cl_f0 = truth_cl_f1 = truth_cl_f2 = truth_cl_f3 = truth_cl_weta2 = 0;
      truth_cl_secondR = truth_cl_lambdaCenter = truth_cl_secondLambda = 0;
      truth_cl_fracMax = truth_cl_lateralMom = truth_cl_longitudinalMom = 0;
      truth_el_eta = truth_el_et = truth_el_phi = -1;
      truth_el_tight = truth_el_medium = truth_el_loose = truth_el_vloose = false;

      auto clus = el->caloCluster();
      if (!clus) continue;   // eletron sem cluster associado

      const xAOD::CaloRings *cl_ringerL0 = nullptr;
      if (valid(ringerL0_container)) {
        for (auto ring : **ringerL0_container->ptr())
          if (ring->caloCluster() == clus) { cl_ringerL0 = ring; break; }
      }

      const xAOD::CaloCluster *truth_clus = nullptr;
      if (valid(truth_cluster_container)) {
        for (auto tr_cl : **truth_cluster_container->ptr())
          if (tr_cl->seed() == clus->seed()) { truth_clus = tr_cl; break; }
      }
      for (size_t i = 0; i < m_ringerKeys.size(); ++i) {
        cl_ring_vecs[i]->clear();
        if (!ringer_containers[i].isValid()) continue;
        for (auto ring : **ringer_containers[i].ptr())
          if (ring->caloCluster() == clus) {
            for (auto r : ring->rings()) cl_ring_vecs[i]->push_back(r);
            break;
          }
      }
      for (size_t i = 0; i < m_truthRingerKeys.size(); ++i) {
        truth_cl_ring_vecs[i]->clear();
        if (!truth_ringer_containers[i].isValid() || !truth_clus) continue;
        for (auto ring : **truth_ringer_containers[i].ptr())
          if (ring->caloCluster() == truth_clus) {
            for (auto r : ring->rings()) truth_cl_ring_vecs[i]->push_back(r);
            break;
          }
      }

      const xAOD::Electron *truth_el = nullptr;
      if (valid(truth_electron_container)) {
        for (auto tr_el : **truth_electron_container->ptr())
          if (tr_el->caloCluster() && tr_el->caloCluster()->seed() == clus->seed()) { truth_el = tr_el; break; }
      }

      avgmu = evt->averageInteractionsPerCrossing();
      runNumber = evt->runNumber();
      eventNumber = evt->eventNumber();
      cl_eta = clus->eta(); cl_phi = clus->phi(); cl_e = clus->e(); cl_et = clus->et();
      cl_deta = clus->deltaEta(); cl_dphi = clus->deltaPhi();
      cl_e0 = clus->e0(); cl_e1 = clus->e1(); cl_e2 = clus->e2(); cl_e3 = clus->e3();
      cl_ehad1 = clus->ehad1(); cl_ehad2 = clus->ehad2(); cl_ehad3 = clus->ehad3();
      cl_etot = clus->etot();
      cl_e233 = clus->e233(); cl_e237 = clus->e237(); cl_e277 = clus->e277();
      cl_emaxs1 = clus->emaxs1(); cl_emaxs2 = clus->emaxs2(); cl_e2tsts1 = clus->e2tsts1();
      cl_reta = clus->reta(); cl_rphi = clus->rphi();
      cl_rhad = clus->rhad(); cl_rhad1 = clus->rhad1(); cl_eratio = clus->eratio();
      cl_f0 = clus->f0(); cl_f1 = clus->f1(); cl_f2 = clus->f2(); cl_f3 = clus->f3();
      cl_weta2 = clus->weta2();
      cl_secondR = clus->secondR(); cl_lambdaCenter = clus->lambdaCenter();
      cl_secondLambda = clus->secondLambda(); cl_fracMax = clus->fracMax();
      cl_lateralMom = clus->lateralMom(); cl_longitudinalMom = clus->longitudinalMom();

      if (cl_ringerL0)
        for (auto ring : cl_ringerL0->rings()) cl_ringsL0->push_back(ring);

      if (truth_clus) {
        truth_cl_eta = truth_clus->eta(); truth_cl_phi = truth_clus->phi();
        truth_cl_e = truth_clus->e(); truth_cl_et = truth_clus->et();
        truth_cl_deta = truth_clus->deltaEta(); truth_cl_dphi = truth_clus->deltaPhi();
        truth_cl_e0 = truth_clus->e0(); truth_cl_e1 = truth_clus->e1();
        truth_cl_e2 = truth_clus->e2(); truth_cl_e3 = truth_clus->e3();
        truth_cl_ehad1 = truth_clus->ehad1(); truth_cl_ehad2 = truth_clus->ehad2();
        truth_cl_ehad3 = truth_clus->ehad3(); truth_cl_etot = truth_clus->etot();
        truth_cl_e233 = truth_clus->e233(); truth_cl_e237 = truth_clus->e237();
        truth_cl_e277 = truth_clus->e277();
        truth_cl_emaxs1 = truth_clus->emaxs1(); truth_cl_emaxs2 = truth_clus->emaxs2();
        truth_cl_e2tsts1 = truth_clus->e2tsts1();
        truth_cl_reta = truth_clus->reta(); truth_cl_rphi = truth_clus->rphi();
        truth_cl_rhad = truth_clus->rhad(); truth_cl_rhad1 = truth_clus->rhad1();
        truth_cl_eratio = truth_clus->eratio();
        truth_cl_f0 = truth_clus->f0(); truth_cl_f1 = truth_clus->f1();
        truth_cl_f2 = truth_clus->f2(); truth_cl_f3 = truth_clus->f3();
        truth_cl_weta2 = truth_clus->weta2();
        truth_cl_secondR = truth_clus->secondR();
        truth_cl_lambdaCenter = truth_clus->lambdaCenter();
        truth_cl_secondLambda = truth_clus->secondLambda();
        truth_cl_fracMax = truth_clus->fracMax();
        truth_cl_lateralMom = truth_clus->lateralMom();
        truth_cl_longitudinalMom = truth_clus->longitudinalMom();
      }

      if (truth_el) {
        truth_el_eta = truth_el->eta(); truth_el_et = truth_el->et();
        truth_el_phi = truth_el->phi();
        truth_el_tight = truth_el->isTight(); truth_el_medium = truth_el->isMedium();
        truth_el_loose = truth_el->isLoose(); truth_el_vloose = truth_el->isVeryLoose();
      }
      el_tight = el->isTight(); el_medium = el->isMedium();
      el_loose = el->isLoose(); el_vloose = el->isVeryLoose();
      el_et = el->et(); el_eta = el->eta(); el_phi = el->phi();

      auto seed = clus->seed();
      seed_eta = seed->eta(); seed_phi = seed->phi();
      for (auto mc : **truth_container->ptr())
        if (mc->seedid() == seed->id()) {
          mc_pdgid->push_back(mc->pdgid());
          mc_eta->push_back(mc->eta());
          mc_phi->push_back(mc->phi());
          mc_e->push_back(mc->e());
          mc_et->push_back(mc->et());
        }

      // ===== muon flat =====
      if (m_enableMuonOutput && valid(muon_container)) {
        mu_n = 0;
        mu_pt->clear(); mu_eta->clear(); mu_phi->clear();
        mu_e->clear(); mu_charge->clear();
        for (auto mu : **muon_container->ptr()) {
          mu_pt->push_back(mu->pt());
          mu_eta->push_back(mu->eta());
          mu_phi->push_back(mu->phi());
          mu_e->push_back(mu->e());
          mu_charge->push_back(mu->charge());
          // mu->author() NAO existe em xAOD::Muon
          ++mu_n;
        }
      }
      // ===== muon cluster flat =====
      // MuonCluster: usa energy() e pt(); nao possui e() nem et()
      if (m_enableMuonOutput && m_dumpMuonClusters && valid(muon_cluster_container)) {
        mu_cluster_n = 0;
        mu_cluster_e->clear(); mu_cluster_et->clear(); mu_cluster_eta->clear();
        mu_cluster_phi->clear(); mu_cluster_pt->clear();
        for (auto mc : **muon_cluster_container->ptr()) {
          mu_cluster_e->push_back(mc->energy());     // was mc->e()
          mu_cluster_et->push_back(mc->pt());        // was mc->et() -> usa pt como proxy
          mu_cluster_eta->push_back(mc->eta());
          mu_cluster_phi->push_back(mc->phi());
          mu_cluster_pt->push_back(mc->pt());
          ++mu_cluster_n;
        }
      }
      // ===== muon chamber cell flat =====
      // MuonChamberCell: usa campos publicos m_energy, m_eta, m_layer
      if (m_enableMuonOutput && m_dumpMuonCells && valid(muon_cell_container)) {
        mu_cell_n = 0;
        mu_cell_e->clear(); mu_cell_et->clear(); mu_cell_eta->clear();
        mu_cell_phi->clear(); mu_cell_pt->clear();
        mu_cell_layer->clear(); mu_cell_chamber->clear(); mu_cell_sector->clear();
        mu_cell_det_eta->clear(); mu_cell_det_phi->clear();
        mu_cell_det_r->clear(); mu_cell_det_z->clear();
        for (auto cell : **muon_cell_container->ptr()) {
          const float cell_e   = cell->m_energy;
          const float cell_eta = cell->m_eta;
          const float cell_phi = cell->phi();                 // getter existe
          const float cell_et  = cell_e / std::cosh(cell_eta);
          const float cell_pt  = cell_et;                     // aproximacao

          mu_cell_e->push_back(cell_e);
          mu_cell_et->push_back(cell_et);
          mu_cell_eta->push_back(cell_eta);
          mu_cell_phi->push_back(cell_phi);
          mu_cell_pt->push_back(cell_pt);
          mu_cell_layer->push_back(static_cast<float>(cell->m_layer));
          mu_cell_chamber->push_back(0.f);   // nao existe no MuonChamberCell
          mu_cell_sector->push_back(0.f);    // nao existe no MuonChamberCell

          const xAOD::MuonChamberDescriptor *det = cell->descriptor();
          if (det) {
            // MuonChamberDescriptor expoe x(), y(), z(); eta/phi/r sao calculados
            const float dx = det->x();
            const float dy = det->y();
            const float dz = det->z();
            const float dr = std::sqrt(dx*dx + dy*dy);
            const float deta = (dr > 0.f) ? std::asinh(dz / dr) : 0.f;
            const float dphi = std::atan2(dy, dx);
            mu_cell_det_eta->push_back(deta);
            mu_cell_det_phi->push_back(dphi);
            mu_cell_det_r->push_back(dr);
            mu_cell_det_z->push_back(dz);
          } else {
            mu_cell_det_eta->push_back(0.f);
            mu_cell_det_phi->push_back(0.f);
            mu_cell_det_r->push_back(0.f);
            mu_cell_det_z->push_back(0.f);
          }
          ++mu_cell_n;
        }
      }

      tree->Fill();
    }
  }
  // ==================================================================
  // MODO MUON STANDALONE (1 entry por evento)
  // ==================================================================
  else if (m_enableMuonOutput) {
    mu_n = 0;
    if (mu_pt) mu_pt->clear();
    if (mu_eta) mu_eta->clear();
    if (mu_phi) mu_phi->clear();
    if (mu_e) mu_e->clear();
    if (mu_charge) mu_charge->clear();

    if (valid(muon_container)) {
      for (auto mu : **muon_container->ptr()) {
        mu_pt->push_back(mu->pt());
        mu_eta->push_back(mu->eta());
        mu_phi->push_back(mu->phi());
        mu_e->push_back(mu->e());
        mu_charge->push_back(mu->charge());
        // mu->author() NAO existe em xAOD::Muon
        ++mu_n;
      }
    }

    if (m_dumpMuonClusters) {
      mu_cluster_n = 0;
      if (mu_cluster_e) mu_cluster_e->clear();
      if (mu_cluster_et) mu_cluster_et->clear();
      if (mu_cluster_eta) mu_cluster_eta->clear();
      if (mu_cluster_phi) mu_cluster_phi->clear();
      if (mu_cluster_pt) mu_cluster_pt->clear();
      if (valid(muon_cluster_container)) {
        for (auto mc : **muon_cluster_container->ptr()) {
          mu_cluster_e->push_back(mc->energy());   // was mc->e()
          mu_cluster_et->push_back(mc->pt());      // was mc->et()
          mu_cluster_eta->push_back(mc->eta());
          mu_cluster_phi->push_back(mc->phi());
          mu_cluster_pt->push_back(mc->pt());
          ++mu_cluster_n;
        }
      }
    }

    if (m_dumpMuonCells) {
      mu_cell_n = 0;
      if (mu_cell_e) mu_cell_e->clear();
      if (mu_cell_et) mu_cell_et->clear();
      if (mu_cell_eta) mu_cell_eta->clear();
      if (mu_cell_phi) mu_cell_phi->clear();
      if (mu_cell_pt) mu_cell_pt->clear();
      if (mu_cell_layer) mu_cell_layer->clear();
      if (mu_cell_chamber) mu_cell_chamber->clear();
      if (mu_cell_sector) mu_cell_sector->clear();
      if (mu_cell_det_eta) mu_cell_det_eta->clear();
      if (mu_cell_det_phi) mu_cell_det_phi->clear();
      if (mu_cell_det_r) mu_cell_det_r->clear();
      if (mu_cell_det_z) mu_cell_det_z->clear();
      if (valid(muon_cell_container)) {
        for (auto cell : **muon_cell_container->ptr()) {
          const float cell_e   = cell->m_energy;
          const float cell_eta = cell->m_eta;
          const float cell_phi = cell->phi();
          const float cell_et  = cell_e / std::cosh(cell_eta);
          const float cell_pt  = cell_et;

          mu_cell_e->push_back(cell_e);
          mu_cell_et->push_back(cell_et);
          mu_cell_eta->push_back(cell_eta);
          mu_cell_phi->push_back(cell_phi);
          mu_cell_pt->push_back(cell_pt);
          mu_cell_layer->push_back(static_cast<float>(cell->m_layer));
          mu_cell_chamber->push_back(0.f);
          mu_cell_sector->push_back(0.f);

          const xAOD::MuonChamberDescriptor *det = cell->descriptor();
          if (det) {
            const float dx = det->x();
            const float dy = det->y();
            const float dz = det->z();
            const float dr = std::sqrt(dx*dx + dy*dy);
            const float deta = (dr > 0.f) ? std::asinh(dz / dr) : 0.f;
            const float dphi = std::atan2(dy, dx);
            mu_cell_det_eta->push_back(deta);
            mu_cell_det_phi->push_back(dphi);
            mu_cell_det_r->push_back(dr);
            mu_cell_det_z->push_back(dz);
          } else {
            mu_cell_det_eta->push_back(0.f);
            mu_cell_det_phi->push_back(0.f);
            mu_cell_det_r->push_back(0.f);
            mu_cell_det_z->push_back(0.f);
          }
          ++mu_cell_n;
        }
      }
    }

    // zera calo
    cl_eta = cl_phi = cl_e = cl_et = 0;
    el_eta = el_et = el_phi = -1;
    el_tight = el_medium = el_loose = el_vloose = false;
    truth_el_eta = truth_el_et = truth_el_phi = -1;
    truth_el_tight = truth_el_medium = truth_el_loose = truth_el_vloose = false;
    seed_eta = seed_phi = 0;

    if (has_event) {
      auto evt = (**event_opt->ptr()).front();
      avgmu = evt->averageInteractionsPerCrossing();
      runNumber = evt->runNumber();
      eventNumber = evt->eventNumber();
    } else {
      // AOD sem EventInfo no contexto (ex.: gerado so com muons)
      avgmu = -1;
      runNumber = -1;
      eventNumber = -1;
    }

    tree->Fill();
  }

  return StatusCode::SUCCESS;
}

//!=====================================================================

template <class T>
void RootStreamNtupleMaker::InitBranch(TTree *fChain, std::string branch_name, T *param) const
{
  std::string bname = branch_name;
  if (fChain->GetAlias(bname.c_str()))
    bname = std::string(fChain->GetAlias(bname.c_str()));
  if (!fChain->FindBranch(bname.c_str())) {
    MSG_WARNING("unknown branch " << bname);
    return;
  }
  fChain->SetBranchStatus(bname.c_str(), 1.);
  fChain->SetBranchAddress(bname.c_str(), param);
}
