#include "CaloCellMaker.h"
#include "CaloCell/CaloDetDescriptor.h"
#include "CaloCell/CaloDetDescriptorCollection.h"
#include "CaloHit/CaloHitCollection.h"
#include "CaloHit/CaloHitContainer.h"
#include "EventInfo/EventInfoContainer.h"
#include "G4Kernel/CaloPhiRange.h"
#include "G4Kernel/constants.h"

#include "G4SystemOfUnits.hh"
#include "TGraph.h"
#include "TH1F.h"
#include "TH2F.h"
#include <memory>

using namespace Gaugi;
using namespace SG;

CaloCellMaker::CaloCellMaker(std::string name)
  : IMsgService(name),
    Algorithm(),
    m_collectionKey("Cells"),
    m_hitsKey("Hits"),
    m_histPath("/CaloCellMaker"),
    m_detailedHistograms(false),
    m_cellIdentifier(nullptr),
    m_pulseGenerator(nullptr)
{
  declareProperty("InputHitsKey"       , m_hitsKey            = "Hits"           );
  declareProperty("OutputCollectionKey", m_collectionKey      = "Cells"          );
  declareProperty("OutputLevel"        , m_outputLevel        = 1                );
  declareProperty("DetailedHistograms" , m_detailedHistograms = false            );
  declareProperty("HistogramPath"      , m_histPath           = "/CaloCellMaker" );
  declareProperty("CellIdentifier"     , m_cellIdentifier     = nullptr          );
  declareProperty("PulseGenerator"     , m_pulseGenerator     = nullptr          );
  declareProperty("Tools"              , m_toolHandles                           );
}

//!=====================================================================

