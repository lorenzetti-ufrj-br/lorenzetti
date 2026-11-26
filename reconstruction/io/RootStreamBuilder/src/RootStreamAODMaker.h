#ifndef RootStreamAODMaker_h
#define RootStreamAODMaker_h

#include "CaloCell/enumeration.h"
#include "EventInfo/EventInfo.h"
#include "EventInfo/Seed.h"
#include "CaloRings/CaloRings.h"
#include "CaloCluster/CaloCluster.h"
#include "Egamma/Electron.h"
#include "TruthParticle/TruthParticle.h"
#include "Egamma/ElectronConverter.h"
#include "CaloCluster/CaloClusterConverter.h"
#include "CaloCell/CaloCellConverter.h"
#include "CaloCell/CaloDetDescriptorConverter.h"
#include "CaloRings/CaloRingsConverter.h"
#include "TruthParticle/TruthParticleConverter.h"
#include "EventInfo/EventInfoConverter.h"
#include "EventInfo/SeedConverter.h"
#include "GaugiKernel/StatusCode.h"
#include "GaugiKernel/DataHandle.h"
#include "GaugiKernel/Algorithm.h"
#include "GaugiKernel/DataHandle.h"

// --- Aditivo: headers de muon ---
#include "Muon/Muon.h"
#include "Muon/MuonContainer.h"
#include "Muon/MuonConverter.h"
#include "MuonCell/MuonChamberCell.h"
#include "MuonCell/MuonChamberCellContainer.h"
#include "MuonCell/MuonChamberConverter.h"
#include "MuonCell/MuonChamberDescriptorConverter.h"
#include "MuonCluster/MuonCluster.h"
#include "MuonCluster/MuonClusterContainer.h"
#include "MuonCluster/MuonClusterConverter.h"

/**
 * @class RootStreamAODMaker
 * @brief Algorithm to stream AOD content to a ROOT file.
 *
 * Serializes high-level reconstructed objects (Clusters, Electrons, Rings)
 * into a ROOT TTree for permanent storage.
 *
 * --- Muon (todas as branches da versão antiga) ---
 * As branches de muon são SEMPRE criadas quando EnableMuonOutput=true:
 *   - MuonContainer_<key>
 *   - MuonClusterContainer_<key>
 *   - MuonChamberCellContainer_<key>
 *   - MuonChamberDetDescriptorContainer_<key>
 * As flags DumpMuonCells / DumpMuonClusters controlam apenas o CONTEÚDO
 * (se preenche ou deixa vazio), mantendo o schema fixo do TTree.
 */
class RootStreamAODMaker : public Gaugi::Algorithm
{
public:
  /** Constructor **/
  RootStreamAODMaker(std::string);

  virtual ~RootStreamAODMaker();

  virtual StatusCode initialize() override;

  virtual StatusCode bookHistograms(SG::EventContext &ctx) const override;

  virtual StatusCode pre_execute(SG::EventContext &ctx) const override;

  virtual StatusCode execute(SG::EventContext &ctx, const G4Step *step) const override;

  virtual StatusCode execute(SG::EventContext &ctx, int /*evt*/) const override;

  virtual StatusCode post_execute(SG::EventContext &ctx) const override;

  virtual StatusCode fillHistograms(SG::EventContext &ctx) const override;

  virtual StatusCode finalize() override;

private:
  StatusCode serialize(SG::EventContext &ctx) const;

  template <class T>
  void InitBranch(TTree *fChain, std::string branch_name, T *param) const;

  // --- Metodos oficiais (PRESERVADOS) ---
  void serializeCaloCluster(SG::EventContext &ctx,
                            std::string key,
                            std::vector<xAOD::CaloCluster_t> *container_t,
                            std::vector<xAOD::CaloCell_t> *container_cells_t,
                            std::vector<xAOD::CaloDetDescriptor_t> *container_descriptor_t,
                            bool dump_descriptor = true) const;

  void serializeCaloRings(SG::EventContext &ctx,
                          std::string key,
                          std::vector<xAOD::CaloRings_t> *container_t) const;

  void serializeElectrons(SG::EventContext &ctx,
                          std::string key,
                          std::vector<xAOD::Electron_t> *container_t) const;

  void serializeEventInfo(SG::EventContext &ctx,
                          std::string key,
                          std::vector<xAOD::EventInfo_t> *container_t) const;

  void serializeSeeds(SG::EventContext &ctx,
                      std::string key,
                      std::vector<xAOD::Seed_t> *container_t) const;

  void serializeTruthParticle(SG::EventContext &ctx,
                              std::string key,
                              std::vector<xAOD::TruthParticle_t> *container_t) const;

  void serializeCells(const xAOD::CaloCluster *clus,
                      std::vector<xAOD::CaloCell_t> *container_t,
                      std::vector<xAOD::CaloDetDescriptor_t> *container_descriptor_t,
                      std::map<unsigned long int, const xAOD::CaloCell *> &cell_map,
                      bool dump_descriptor = true) const;

  // --- Metodos aditivos de muon ---
  void serializeMuonCells(SG::EventContext &ctx,
                          std::string key,
                          std::vector<xAOD::MuonChamber_t> *container_t,
                          std::vector<xAOD::MuonChamberDescriptor_t> *container_descriptor_t) const;

  void serializeMuonClusters(SG::EventContext &ctx,
                             std::string key,
                             std::vector<xAOD::MuonCluster_t> *container_t) const;

  void serializeMuons(SG::EventContext &ctx,
                      std::string key,
                      std::vector<xAOD::Muon_t> *container_t) const;

  std::string m_ntupleName;

  // --- Oficiais: calorimetro ---
  std::string m_inputCellsKey;
  std::string m_inputEventKey;
  std::string m_inputSeedsKey;
  std::string m_inputClusterKey;
  std::string m_inputRingerKey;
  std::string m_inputRingerL0Key;
  std::string m_inputTruthKey;
  std::string m_inputTruthCellsKey;
  std::string m_inputTruthClusterKey;
  std::string m_inputTruthRingerKey;
  std::string m_inputElectronKey;
  std::string m_inputTruthElectronKey;

  std::string m_outputCellsKey;
  std::string m_outputEventKey;
  std::string m_outputSeedsKey;
  std::string m_outputClusterKey;
  std::string m_outputRingerKey;
  std::string m_outputRingerL0Key;
  std::string m_outputTruthKey;
  std::string m_outputElectronKey;
  std::string m_outputTruthCellsKey;
  std::string m_outputTruthClusterKey;
  std::string m_outputTruthRingerKey;
  std::string m_outputTruthElectronKey;

  std::vector<std::string> m_inputRingerKeys;
  std::vector<std::string> m_outputRingerKeys;
  std::vector<std::string> m_inputTruthRingerKeys;
  std::vector<std::string> m_outputTruthRingerKeys;

  // --- Aditivo: muon ---
  std::string m_inputMuonCellsKey;
  std::string m_inputMuonClusterKey;
  std::string m_inputMuonKey;

  std::string m_outputMuonCellsKey;
  std::string m_outputMuonClusterKey;
  std::string m_outputMuonKey;

  // --- Flags ---
  bool m_dumpCells;             // oficial
  bool m_enableCaloOutput;      // aditivo (default true)
  bool m_enableMuonOutput;      // aditivo (default true)
  bool m_dumpMuonCells;         // aditivo (default false) — controla só conteúdo
  bool m_dumpMuonClusters;      // aditivo (default false) — controla só conteúdo
  int m_outputLevel;            // oficial
};

#endif
