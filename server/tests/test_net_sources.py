import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import net_sources

DATA = {
    "nets": [["VSB", 12], ["GND", 80], ["NetR1_1", 2], ["CH_A", 3]],
    "sources": [
        ["VSB", "power_port", "VSB", "AFE.SchDoc", 2900, 10300],
        ["VSB", "port", "VS", "AFE.SchDoc", 9500, 2600],
        ["GND", "power_port", "GND", "Channel.SchDoc", 100, 200],
        ["GND", "power_port", "GND", "Channel.SchDoc", 100, 200],
        ["GND", "power_port", "GND", "Channel.SchDoc", 100, 200],
        ["CH_A", "net_label", "CH_A", "Channel.SchDoc", 1, 2],
        ["CH_A", "net_label", "CH_B", "Channel.SchDoc", 3, 4],
    ],
}


class NetSourcesTest(unittest.TestCase):
    def setUp(self):
        self.nets = {n["net"]: n for n in net_sources.group(DATA)}

    def test_flags(self):
        self.assertIn("port_renamed", self.nets["VSB"]["flags"])
        self.assertEqual(self.nets["VSB"]["flags"].count("alias"), 0)
        self.assertEqual(len(self.nets["GND"]["sources"]), 1)
        self.assertEqual(self.nets["GND"]["sources"][0]["instances"], 3)
        self.assertIn("3 instances", self.nets["GND"]["flags"][0])
        self.assertNotIn("instances", self.nets["VSB"]["sources"][0])
        self.assertEqual(self.nets["CH_A"]["flags"], ["alias"])
        self.assertEqual(self.nets["NetR1_1"]["sources"], [])

    def test_select(self):
        all_nets = list(self.nets.values())
        self.assertEqual([n["net"] for n in net_sources.select(all_nets, net=["v*"])], ["VSB"])
        self.assertEqual([n["net"] for n in net_sources.select(all_nets, kind="net_label")], ["CH_A"])
        self.assertEqual([n["net"] for n in net_sources.select(all_nets, flagged_only=True)], ["VSB", "GND", "CH_A"])
        self.assertEqual(len(net_sources.select(all_nets, named_only=True)), 3)
        only_port = net_sources.select(all_nets, kind="port")
        self.assertEqual(only_port[0]["sources"][0]["text"], "VS")


if __name__ == "__main__":
    unittest.main()
