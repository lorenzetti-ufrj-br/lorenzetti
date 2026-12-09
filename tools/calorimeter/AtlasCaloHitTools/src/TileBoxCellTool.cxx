#include "src/TileBoxCellTool.h"
#include "G4Step.hh"
#include "G4Material.hh"
#include "TVector3.h"
#include <cmath>
#include <algorithm>

TileBoxCellTool::TileBoxCellTool( std::string name )
  : IMsgService(name), ICaloCellIdentifierTool(name)
{
  declareProperty( "TileDualReadout"     , m_tileDualReadout = 0 );

  declareProperty( "CellEta"             , m_cellEta );
  declareProperty( "CellDeltaEta"        , m_cellDeltaEta );
  declareProperty( "CellBoxRMin"         , m_cellBoxRMin );
  declareProperty( "CellBoxRMax"         , m_cellBoxRMax );
  declareProperty( "CellBoxZMin"         , m_cellBoxZMin );
  declareProperty( "CellBoxZMax"         , m_cellBoxZMax );
  declareProperty( "CellBoxIndex"        , m_cellBoxIndex );

  declareProperty( "CellNPmt"            , m_cellNPmt );
  declareProperty( "SpecialModule"       , m_specialModule );
  declareProperty( "SpecialNPmt"         , m_specialNPmt );

  declareProperty( "ReplaceSection"      , m_replaceSection = 0 );
  declareProperty( "ReplaceTower"        , m_replaceTower = 0 );
  declareProperty( "ReplaceSampling"     , m_replaceSampling = 0 );
  declareProperty( "ReplaceRCentre"      , m_replaceRCentre = 0.0f );
  declareProperty( "ReplaceZCentre"      , m_replaceZCentre = 0.0f );
  declareProperty( "ReplaceCollectionKey", m_replaceCollectionKey = "" );
  declareProperty( "ReplaceHashBase"     , m_replaceHashBase = 0 );

  declareProperty( "CellAtlasSection"    , m_cellAtlasSection );
  declareProperty( "CellAtlasTower"      , m_cellAtlasTower );
  declareProperty( "CellAtlasSampling"   , m_cellAtlasSampling );
  declareProperty( "CellRCentre"         , m_cellRCentre );
  declareProperty( "CellZCentre"         , m_cellZCentre );
}

bool TileBoxCellTool::forEachCell( const std::function<bool(const CellSpec &)> &fn ) const
{
  if( m_phiBins.size() < 2 || m_cellEta.empty() ) return true;

  const float deltaPhi = std::abs( m_phiBins[1] - m_phiBins[0] );

  for( unsigned cell = 0; cell < m_cellEta.size(); ++cell ){
    for( unsigned phiBin = 0; phiBin < m_nPhiBins; ++phiBin ){
      if( !m_replaceCollectionKey.empty() && tileNPmt( cell, phiBin ) == 0 ) continue;
      const unsigned bin = m_nPhiBins * cell + phiBin;
      CellSpec spec{
        m_cellEta[cell],
        m_phiBins[phiBin] + deltaPhi / 2.0f,
        m_cellDeltaEta[cell],
        deltaPhi,
        m_z,
        hash( bin ),
        (CaloSampling)m_sampling,
        (Detector)m_detector,
        m_bc_duration,
        m_bcid_start,
        m_bcid_end,
        m_tileDualReadout > 0
      };
      if( !fn( spec ) ) return false;
    }
  }
  return true;
}

