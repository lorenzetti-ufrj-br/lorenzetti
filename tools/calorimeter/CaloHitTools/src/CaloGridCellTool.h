#ifndef CaloGridCellTool_h
#define CaloGridCellTool_h

#include "CaloHitBuilder/ICaloCellIdentifierTool.h"

class CaloGridCellTool : public ICaloCellIdentifierTool {
public:
  CaloGridCellTool( std::string name = "CaloGridCellTool" );
  virtual ~CaloGridCellTool() = default;

  virtual bool forEachCell( const std::function<bool(const CellSpec &)> &fn ) const override;
  virtual CellIdentification identify( const G4Step *step ) const override;
};

#endif
