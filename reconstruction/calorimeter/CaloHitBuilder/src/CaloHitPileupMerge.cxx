#include "CaloHitPileupMerge.h"
#include "GaugiKernel/Timer.h"
#include "TChain.h"
#include "TFile.h"

#include <algorithm>
#include <memory>

using namespace SG;
using namespace Gaugi;


namespace {

struct BranchBufferGuard {
  TChain *chain = nullptr;
  std::vector<xAOD::CaloHit_t> *hits = nullptr;

  explicit BranchBufferGuard( TChain *c ) : chain(c) {}
  ~BranchBufferGuard() {
    if (chain) {
      chain->ResetBranchAddresses();
    }
    delete hits;
  }

  BranchBufferGuard(const BranchBufferGuard&) = delete;
  BranchBufferGuard& operator=(const BranchBufferGuard&) = delete;
};

} // namespace


CaloHitPileupMerge::CaloHitPileupMerge( std::string name ) :
  IMsgService(name),
  Algorithm(),
  m_rng(128),
  m_startEntry(-1),
  m_currentEntry(-1)
{
  declareProperty( "InputHitsKey"   , m_inputHitsKey="Hits"             );
  declareProperty( "OutputHitsKey"  , m_outputHitsKey="Hits_Merged"     );
  declareProperty( "PileupHitsKey"  , m_pileupHitsKey="Hits"            );
  declareProperty( "InputEventKey"  , m_inputEventKey="Events"          );
  declareProperty( "OutputEventKey" , m_outputEventKey="Events_Merged"  );
  declareProperty( "OutputLevel"    , m_outputLevel=1                   );
  declareProperty( "PileupAvg"      , m_pileupAvg=0.0f                  );
  declareProperty( "PileupSigma"    , m_pileupSigma=0.0f                );
  declareProperty( "TruncMu"        , m_trunc_mu=1000.0f                );
  declareProperty( "Seed"           , m_seed=0                          );
  declareProperty( "BunchIdStart"   , m_bcid_start=-21                  );
  declareProperty( "BunchIdEnd"     , m_bcid_end=7                      );
  declareProperty( "NtupleName"     , m_ntupleName="CollectionTree"     );
  declareProperty( "PileupFiles"    , m_pileupFiles={}                  );
  declareProperty( "StartEntry"     , m_startEntry=-1                   );
}

//!=====================================================================

