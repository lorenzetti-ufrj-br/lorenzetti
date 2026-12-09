#include "src/CaloGridCellTool.h"
#include "G4Step.hh"
#include "G4Material.hh"
#include "TVector3.h"
#include <cmath>

CaloGridCellTool::CaloGridCellTool( std::string name )
  : IMsgService(name), ICaloCellIdentifierTool(name)
{
}

bool CaloGridCellTool::forEachCell( const std::function<bool(const CellSpec &)> &fn ) const
{
  if( m_etaBins.size() < 2 || m_phiBins.size() < 2 ) return true;

  const float deltaEta = std::abs( m_etaBins[1] - m_etaBins[0] );
  const float deltaPhi = std::abs( m_phiBins[1] - m_phiBins[0] );

  for( unsigned etaBin = 0; etaBin < m_nEtaBins; ++etaBin ){
    for( unsigned phiBin = 0; phiBin < m_nPhiBins; ++phiBin ){
      const unsigned bin = m_nPhiBins * etaBin + phiBin;
      CellSpec spec{
        m_etaBins[etaBin] + deltaEta / 2.0f,
        m_phiBins[phiBin] + deltaPhi / 2.0f,
        deltaEta,
        deltaPhi,
        m_z,
        hash( bin ),
        (CaloSampling)m_sampling,
        (Detector)m_detector,
        m_bc_duration,
        m_bcid_start,
        m_bcid_end,
        false
      };
      if( !fn( spec ) ) return false;
    }
  }
  return true;
}

CellIdentification CaloGridCellTool::identify( const G4Step *step ) const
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
  auto vpos = TVector3( pos.x(), pos.y(), pos.z() );
  float eta = vpos.PseudoRapidity();
  float phi = vpos.Phi();

  const G4ThreeVector rpos = 0.5 * ( pos + step->GetPostStepPoint()->GetPosition() );
  const float rradius = rpos.perp();
  if( !(rradius > m_rMin && rradius <= m_rMax) ) return cell;
  if( !(rpos.z() > m_zMin && rpos.z() <= m_zMax) ) return cell;

  int etaBin = find( m_etaBins, eta );
  if( etaBin < 0 ) return cell;

  int phiBin = findPhi( phi );
  if( phiBin < 0 ) return cell;

  unsigned int bin = m_nPhiBins * etaBin + phiBin;

  cell.isValid = true;
  cell.hashId = hash( bin );
  cell.etaBin = etaBin;
  cell.phiBin = phiBin;
  cell.eta = eta;
  cell.phi = phi;
  cell.sampling = m_sampling;
  cell.detector = m_detector;
  return cell;
}
