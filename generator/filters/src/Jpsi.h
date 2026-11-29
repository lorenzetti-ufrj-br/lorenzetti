#ifndef Evtgen_Jpsi_h
#define Evtgen_Jpsi_h

#include "GenKernel/IAlgorithm.h"
#include "GenKernel/IGenerator.h"

namespace generator {

  // Selects events with a J/psi decaying to l+ l- (muons and/or electrons)
  // with both leptons inside the eta/pT acceptance.
  class Jpsi : public IAlgorithm
  {
    public:

      Jpsi(const std::string& name, IGenerator* gen);
      ~Jpsi();

      virtual StatusCode initialize() override;
      virtual StatusCode execute(Event& ctx) override;
      virtual StatusCode finalize() override;

    protected:

      bool isSelectedLepton(int abs_pid) const;

      float m_minPt;
      float m_etaMax;
      bool  m_zeroVertexParticles;
      bool  m_enableMuons;
      bool  m_enableElectrons;
  };

}
#endif
