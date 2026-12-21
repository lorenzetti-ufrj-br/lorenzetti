"""Unit tests for GaugiKernel.Metadata (ROOT generic write, cycle deduplication, propagation, Parquet)."""

import os
import sys
import tempfile
import unittest

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, os.path.join(_ROOT, "build/python"))

import ROOT
from dataclasses import dataclass
from GaugiKernel import ConfigFlags, JobFlags
from GaugiKernel.Metadata import (
    METADATA_DIR,
    deduplicate_root_metadata,
    propagate_metadata,
    read_root_metadata,
    write_root_metadata,
)


@dataclass(init=False)
class _MetaTestFlags(JobFlags):
    SampleFlag: str = "enabled"


class TestMetadata(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root_in = os.path.join(self.tmpdir.name, "in.HIT.root")
        self.root_out = os.path.join(self.tmpdir.name, "out.ESD.root")
        for path in (self.root_in, self.root_out):
            f = ROOT.TFile.Open(path, "RECREATE")
            f.Close()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_generic_scalar_write_and_deduplication(self):
        # Simulate 4 duplicate cycles left by manual hadd
        f = ROOT.TFile.Open(self.root_in, "UPDATE")
        md = f.mkdir(METADATA_DIR)
        md.cd()
        for _ in range(4):
            ROOT.TNamed("Detector", "GALTIC").Write()
            ROOT.TNamed("SchemaVersion", "1.0").Write()
        f.Close()

        meta = {
            "SchemaVersion": "1.0",
            "Detector": "GALTIC",
            "Version": 2,
            "CustomFlag": True,
            "Flags": {"G4Flags": {"PhysicsList": "FTFP_BERT"}},
        }
        write_root_metadata(self.root_in, meta)
        deduplicate_root_metadata(self.root_in)

        f = ROOT.TFile.Open(self.root_in, "READ")
        keys = [(k.GetName(), k.GetCycle()) for k in f.GetDirectory(METADATA_DIR).GetListOfKeys()]
        f.Close()

        names = {name for name, _ in keys}
        self.assertEqual(names, {"SchemaVersion", "Detector", "Version", "CustomFlag", "ConfigJSON"})
        self.assertTrue(all(cycle == 1 for _, cycle in keys), f"Expected cycle 1 only, got {keys}")

        loaded = read_root_metadata(self.root_in)
        self.assertEqual(loaded["Detector"], "GALTIC")
        self.assertEqual(loaded["Version"], 2)
        self.assertTrue(loaded["CustomFlag"])
        self.assertEqual(loaded["Flags"]["G4Flags"]["PhysicsList"], "FTFP_BERT")

    def test_propagate_metadata_with_config_flags(self):
        write_root_metadata(self.root_in, {"Detector": "GALTIC", "Version": 2})
        merged = propagate_metadata(
            self.root_in,
            self.root_out,
            step="digit_trf",
            flags=ConfigFlags.to_dict(),
        )
        self.assertEqual(merged["Detector"], "GALTIC")
        self.assertEqual(merged["Provenance"][-1]["step"], "digit_trf")
        self.assertIn("Flags", merged)

        loaded = read_root_metadata(self.root_out)
        self.assertEqual(loaded["Detector"], "GALTIC")
        self.assertEqual(loaded["Provenance"][-1]["step"], "digit_trf")


if __name__ == "__main__":
    unittest.main()
