#ifndef CaloHitPileupMerge_h
#define CaloHitPileupMerge_h

#include "GaugiKernel/Algorithm.h"
#include "CaloHit/CaloHitContainer.h"
#include "CaloHit/CaloHitConverter.h"
#include "EventInfo/EventInfoContainer.h"
#include "TRandom3.h"

#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>


/**
 * @class CaloHitPileupMerge
 * @brief Algorithm to overlay pileup events onto a hard-scatter event.
 *
 * Reads simulated hits from minimum-bias (MinBias) events and adds their BC=0
 * energy deposits (and Tile dual-readout PMT deposits when enabled) onto the
 * hard-scatter signal hits across the configured bunch-crossing window.
 */
class CaloHitPileupMerge : public Gaugi::Algorithm
{
  public:
    CaloHitPileupMerge( std::string name );
    virtual ~CaloHitPileupMerge() = default;

    virtual StatusCode initialize() override;
    virtual StatusCode bookHistograms( SG::EventContext &ctx ) const override;
    virtual StatusCode pre_execute( SG::EventContext &ctx ) const override;
    virtual StatusCode execute( SG::EventContext &ctx, const G4Step *step ) const override;
    virtual StatusCode execute( SG::EventContext &ctx, int evt ) const override;
    virtual StatusCode post_execute( SG::EventContext &ctx ) const override;
    virtual StatusCode fillHistograms( SG::EventContext &ctx ) const override;
    virtual StatusCode finalize() override;

  private:
    StatusCode merge( SG::EventContext &ctx,
                      std::unordered_map<unsigned long int, xAOD::CaloHit*> &hit_map,
                      float &avgMu ) const;

    std::string m_inputHitsKey;
    std::string m_outputHitsKey;
    std::string m_pileupHitsKey;
    std::string m_inputEventKey;
    std::string m_outputEventKey;

    std::string m_chainKey;
    std::string m_branchName;

    mutable std::mutex m_stateMutex; //!
    mutable TRandom3 m_rng;          //!
    float m_pileupAvg;
    float m_pileupSigma;
    int   m_seed;
    float m_trunc_mu;
    int   m_bcid_start;
    int   m_bcid_end;

    std::vector<std::string> m_pileupFiles;
    std::string m_ntupleName;
    int m_startEntry;
    mutable long long m_currentEntry;
};

#endif
