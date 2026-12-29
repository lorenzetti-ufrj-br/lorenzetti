#ifndef TileBoxCellTool_h
#define TileBoxCellTool_h

#include "CaloHitBuilder/ICaloCellIdentifierTool.h"
#include <string>
#include <vector>

class TileBoxCellTool : public ICaloCellIdentifierTool {
public:
  TileBoxCellTool( std::string name = "TileBoxCellTool" );
  virtual ~TileBoxCellTool() = default;

  virtual bool forEachCell( const std::function<bool(const CellSpec &)> &fn ) const override;
  virtual CellIdentification identify( const G4Step *step ) const override;

  int findCell( float radius, float z ) const;
  int tileNPmt( int cell, int phiBin ) const;

private:
  int m_tileDualReadout = 0;

  std::vector<float> m_cellEta;
  std::vector<float> m_cellDeltaEta;
  std::vector<float> m_cellBoxRMin;
  std::vector<float> m_cellBoxRMax;
  std::vector<float> m_cellBoxZMin;
  std::vector<float> m_cellBoxZMax;
  std::vector<int>   m_cellBoxIndex;

  std::vector<int>   m_cellNPmt;
  std::vector<int>   m_specialModule;
  std::vector<int>   m_specialNPmt;

  int m_replaceSection = 0;
  int m_replaceTower = 0;
  int m_replaceSampling = 0;
  float m_replaceRCentre = 0.0f;
  float m_replaceZCentre = 0.0f;
  std::string m_replaceCollectionKey = "";
  int m_replaceHashBase = 0;

  std::vector<int>   m_cellAtlasSection;
  std::vector<int>   m_cellAtlasTower;
  std::vector<int>   m_cellAtlasSampling;
  std::vector<float> m_cellRCentre;
  std::vector<float> m_cellZCentre;
};

#endif
