__all__ = ["Jpsi"]

from GaugiKernel import Cpp
from ROOT import generator


class Jpsi(Cpp):
    """Select J/psi -> l+ l- events (muons and/or electrons) inside the acceptance."""

    def __init__(self, name, gen,
                 EtaMax: float = 2.5,
                 MinPt: float = 0.0,
                 ZeroVertexParticles: bool = False,
                 EnableMuons: bool = True,
                 EnableElectrons: bool = False,
                 OutputLevel: int = 0
                 ):

        Cpp.__init__(self, generator.Jpsi(name, gen.core()))
        self.__gen = gen

        self.setProperty("OutputLevel", OutputLevel)
        self.setProperty("EtaMax", EtaMax)
        self.setProperty("MinPt", MinPt)
        self.setProperty("ZeroVertexParticles", ZeroVertexParticles)
        self.setProperty("EnableMuons", EnableMuons)
        self.setProperty("EnableElectrons", EnableElectrons)

    def gun(self):
        return self.__gen