StatusCode CaloCellMaker::initialize() {
  CHECK_INIT();
  setMsgLevel((MSG::Level)m_outputLevel);

  if (!m_cellIdentifier || !dynamic_cast<ICaloCellIdentifierTool *>(m_cellIdentifier)) {
    MSG_FATAL("A valid ICaloCellIdentifierTool must be configured on CaloCellMaker.");
    return StatusCode::FAILURE;
  }

  if (m_cellIdentifier->initialize().isFailure()) {
    MSG_FATAL("It's not possible to initialize CellIdentifier tool: " << m_cellIdentifier->name());
    return StatusCode::FAILURE;
  }

  if (m_pulseGenerator && m_pulseGenerator->initialize().isFailure()) {
    MSG_FATAL("It's not possible to initialize Pulse Generator tool.");
    return StatusCode::FAILURE;
  }

  for (auto *tool : m_toolHandles) {
    if (tool) {
      MSG_DEBUG(tool->name());
      if (tool->initialize().isFailure()) {
        MSG_FATAL("It's not possible to initialize " << tool->name() << " tool.");
        return StatusCode::FAILURE;
      }
    }
  }

  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloCellMaker::finalize() {
  if (m_cellIdentifier && m_cellIdentifier->finalize().isFailure()) {
    MSG_ERROR("It's not possible to finalize CellIdentifier tool: " << m_cellIdentifier->name());
  }
  if (m_pulseGenerator && m_pulseGenerator->finalize().isFailure()) {
    MSG_ERROR("It's not possible to finalize Pulse Generator tool.");
  }
  for (auto *tool : m_toolHandles) {
    if (tool && tool->finalize().isFailure()) {
      MSG_ERROR("It's not possible to finalize " << tool->name() << " tool.");
    }
  }
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloCellMaker::bookHistograms(SG::EventContext &ctx) const {
  auto store = ctx.getStoreGateSvc();
  store->mkdir(m_histPath);

  const auto *cellTool = static_cast<const ICaloCellIdentifierTool *>(m_cellIdentifier);
  const auto &etaBins = cellTool->etaBins();
  const auto &phiBins = cellTool->phiBins();
  const unsigned int nEta = etaBins.size() > 1 ? etaBins.size() - 1 : 0;
  const unsigned int nPhi = phiBins.size() > 1 ? phiBins.size() - 1 : 0;

  if (nEta > 0 && nPhi > 0) {
    store->add(
        new TH2F("cells_e", "Estimated Cells Energy; #eta; #phi; Energy [MeV]",
                 nEta, etaBins.data(), nPhi, phiBins.data()));
    store->add(
        new TH2F("cells_edep", "Truth Cells Energy; #eta; #phi; Energy [MeV]",
                 nEta, etaBins.data(), nPhi, phiBins.data()));
  }

  store->add(new TH1F("res_cells",
                      "(E_{estimated}-E_{dep}); res_{E} [MeV]; Count", 100,
                      -2 * GeV, 2 * GeV));

  if (m_detailedHistograms) {
    const int bcStart = cellTool->bcidStart();
    const int bcEnd = cellTool->bcidEnd();
    const float bcDur = cellTool->bcDuration();
    const int nbunchs = bcEnd - bcStart + 1;
    store->add(new TH1F("timesteps", "Step time per bunch; time[ns]; Count",
                        nbunchs * 50, (bcStart - 0.5f) * bcDur,
                        (bcEnd + 0.5f) * bcDur));
    store->add(new TH1F("main_event_timesteps",
                        "Step time main event; time[ns]; Count", 50,
                        -0.5f * bcDur, bcDur * 0.5f));
    store->add(new TH2F("timesteps_per_energy",
                        "Step time per bunch; time [ns]; Energy [MeV];",
                        nbunchs, (bcStart - 0.5f) * bcDur,
                        (bcEnd + 0.5f) * bcDur, 100, 0, 30));
  }

  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloCellMaker::pre_execute(EventContext &ctx) const {
  SG::WriteHandle<xAOD::CaloDetDescriptorCollection> collection(m_collectionKey, ctx);
  collection.record(std::unique_ptr<xAOD::CaloDetDescriptorCollection>(
      new xAOD::CaloDetDescriptorCollection()));

  const auto *cellTool = static_cast<const ICaloCellIdentifierTool *>(m_cellIdentifier);
  return cellTool->allocate(ctx, collection.ptr());
}

//!=====================================================================

StatusCode CaloCellMaker::execute(EventContext & /*ctx*/, const G4Step * /*step*/) const {
  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloCellMaker::execute(EventContext &ctx, int /*evt*/) const {
  if (pre_execute(ctx).isFailure()) {
    MSG_FATAL("It's not possible to pre_execute. Abort!");
    return StatusCode::FAILURE;
  }

  if (post_execute(ctx).isFailure()) {
    MSG_FATAL("It's not possible to post_execute. Abort!");
    return StatusCode::FAILURE;
  }

  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloCellMaker::post_execute(EventContext &ctx) const {
  SG::ReadHandle<xAOD::CaloHitContainer> hits(m_hitsKey, ctx);

  if (!hits.isValid()) {
    MSG_FATAL("It's not possible to retrieve CaloHitContainer using key: " << m_hitsKey);
    return StatusCode::FAILURE;
  }

  SG::ReadHandle<xAOD::CaloDetDescriptorCollection> collection(m_collectionKey, ctx);

  if (!collection.isValid()) {
    MSG_FATAL("It's not possible to retrieve CaloDetDescriptorCollection using key: " << m_collectionKey);
    return StatusCode::FAILURE;
  }

  // (step 1) Transfer hit energy and generate the pulse for all active cells
  if (m_pulseGenerator) {
    for (const auto &hit : **hits.ptr()) {
      if (!hit) continue;
      xAOD::CaloDetDescriptor *descriptor = nullptr;

      if (collection->retrieve(hit->hash(), descriptor)) {
        if (descriptor->hash() != hit->hash()) {
          MSG_FATAL("Descriptor hash code is different than hit hash code. Abort!");
          return StatusCode::FAILURE;
        }

        for (int bcid = hit->bcid_start(); bcid <= hit->bcid_end(); ++bcid) {
          descriptor->edep(bcid, hit->edep(bcid));
          descriptor->tof(bcid, hit->tof(bcid));
        }

        if (m_pulseGenerator->execute(ctx, descriptor).isFailure()) {
          MSG_ERROR("It's not possible to execute Pulse generator.");
          return StatusCode::FAILURE;
        }
      }
    }
  }

  // (step 2) Apply all configured reconstruction/digitization tools
  for (const auto &hit : **hits.ptr()) {
    if (!hit) continue;
    xAOD::CaloDetDescriptor *descriptor = nullptr;

    if (collection->retrieve(hit->hash(), descriptor)) {
      if (descriptor->hash() != hit->hash()) {
        MSG_FATAL("Descriptor hash code is different than hit hash code. Abort!");
        return StatusCode::FAILURE;
      }

      for (auto *tool : m_toolHandles) {
        if (tool && tool->execute(ctx, descriptor).isFailure()) {
          MSG_ERROR("It's not possible to execute tool with name " << tool->name());
          return StatusCode::FAILURE;
        }
      }
    }
  }

  return StatusCode::SUCCESS;
}

//!=====================================================================

StatusCode CaloCellMaker::fillHistograms(EventContext &ctx) const {
  auto store = ctx.getStoreGateSvc();
  SG::ReadHandle<xAOD::CaloDetDescriptorCollection> collection(m_collectionKey, ctx);

  if (!collection.isValid()) {
    MSG_FATAL("It's not possible to retrieve CaloDetDescriptorCollection using key: " << m_collectionKey);
    return StatusCode::FAILURE;
  }

  store->cd(m_histPath);

  const xAOD::CaloDetDescriptor *hotCell = nullptr;
  auto *hRes = store->hist1("res_cells");
  auto *hE = store->hist2("cells_e");
  auto *hEdep = store->hist2("cells_edep");

  for (const auto &p : **collection.ptr()) {
    const auto *cell = p.second;
    if (!cell) continue;

    if (!hotCell || cell->edep() > hotCell->edep())
      hotCell = cell;

    if (hRes) hRes->Fill(cell->e() - cell->edep());

    if (hE) {
      int x = hE->GetXaxis()->FindBin(cell->eta());
      int y = hE->GetYaxis()->FindBin(cell->phi());
      int bin = hE->GetBin(x, y, 0);
      hE->SetBinContent(bin, hE->GetBinContent(bin) + cell->e());
    }

    if (hEdep) {
      int x = hEdep->GetXaxis()->FindBin(cell->eta());
      int y = hEdep->GetYaxis()->FindBin(cell->phi());
      int bin = hEdep->GetBin(x, y, 0);
      hEdep->SetBinContent(bin, hEdep->GetBinContent(bin) + cell->edep());
    }
  }

  if (hotCell && m_detailedHistograms) {
    auto pulse = hotCell->pulse();
    std::vector<float> samples;
    samples.reserve(pulse.size());
    for (int samp = 0; samp < (int)pulse.size(); ++samp)
      samples.push_back(samp);
    TGraph *graph = new TGraph(pulse.size(), samples.data(), pulse.data());
    graph->SetName("test");
    store->add(graph);
    graph->Write();
  }

  return StatusCode::SUCCESS;
}
