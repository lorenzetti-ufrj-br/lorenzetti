#ifndef ROOTSTREAMNTUPLEMAKER_H
#define ROOTSTREAMNTUPLEMAKER_H

#include "GaugiKernel/Algorithm.h"
#include "CaloCell/enumeration.h"
#include "EventInfo/EventInfo.h"
#include "TruthParticle/TruthParticle.h"
#include "CaloCluster/CaloCluster.h"
#include "CaloRings/CaloRings.h"
#include "Egamma/Electron.h"
#include "TTree.h"
#include <vector>
#include <string>

/**
 * @class RootStreamNtupleMaker
 * @brief Flat ntuple maker (TTree) — calo/electron + FULL muon set.
 */
class RootStreamNtupleMaker : public Gaugi::Algorithm
{
public:
  RootStreamNtupleMaker(std::string);
  virtual ~RootStreamNtupleMaker();

  virtual StatusCode initialize() override;
  virtual StatusCode bookHistograms(SG::EventContext &ctx) const override;
  virtual StatusCode pre_execute(SG::EventContext &ctx) const override;
  virtual StatusCode execute(SG::EventContext &ctx, const G4Step *step) const override;
  virtual StatusCode execute(SG::EventContext &ctx, int evt) const override;
  virtual StatusCode post_execute(SG::EventContext &ctx) const override;
  virtual StatusCode fillHistograms(SG::EventContext &ctx) const override;
  virtual StatusCode finalize() override;

private:
  template <class T>
  void InitBranch(TTree *fChain, std::string branch_name, T *param) const;

  // --- Oficiais: calorimetro ---
  std::string m_seedsKey;
  std::string m_eventKey;
  std::string m_truthKey;
  std::string m_clusterKey;
  std::string m_ringerKey;
  std::string m_electronKey;
  std::string m_ringerL0Key;
  std::string m_truthClusterKey;
  std::string m_truthRingerKey;
  std::string m_truthElectronKey;
  std::string m_outputNtupleName;

  std::vector<std::string> m_ringerKeys;
  std::vector<std::string> m_truthRingerKeys;

  // --- Muon ---
  std::string m_muonKey;
  std::string m_muonClusterKey;
  std::string m_muonCellsKey;
  bool m_enableCaloOutput;
  bool m_enableMuonOutput;
  bool m_dumpMuonClusters;
  bool m_dumpMuonCells;

  int m_outputLevel;
};

#endif
