#ifndef LArAccordionTool_h
#define LArAccordionTool_h

#include "CaloHitBuilder/ICaloCellIdentifierTool.h"
#include <vector>

class LArAccordionTool : public ICaloCellIdentifierTool {
public:
  LArAccordionTool( std::string name = "LArAccordionTool" );
  virtual ~LArAccordionTool() = default;

  virtual bool forEachCell( const std::function<bool(const CellSpec &)> &fn ) const override;
  virtual CellIdentification identify( const G4Step *step ) const override;

  int embSampSeg( double x, double y, double z, int &iregion, int &isampling, int &ieta ) const;
  int embFindCell( double x, double y, double z ) const;
  int psbGapCell( double x, double y, double z ) const;

private:
  std::vector<float> m_cellEta;
  std::vector<float> m_cellDeltaEta;

  int m_embMode = 0;
  int m_embSampling = 0;
  int m_embRegion = 0;
  float m_embZShift = 0.0f;
  float m_psbR0 = 0.0f;
  bool m_embSampSeg = false;

  int m_atlasBarrelEc = 0;
  int m_atlasLArSampling = 0;
  int m_atlasLArRegion = 0;
  std::vector<int> m_cellAtlasEtaIndex;
  float m_phiShift = 0.0f;
};

#endif
