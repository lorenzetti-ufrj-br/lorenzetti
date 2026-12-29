
#ifndef RunManager_h
#define RunManager_h

#include "G4VUserDetectorConstruction.hh"
#include "G4Kernel/inputs/PrimaryGenerator.h"
#include "GaugiKernel/Algorithm.h"
#include "GaugiKernel/MsgStream.h"
#include "GaugiKernel/Property.h"


#include <vector>
#include <string>


class RunManager: public MsgService, 
                  public Gaugi::PropertyService
{
  public:

    RunManager( std::string name, PrimaryGenerator *gen, G4VUserDetectorConstruction *det );
    ~RunManager();
    
    void run( int evt=10000);

    void push_back( Gaugi::Algorithm* );

    void addUICommand( std::string cmd ){
      m_uiCommands.push_back( cmd );
    };

  private:

    void header();
    
    int         m_timeout;
    int         m_nThreads;
    float       m_seed;
    bool        m_useGUI;
    std::string m_physicsList;
    // Time limit of the neutron killer of the physics list, in ns (0 = Geant4 default, 10 us in FTFP_BERT)
    double      m_neutronTimeCut;
    bool        m_killNeutrinos;
    bool        m_killLowEnergyPhotons;
    bool        m_neutronRussianRoulette;
    bool        m_photonRussianRoulette;
    int         m_maxTrackSteps;
    int         m_printSteps;
    // G4FastSimulationPhysics for e-, e+, gamma and neutron (and pi+- when AtlasG4 is enabled)
    bool        m_fastSimulation;
    // Geant4 settings profile of ATLAS production (FTFP_BERT_ATL, 1 mm cuts, applyCuts, GeneralProcess)
    bool        m_atlasG4;
    std::string m_output;

    std::vector< Gaugi::Algorithm* >   m_acc;
    PrimaryGenerator                  *m_generator;
    G4VUserDetectorConstruction       *m_detector;
    std::vector< std::string >         m_uiCommands;
};
#endif