CellIdentification TileBoxCellTool::identify( const G4Step *step ) const
{
  CellIdentification cell;
  cell.isValid = false;
  if( !step ) return cell;

  if( m_activeEnergyOnly ){
    const G4Material *material = step->GetPreStepPoint()->GetMaterial();
    if( !material ) return cell;
    const G4String &materialName = material->GetName();
    if( materialName != "liquidArgon" && materialName != "PLASTIC SCINTILLATOR" && materialName != "ATLAS_TILE_PVT" )
      return cell;
  }

  G4ThreeVector pos = step->GetPreStepPoint()->GetPosition();
  const G4ThreeVector rpos = 0.5 * ( pos + step->GetPostStepPoint()->GetPosition() );
  const float rradius = rpos.perp();
  if( !(rradius > m_rMin && rradius <= m_rMax) ) return cell;
  if( !(rpos.z() > m_zMin && rpos.z() <= m_zMax) ) return cell;

  const float cellPhi = (float)rpos.phi();
  int etaBin = findCell( rradius, (float)rpos.z() );
  if( etaBin < 0 ) return cell;

  int phiBin = findPhi( cellPhi );
  if( phiBin < 0 ) return cell;

  unsigned bin = m_nPhiBins * etaBin + phiBin;

  cell.isValid = true;
  cell.hashId = hash(bin);
  cell.etaBin = etaBin;
  cell.phiBin = phiBin;
  cell.eta = (etaBin >= 0 && etaBin < (int)m_cellEta.size()) ? m_cellEta[etaBin] : 0.0f;
  cell.phi = cellPhi;
  cell.sampling = m_sampling;
  cell.detector = m_detector;

  const int npmt = tileNPmt( etaBin, phiBin );
  cell.tileNPmt = npmt;
  cell.hasDualReadout = (m_tileDualReadout > 0);

  const bool replacedCell = !m_replaceCollectionKey.empty() && npmt == 0;
  if( replacedCell ){
    cell.isReplaced = true;
    cell.replaceCollectionKey = m_replaceCollectionKey;
    cell.replaceHash = (unsigned long int)m_replaceHashBase + phiBin;
  }

  // ATLAS identification fields
  const double twoPi = 2 * M_PI, modWidth = twoPi / 64;
  double phiCentre = 0.5 * ( m_phiBins[phiBin] + m_phiBins[phiBin+1] );
  double phi0 = phiCentre < 0 ? phiCentre + twoPi : phiCentre;
  int module = (int)std::floor( phi0 / modWidth ) % 64;
  const bool replaced = ( npmt == 0 );
  int section = replaced ? m_replaceSection : (cell.etaBin < (int)m_cellAtlasSection.size() ? m_cellAtlasSection[cell.etaBin] : 0);
  int tower = replaced ? m_replaceTower : (cell.etaBin < (int)m_cellAtlasTower.size() ? m_cellAtlasTower[cell.etaBin] : 0);
  int samp = replaced ? m_replaceSampling : (cell.etaBin < (int)m_cellAtlasSampling.size() ? m_cellAtlasSampling[cell.etaBin] : 0);
  double zCell = replaced ? m_replaceZCentre : (cell.etaBin < (int)m_cellZCentre.size() ? m_cellZCentre[cell.etaBin] : 0.0);
  int side = ( zCell >= 0 || (section == 1 && samp == 2 && tower == 0) ) ? +1 : -1;

  cell.atlasSubdet = 0; // Tile
  cell.atlasSide = side;
  cell.atlasSampling = samp;
  cell.atlasRegion = section;
  cell.atlasModule = module;
  cell.atlasTower = tower;

  return cell;
}

int TileBoxCellTool::findCell( float radius, float z ) const
{
  for ( unsigned box = 0; box < m_cellBoxIndex.size(); ++box ){
    if( radius > m_cellBoxRMin[box] && radius <= m_cellBoxRMax[box] &&
        z > m_cellBoxZMin[box] && z <= m_cellBoxZMax[box] )
      return m_cellBoxIndex[box];
  }
  return -1;
}

int TileBoxCellTool::tileNPmt( int cell, int phiBin ) const
{
  int npmt = ( cell >= 0 && cell < (int)m_cellNPmt.size() ) ? m_cellNPmt[cell] : 2;
  if( m_specialModule.empty() ) return npmt;
  const double twoPi = 2 * M_PI, modWidth = twoPi / 64;
  double phiCentre = 0.5 * ( m_phiBins[phiBin] + m_phiBins[phiBin+1] );
  double phi0 = phiCentre < 0 ? phiCentre + twoPi : phiCentre;
  int module = (int)std::floor( phi0 / modWidth ) % 64;
  for( size_t i = 0; i < m_specialModule.size(); ++i )
    if( m_specialModule[i] == module ) return m_specialNPmt[i];
  return npmt;
}
