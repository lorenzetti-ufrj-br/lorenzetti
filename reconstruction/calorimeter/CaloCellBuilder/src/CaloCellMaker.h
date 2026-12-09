#ifndef CaloCellMaker_h
#define CaloCellMaker_h

#include "GaugiKernel/Tool.h"
#include "GaugiKernel/Algorithm.h"
#include "GaugiKernel/DataHandle.h"
#include "CaloHitBuilder/ICaloCellIdentifierTool.h"
#include <vector>
#include <string>

/**
 * @class CaloCellMaker
 * @brief Pure orchestrator algorithm to build calorimeter cells from hits.
 *
 * Delegates cell descriptor allocation and binning entirely to its configured
 * ICaloCellIdentifierTool (identical to CaloHitMaker), then executes the pulse
 * generator and digitization tools on each active cell.
 */
class CaloCellMaker : public Gaugi::Algorithm {
public:
  CaloCellMaker(std::string name);
  virtual ~CaloCellMaker() = default;

  virtual StatusCode initialize() override;
  virtual StatusCode bookHistograms(SG::EventContext &ctx) const override;
  virtual StatusCode execute(SG::EventContext &ctx, const G4Step *step) const override;
  virtual StatusCode execute(SG::EventContext &ctx, int evt) const override;
  virtual StatusCode pre_execute(SG::EventContext &ctx) const override;
  virtual StatusCode post_execute(SG::EventContext &ctx) const override;
  virtual StatusCode fillHistograms(SG::EventContext &ctx) const override;
  virtual StatusCode finalize() override;

  void addTool(Gaugi::Tool *tool) {
    m_toolHandles.push_back(tool);
  }

  void push_back(Gaugi::Tool *tool) {
    m_toolHandles.push_back(tool);
  }

  void setPulseGenerator(Gaugi::Tool *tool) {
    m_pulseGenerator = tool;
  }

  void setCellIdentifier(Gaugi::Tool *tool) {
    m_cellIdentifier = tool;
  }

private:
  std::string m_collectionKey;
  std::string m_hitsKey;
  std::string m_histPath;
  bool m_detailedHistograms;

  Gaugi::Tool *m_cellIdentifier;
  Gaugi::Tool *m_pulseGenerator;
  std::vector<Gaugi::Tool *> m_toolHandles;
};

#endif
