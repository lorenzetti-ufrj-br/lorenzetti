#ifndef LArHecModuleTool_h
#define LArHecModuleTool_h

#include "CaloHitBuilder/ICaloCellIdentifierTool.h"
#include <vector>

class LArHecModuleTool : public ICaloCellIdentifierTool {
public:
  LArHecModuleTool( std::string name = "LArHecModuleTool" );
  virtual ~LArHecModuleTool() = default;

  virtual bool forEachCell( const std::function<bool(const CellSpec &)> &fn ) const override;
  virtual CellIdentification identify( const G4Step *step ) const override;

  int findCell( float radius, float z ) const;
  float cellRadius( float radius, float phi ) const;

private:
  std::vector<float> m_cellEta;
  std::vector<float> m_cellDeltaEta;
  std::vector<float> m_cellBoxRMin;
  std::vector<float> m_cellBoxRMax;
  std::vector<float> m_cellBoxZMin;
  std::vector<float> m_cellBoxZMax;
  std::vector<int>   m_cellBoxIndex;
  int m_cellRadiusModules = 32;

  int m_atlasBarrelEc = 0;
  int m_atlasLArSampling = 0;
  int m_atlasLArRegion = 0;
  std::vector<int> m_cellAtlasEtaIndex;
  float m_phiShift = 0.0f;
};

#endif
