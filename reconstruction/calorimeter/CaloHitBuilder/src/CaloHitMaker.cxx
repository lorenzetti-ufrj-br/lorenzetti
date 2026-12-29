#include "CaloHitMaker.h"
#include "CaloHit/CaloHitCollection.h"
#include "G4Step.hh"
#include "G4StepPoint.hh"
#include "G4Track.hh"
#include "G4Material.hh"
#include "CLHEP/Units/SystemOfUnits.h"
#include "TH1F.h"
#include "TH2F.h"
#include <algorithm>

using namespace Gaugi;
using namespace SG;

CaloHitMaker::CaloHitMaker( std::string name )
  : IMsgService(name), Algorithm()
{
  declareProperty( "OutputCollectionKey" , m_collectionKey = "Hits" );
  declareProperty( "DetailedHistograms"  , m_detailedHistograms = false );
  declareProperty( "HistogramPath"       , m_histPath = "Expert" );
  declareProperty( "SkipMaterials"       , m_skipMaterials );

  declareProperty( "CellIdentifier"      , m_cellIdentifier = nullptr );
  declareProperty( "EnergyModifiers"     , m_energyModifiers );
  declareProperty( "TimeCorrection"      , m_timeCorrection = nullptr );
  declareProperty( "HitRecorders"        , m_hitRecorders );
}

StatusCode CaloHitMaker::initialize()
{
  if( m_cellIdentifier ) m_cellIdentifier->initialize();
  for( auto *mod : m_energyModifiers ) if( mod ) mod->initialize();
  if( m_timeCorrection ) m_timeCorrection->initialize();
  for( auto *rec : m_hitRecorders ) if( rec ) rec->initialize();
  return StatusCode::SUCCESS;
}

StatusCode CaloHitMaker::bookHistograms( SG::EventContext &ctx ) const
{
  auto store = ctx.getStoreGateSvc();
  if( !store ) return StatusCode::SUCCESS;

  store->mkdir( m_histPath );

  if( m_cellIdentifier ){
    const auto *cellTool = static_cast<const ICaloCellIdentifierTool*>(m_cellIdentifier);
    const auto &etaBins = cellTool->etaBins();
    const auto &phiBins = cellTool->phiBins();
    const unsigned int nEta = etaBins.size() > 1 ? etaBins.size() - 1 : 0;
    const unsigned int nPhi = phiBins.size() > 1 ? phiBins.size() - 1 : 0;

    if( nEta > 0 && nPhi > 0 ){
      store->add( new TH2F("hits_edep", "Deposited Hit Energy; #eta; #phi; Energy [MeV]",
                           nEta, etaBins.data(), nPhi, phiBins.data()) );
      store->add( new TH2F("hits_count", "Active Hit Occupancy; #eta; #phi; Count",
                           nEta, etaBins.data(), nPhi, phiBins.data()) );
    }

    if( m_detailedHistograms ){
      const int bcStart = cellTool->bcidStart();
      const int bcEnd = cellTool->bcidEnd();
      const int nbunchs = bcEnd - bcStart + 1;
      if( nbunchs > 0 ){
        store->add( new TH1F("edep_per_bcid", "Deposited Energy per Bunch Crossing; BCID; Energy [MeV]",
                             nbunchs, bcStart - 0.5, bcEnd + 0.5) );
      }
      store->add( new TH1F("nhits_per_event", "Active Hits per Event; N_{hits}; Count",
                           100, 0.0, 500.0) );
    }
  }

  store->add( new TH1F("edep_total", "Total Deposited Energy per Event; E_{dep} [MeV]; Count",
                       100, 0.0, 200.0 * CLHEP::GeV) );

  return StatusCode::SUCCESS;
}

StatusCode CaloHitMaker::pre_execute( SG::EventContext &ctx ) const
{
  SG::WriteHandle<xAOD::CaloHitCollection> collection( m_collectionKey, ctx );
  collection.record( std::unique_ptr<xAOD::CaloHitCollection>(new xAOD::CaloHitCollection()) );

  if( m_cellIdentifier ){
    auto *cellTool = static_cast<ICaloCellIdentifierTool*>(m_cellIdentifier);
    return cellTool->allocate( ctx, collection.ptr() );
  }
  return StatusCode::SUCCESS;
}

bool CaloHitMaker::passFilter( const G4Step *step ) const
{
  if( !step ) return false;
  const G4StepPoint *preP = step->GetPreStepPoint();
  if( !preP ) return false;

  // Shower spots (frozen showers without physical touchable) pass through envelope
  if( !preP->GetTouchable() ) return true;

  if( !m_skipMaterials.empty() ){
    const G4Material *material = preP->GetMaterial();
    if( !material ) return false;
    const std::string &matName = material->GetName();
    if( std::find(m_skipMaterials.begin(), m_skipMaterials.end(), matName) != m_skipMaterials.end() )
      return false;
  }

  return true;
}