StatusCode CaloHitPileupMerge::initialize()
{
  CHECK_INIT();
  setMsgLevel(m_outputLevel);

  if (m_bcid_end < m_bcid_start) {
    MSG_FATAL("Invalid bunch-crossing window: BunchIdEnd (" << m_bcid_end
              << ") < BunchIdStart (" << m_bcid_start << ").");
    return StatusCode::FAILURE;
  }

  m_rng.SetSeed(static_cast<UInt_t>(m_seed));
  m_currentEntry = -1;
  m_chainKey = name() + "_minbias_chain";
  m_branchName = "CaloHitContainer_" + (m_pileupHitsKey.empty() ? "Hits" : m_pileupHitsKey);
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::finalize()
{
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::bookHistograms( EventContext &ctx ) const
{
  if (m_pileupFiles.empty()) {
    MSG_FATAL("No MinBias pileup files configured (PileupFiles is empty).");
    return StatusCode::FAILURE;
  }

  MSG_INFO("Loading MinBias pileup files...");
  auto *chain = new TChain(m_ntupleName.c_str());
  for (const auto &path : m_pileupFiles) {
    if (!path.empty()) {
      chain->Add(path.c_str());
    }
  }

  // Register on StoreGate so StoreGate owns and frees the per-context TChain
  auto store = ctx.getStoreGateSvc();
  store->decorate(m_chainKey, chain);

  const int nFiles = chain->GetListOfFiles() ? chain->GetListOfFiles()->GetEntries() : 0;
  if (nFiles == 0 || chain->GetEntries() <= 0) {
    MSG_FATAL("MinBias TChain has no readable entries (files=" << nFiles << ").");
    return StatusCode::FAILURE;
  }

  if (chain->LoadTree(0) < 0) {
    MSG_FATAL("Failed to load first tree in MinBias TChain.");
    return StatusCode::FAILURE;
  }

  if (!chain->FindBranch(m_branchName.c_str())) {
    MSG_FATAL("Branch '" << m_branchName << "' not found in MinBias TChain '" << m_ntupleName << "'.");
    return StatusCode::FAILURE;
  }

  chain->SetCacheSize(30 * 1024 * 1024); // 30 MB prefetch buffer for sequential streaming
  chain->SetBranchStatus("*", 0);
  chain->SetBranchStatus(m_branchName.c_str(), 1);
  chain->SetBranchStatus((m_branchName + ".*").c_str(), 1);

  MSG_INFO("MinBias chain initialized with " << nFiles << " file(s) and "
           << chain->GetEntries() << " entries (branch='" << m_branchName << "').");
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::pre_execute( EventContext &/*ctx*/ ) const
{
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::execute( EventContext &/*ctx*/, const G4Step * /*step*/ ) const
{
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::execute( EventContext &ctx, int /*evt*/ ) const
{
  return post_execute(ctx);
}

//!=====================================================================

StatusCode CaloHitPileupMerge::post_execute( EventContext &ctx ) const
{
  Timer timer;
  timer.start();

  SG::ReadHandle<xAOD::CaloHitContainer> container(m_inputHitsKey, ctx);
  if (!container.isValid()) {
    MSG_FATAL("It's not possible to read xAOD::CaloHitContainer with key " << m_inputHitsKey);
    return StatusCode::FAILURE;
  }

  auto out_hits = std::make_unique<xAOD::CaloHitContainer>();
  std::unordered_map<unsigned long int, xAOD::CaloHit*> hit_map;
  hit_map.reserve(container.ptr()->size() * 2);

  for (const auto *const_hit : **container.ptr()) {
    auto *hit = const_hit->copy();
    hit_map[hit->hash()] = hit;
    out_hits->push_back(hit);
  }

  float nPileupMean = 0.0f;
  if (merge(ctx, hit_map, nPileupMean).isFailure()) {
    return StatusCode::FAILURE;
  }
  MSG_INFO("Pileup merge completed. Effective <mu>: " << nPileupMean);

  // Record merged hits container
  {
    MSG_DEBUG("Writing merged hits container: " << m_outputHitsKey);
    SG::WriteHandle<xAOD::CaloHitContainer> hits(m_outputHitsKey, ctx);
    hits.record(std::move(out_hits));
  }

  // Record merged EventInfo container
  {
    MSG_DEBUG("Writing merged event info: " << m_outputEventKey << " with avgmu=" << nPileupMean);
    SG::ReadHandle<xAOD::EventInfoContainer> event(m_inputEventKey, ctx);
    if (!event.isValid() || event->empty()) {
      MSG_FATAL("It's not possible to read xAOD::EventInfoContainer with key " << m_inputEventKey);
      return StatusCode::FAILURE;
    }

    const auto *const_evt = (**event.ptr()).front();
    SG::WriteHandle<xAOD::EventInfoContainer> output_events(m_outputEventKey, ctx);
    output_events.record(std::make_unique<xAOD::EventInfoContainer>());
    auto *evt = new xAOD::EventInfo();
    evt->setRunNumber(const_evt->runNumber());
    evt->setEventNumber(const_evt->eventNumber());
    evt->setTotalEnergy(const_evt->totalEnergy());
    evt->setAvgmu(nPileupMean);
    evt->setTotmu(nPileupMean * (m_bcid_end - m_bcid_start + 1));
    output_events->push_back(evt);
  }

  timer.stop();
  MSG_INFO("Event merged in " << timer.resume() << " seconds.");
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::merge( EventContext &ctx,
                                      std::unordered_map<unsigned long int, xAOD::CaloHit*> &hit_map,
                                      float &avgMu ) const
{
  auto store = ctx.getStoreGateSvc();
  auto *chain = static_cast<TChain*>(store->decorator(m_chainKey));

  if (!chain || chain->GetEntries() <= 0) {
    MSG_FATAL("MinBias TChain '" << m_chainKey << "' is empty or not loaded.");
    return StatusCode::FAILURE;
  }

  BranchBufferGuard buffer(chain);
  if (chain->SetBranchAddress(m_branchName.c_str(), &buffer.hits) < 0) {
    MSG_FATAL("Failed to bind branch '" << m_branchName << "' on MinBias TChain.");
    return StatusCode::FAILURE;
  }

  // Sample mu for this event (thread-safe RNG access)
  float mu_event = 0.0f;
  {
    std::lock_guard<std::mutex> lock(m_stateMutex);
    mu_event = (m_pileupSigma > 0.0f) ? static_cast<float>(m_rng.Gaus(m_pileupAvg, m_pileupSigma)) : m_pileupAvg;
  }
  if (mu_event < 0.0f) mu_event = 0.0f;

  const long long total_entries = chain->GetEntries();
  long long total_interactions = 0;
  const int num_bunch_crossings = (m_bcid_end - m_bcid_start + 1);
  const int max_mu = static_cast<int>(m_trunc_mu);

  for (int bc = m_bcid_start; bc <= m_bcid_end; ++bc) {
    int n_pileup = 0;
    long long start_entry = 0;
    {
      std::lock_guard<std::mutex> lock(m_stateMutex);
      n_pileup = (mu_event > 0.0f) ? std::min(static_cast<int>(m_rng.Poisson(mu_event)), max_mu) : 0;
      if (m_currentEntry < 0) {
        m_currentEntry = (m_startEntry >= 0)
            ? (static_cast<long long>(m_startEntry) % total_entries)
            : static_cast<long long>(m_rng.Integer(total_entries));
      }
      start_entry = m_currentEntry;
      m_currentEntry = (m_currentEntry + n_pileup) % total_entries;
    }

    total_interactions += n_pileup;

    for (int k = 0; k < n_pileup; ++k) {
      const long long entry = (start_entry + k) % total_entries;
      if (chain->GetEntry(entry) <= 0) {
        const char *fname = chain->GetCurrentFile() ? chain->GetCurrentFile()->GetName() : "<unknown>";
        MSG_FATAL("I/O error reading MinBias entry " << entry << " from file '" << fname << "'.");
        return StatusCode::FAILURE;
      }

      if (!buffer.hits) continue;

      for (const auto &hit_t : *buffer.hits) {
        auto it = hit_map.find(hit_t.hash);
        if (it == hit_map.end()) continue;

        xAOD::CaloHit *target = it->second;
        if (bc < target->bcid_start() || bc > target->bcid_end()) continue;

        const int bc0_idx = -hit_t.bcid_start;
        if (bc0_idx < 0 || bc0_idx >= static_cast<int>(hit_t.edep.size())) continue;

        const float e_mb = hit_t.edep[bc0_idx];
        if (e_mb > 0.0f) {
          target->edep(bc, e_mb);
        }

        if (target->dualReadout() &&
            bc0_idx < static_cast<int>(hit_t.edep_pmt0.size()) &&
            bc0_idx < static_cast<int>(hit_t.edep_pmt1.size())) {
          const float pmt0 = hit_t.edep_pmt0[bc0_idx];
          const float pmt1 = hit_t.edep_pmt1[bc0_idx];
          if (pmt0 > 0.0f) target->edepPmt(0, bc, pmt0);
          if (pmt1 > 0.0f) target->edepPmt(1, bc, pmt1);
        }
      }
    }
    MSG_DEBUG("Bunch crossing " << bc << ": merged " << n_pileup << " MinBias interaction(s).");
  }

  avgMu = static_cast<float>(total_interactions) / static_cast<float>(num_bunch_crossings);
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloHitPileupMerge::fillHistograms( SG::EventContext &/*ctx*/ ) const
{
  return StatusCode::SUCCESS;
}
