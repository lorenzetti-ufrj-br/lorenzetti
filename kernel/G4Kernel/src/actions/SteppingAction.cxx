
#include "G4Kernel/RunSequence.h"
#include "G4Kernel/actions/SteppingAction.h"

#include "G4Step.hh"
#include "G4StepPoint.hh"
#include "G4RunManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VProcess.hh"
#include "G4Kernel/G4SimulationSettings.h"

SteppingAction::SteppingAction()
  : IMsgService("SteppingAction"),
    G4UserSteppingAction()
{;}

//!=====================================================================

SteppingAction::~SteppingAction()
{;}

//!=====================================================================

void SteppingAction::UserSteppingAction(const G4Step* step)
{
  RunSequence* acc = static_cast<RunSequence*> (G4RunManager::GetRunManager()->GetNonConstCurrentRun()); 
  acc->ExecuteEvent(step);

  // LooperKiller (Athena LooperKiller.cxx): once a track reaches maxTrackSteps, log up to printSteps
  // steps for diagnosis, then kill the track and abort the event at maxTrackSteps + printSteps.
  // Spots of frozen showers have no track.
  const auto &simCfg = G4SimulationSettings::instance();
  if( simCfg.maxTrackSteps > 0 && step->GetTrack() ){
    G4Track *track = step->GetTrack();
    const int nSteps = track->GetCurrentStepNumber();
    if( nSteps >= simCfg.maxTrackSteps ){
      if( nSteps < simCfg.maxTrackSteps + simCfg.printSteps ){
        const G4StepPoint *preP = step->GetPreStepPoint();
        const G4StepPoint *postP = step->GetPostStepPoint();
        const G4ThreeVector pos = preP ? preP->GetPosition() : G4ThreeVector();
        const char *volName = (preP && preP->GetPhysicalVolume()) ? preP->GetPhysicalVolume()->GetName().c_str() : "<none>";
        const char *procName = (postP && postP->GetProcessDefinedStep()) ? postP->GetProcessDefinedStep()->GetProcessName().c_str() : "<none>";
        MSG_WARNING( "LooperKiller step " << nSteps
                     << " | trackID=" << track->GetTrackID()
                     << " particle=" << track->GetDefinition()->GetParticleName()
                     << " Ekin=" << track->GetKineticEnergy() / MeV << " MeV"
                     << " pos=(" << pos.x() / mm << ", " << pos.y() / mm << ", " << pos.z() / mm << ") mm"
                     << " vol=" << volName
                     << " proc=" << procName );
      } else {
        track->SetTrackStatus( fStopAndKill );
        acc->lock();
        G4Exception("SteppingAction::UserSteppingAction()", "LooperKiller", EventMustBeAborted,
                    "Looper killed after exceeding MaxTrackSteps + PrintSteps");
        return;
      }
    }
  }
  
  if (acc->timeout())
  {
    acc->lock(); // Force skip the post execute step
    std::string msg = "Event timeout!";
    G4Exception("RunSequence::UserSteppingAction()", "WatchDog", EventMustBeAborted, msg.c_str());
  }  
}

//!=====================================================================