StatusCode CaloHitMaker::execute( SG::EventContext &ctx, const G4Step *step ) const
{
  if( !passFilter(step) ) return StatusCode::SUCCESS;
  if( !m_cellIdentifier ) return StatusCode::SUCCESS;

  auto *cellTool = static_cast<ICaloCellIdentifierTool*>(m_cellIdentifier);
  CellIdentification cell = cellTool->identify(step);
  if( !cell.isValid ) return StatusCode::SUCCESS;

  float edep = (float)step->GetTotalEnergyDeposit() * (step->GetTrack() ? (float)step->GetTrack()->GetWeight() : 1.0f);
  for( const auto *tool : m_energyModifiers ){
    auto *modTool = static_cast<const ICaloEnergyModifierTool*>(tool);
    edep = modTool->modifyEnergy(step, cell, edep);
  }
  if( edep <= 0.0f ) return StatusCode::SUCCESS;

  CellTiming timing;
  if( m_timeCorrection ){
    auto *timeTool = static_cast<const ICaloTimeCorrectionTool*>(m_timeCorrection);
    timing = timeTool->computeTime(step, cell);
  } else {
    timing.hitTime = (float)(step->GetPreStepPoint()->GetGlobalTime() / CLHEP::ns);
    timing.globalTime = timing.hitTime;
    timing.time0 = timing.hitTime;
    timing.time1 = timing.hitTime;
  }

  for( const auto *tool : m_hitRecorders ){
    auto *recTool = static_cast<const ICaloHitRecorderTool*>(tool);
    recTool->record(ctx, step, cell, edep, timing);
  }

  return StatusCode::SUCCESS;
}

StatusCode CaloHitMaker::execute( SG::EventContext &, int ) const
{
  return StatusCode::SUCCESS;
}

StatusCode CaloHitMaker::post_execute( SG::EventContext & ) const
{
  return StatusCode::SUCCESS;
}

StatusCode CaloHitMaker::fillHistograms( SG::EventContext &ctx ) const
{
  auto store = ctx.getStoreGateSvc();
  if( !store ) return StatusCode::SUCCESS;

  SG::ReadHandle<xAOD::CaloHitCollection> collection( m_collectionKey, ctx );
  if( !collection.isValid() ){
    MSG_FATAL("It's not possible to retrieve CaloHitCollection using key: " << m_collectionKey);
    return StatusCode::FAILURE;
  }

  store->cd( m_histPath );

  auto *hEdep = store->hist2("hits_edep");
  auto *hCount = store->hist2("hits_count");
  auto *hTotal = store->hist1("edep_total");
  auto *hBcid = m_detailedHistograms ? store->hist1("edep_per_bcid") : nullptr;
  auto *hNhits = m_detailedHistograms ? store->hist1("nhits_per_event") : nullptr;

  float totalEdep = 0.0f;
  int nActiveHits = 0;

  for( const auto &p : **collection.ptr() ){
    const auto *hit = p.second;
    if( !hit ) continue;

    const float edep = hit->edep();
    if( edep <= 0.0f ) continue;

    totalEdep += edep;
    ++nActiveHits;

    if( hEdep ){
      int x = hEdep->GetXaxis()->FindBin(hit->eta());
      int y = hEdep->GetYaxis()->FindBin(hit->phi());
      int bin = hEdep->GetBin(x, y, 0);
      hEdep->SetBinContent(bin, hEdep->GetBinContent(bin) + edep);
    }
    if( hCount ){
      hCount->Fill(hit->eta(), hit->phi());
    }
    if( hBcid ){
      for( int bcid = hit->bcid_start(); bcid <= hit->bcid_end(); ++bcid ){
        const float e_bc = hit->edep(bcid);
        if( e_bc > 0.0f ){
          hBcid->Fill(bcid, e_bc);
        }
      }
    }
  }

  if( hTotal ) hTotal->Fill(totalEdep);
  if( hNhits ) hNhits->Fill(nActiveHits);

  return StatusCode::SUCCESS;
}

StatusCode CaloHitMaker::finalize()
{
  if( m_cellIdentifier ) m_cellIdentifier->finalize();
  for( auto *mod : m_energyModifiers ) if( mod ) mod->finalize();
  if( m_timeCorrection ) m_timeCorrection->finalize();
  for( auto *rec : m_hitRecorders ) if( rec ) rec->finalize();
  return StatusCode::SUCCESS;
}
