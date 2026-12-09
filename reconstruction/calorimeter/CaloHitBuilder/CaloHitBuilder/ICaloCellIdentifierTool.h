#ifndef ICaloCellIdentifierTool_h
#define ICaloCellIdentifierTool_h

#include "GaugiKernel/Tool.h"
#include "CaloHitBuilder/CaloHitTypes.h"
#include "CaloHit/CaloHit.h"
#include "CaloHit/CaloHitCollection.h"
#include "CaloCell/CaloDetDescriptor.h"
#include "CaloCell/CaloDetDescriptorCollection.h"
#include <algorithm>
#include <cmath>
#include <functional>
#include <vector>

class G4Step;

struct CellSpec {
  float eta = 0.0f;
  float phi = 0.0f;
  float deta = 0.0f;
  float dphi = 0.0f;
  float z = 0.0f;
  unsigned long int hash = 0;
  CaloSampling sampling = CaloSampling::PSB;
  Detector detector = Detector::TTEM;
  float bcDuration = 25.0f;
  int bcidStart = -7;
  int bcidEnd = 7;
  bool dualReadout = false;
};

class ICaloCellIdentifierTool : public Gaugi::Tool {
public:
  ICaloCellIdentifierTool( std::string name = "ICaloCellIdentifierTool" )
    : IMsgService(name), Tool()
  {
    declareProperty( "Sampling"        , m_sampling         = 0     );
    declareProperty( "Segment"         , m_segment          = 0     );
    declareProperty( "Detector"        , m_detector         = 0     );
    declareProperty( "ZMin"            , m_zMin                     );
    declareProperty( "ZMax"            , m_zMax                     );
    declareProperty( "Z"               , m_z                = 0.0f  );
    declareProperty( "RMin"            , m_rMin                     );
    declareProperty( "RMax"            , m_rMax                     );
    declareProperty( "ActiveEnergyOnly", m_activeEnergyOnly = false );
    declareProperty( "BcDuration"      , m_bc_duration      = 25.0f );
    declareProperty( "BcidStart"       , m_bcid_start       = -7    );
    declareProperty( "BcidEnd"         , m_bcid_end         = 7     );
    declareProperty( "EtaBins"         , m_etaBins                  );
    declareProperty( "PhiBins"         , m_phiBins                  );
  }
  virtual ~ICaloCellIdentifierTool() = default;

  virtual StatusCode initialize() override {
    m_nEtaBins = m_etaBins.size() > 1 ? m_etaBins.size() - 1 : 0;
    m_nPhiBins = m_phiBins.size() > 1 ? m_phiBins.size() - 1 : 0;
    return StatusCode::SUCCESS;
  }
  virtual StatusCode finalize() override { return StatusCode::SUCCESS; }
  virtual StatusCode execute( SG::EventContext &, Gaugi::EDM * ) const override { return StatusCode::SUCCESS; }

  /// Enumerates every cell of this sampling layer in deterministic order.
  /// Single source of truth shared by CaloHitMaker (simulation) and CaloCellMaker (digitization).
  virtual bool forEachCell( const std::function<bool(const CellSpec &)> &fn ) const = 0;

  /// Pre-allocates xAOD::CaloHit objects for simulation (CaloHitMaker).
  virtual StatusCode allocate( SG::EventContext &, xAOD::CaloHitCollection *collection ) const {
    if( !collection ) return StatusCode::FAILURE;
    bool ok = forEachCell( [&]( const CellSpec &c ) {
      auto *hit = new xAOD::CaloHit(
          c.eta, c.phi, c.deta, c.dphi, c.hash,
          c.sampling, c.detector, c.bcDuration, c.bcidStart, c.bcidEnd );
      if( c.dualReadout ) hit->setDualReadout( true );
      if( !collection->insert( hit->hash(), hit ) ){
        MSG_FATAL( "Duplicate hit hash (" << hit->hash() << ") in collection." );
        delete hit;
        return false;
      }
      return true;
    } );
    return ok ? StatusCode::SUCCESS : StatusCode::FAILURE;
  }

  /// Pre-allocates xAOD::CaloDetDescriptor objects for digitization (CaloCellMaker).
  virtual StatusCode allocate( SG::EventContext &, xAOD::CaloDetDescriptorCollection *collection ) const {
    if( !collection ) return StatusCode::FAILURE;
    bool ok = forEachCell( [&]( const CellSpec &c ) {
      auto *desc = new xAOD::CaloDetDescriptor(
          c.eta, c.phi, c.deta, c.dphi, c.hash, c.z,
          c.sampling, c.detector, c.bcDuration, c.bcidStart, c.bcidEnd, false );
      if( !collection->insert( desc->hash(), desc ) ){
        MSG_FATAL( "Duplicate descriptor hash (" << desc->hash() << ") in collection." );
        delete desc;
        return false;
      }
      return true;
    } );
    return ok ? StatusCode::SUCCESS : StatusCode::FAILURE;
  }

  /// Identifies the cell corresponding to a Geant4 step (simulation only).
  virtual CellIdentification identify( const G4Step *step ) const = 0;

  /// Canonical cell hash formula shared across the framework.
  unsigned long int hash( unsigned bin ) const {
    if( m_zMin > 0 ){
      return ( (m_sampling + 1 * 17) * 1e7 + m_segment * 1e6 + bin );
    } else if( m_zMax < 0 ){
      return ( (m_sampling + 2 * 17) * 1e7 + m_segment * 1e6 + bin );
    } else {
      return ( (m_sampling + 0 * 17) * 1e7 + m_segment * 1e6 + bin );
    }
  }

  const std::vector<float> &etaBins() const { return m_etaBins; }
  const std::vector<float> &phiBins() const { return m_phiBins; }
  int bcidStart() const { return m_bcid_start; }
  int bcidEnd() const { return m_bcid_end; }
  float bcDuration() const { return m_bc_duration; }

  int find( const std::vector<float> &vec, float value ) const {
    auto binIterator = std::adjacent_find( vec.begin(), vec.end(), [=](float left, float right){
      return left < value && value <= right;
    } );
    if( binIterator == vec.end() ) return -1;
    return static_cast<int>( binIterator - vec.begin() );
  }

  int findPhi( float phi ) const {
    int bin = find( m_phiBins, phi );
    if( bin < 0 ) bin = find( m_phiBins, phi + 2.0f * static_cast<float>(M_PI) );
    if( bin < 0 ) bin = find( m_phiBins, phi - 2.0f * static_cast<float>(M_PI) );
    return bin;
  }

protected:
  std::vector<float> m_etaBins;
  std::vector<float> m_phiBins;
  unsigned int m_nEtaBins = 0;
  unsigned int m_nPhiBins = 0;
  int   m_sampling         = 0;
  int   m_segment          = 0;
  int   m_detector         = 0;
  float m_zMin             = 0.0f;
  float m_zMax             = 0.0f;
  float m_z                = 0.0f;
  float m_rMin             = 0.0f;
  float m_rMax             = 0.0f;
  bool  m_activeEnergyOnly = false;
  float m_bc_duration      = 25.0f;
  int   m_bcid_start       = -7;
  int   m_bcid_end         = 7;
};

#endif
