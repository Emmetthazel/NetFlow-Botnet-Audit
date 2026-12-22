"""Tests des mesures, des libelles CTU-13 et des seuils."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_ctu13 as audit
import metrics

RESULTS = ROOT / "results" / "audit_metrics.json"


class LabelTests(unittest.TestCase):
    def test_from_botnet_is_infected_flow(self):
        self.assertTrue(metrics.is_infected_flow("flow=From-Botnet-V42-TCP-CC1"))

    def test_to_botnet_is_not_an_infected_host_flow(self):
        self.assertFalse(metrics.is_infected_flow("flow=To-Botnet-V42-TCP"))

    def test_background_and_normal_are_not_infected(self):
        self.assertFalse(metrics.is_infected_flow("flow=Background-TCP-Established"))
        self.assertFalse(metrics.is_infected_flow("flow=From-Normal-V42"))

    def test_empty_label(self):
        self.assertFalse(metrics.is_infected_flow(""))
        self.assertFalse(metrics.is_infected_flow(None))
        self.assertFalse(metrics.is_c2_flow(""))

    def test_cc_requires_from_botnet(self):
        self.assertTrue(metrics.is_c2_flow("flow=From-Botnet-V46-TCP-CC12-HTTP"))
        self.assertFalse(metrics.is_c2_flow("flow=To-Botnet-V46-TCP-CC12-HTTP"))
        self.assertFalse(metrics.is_c2_flow("flow=From-Botnet-V46-TCP-HTTP"))

    def test_missing_numeric_fields(self):
        self.assertIsNone(metrics.safe_int(""))
        self.assertIsNone(metrics.safe_int("abc"))
        self.assertEqual(metrics.safe_int("80"), 80)


class OrientTests(unittest.TestCase):
    def test_external_to_external_is_ignored(self):
        self.assertIsNone(audit.orient("8.8.8.8", "1.1.1.1", "53", "53"))

    def test_outbound_internal_host(self):
        host, remote, _sport, dport, direction = audit.orient(
            "147.32.84.165", "173.192.170.88", "4000", "80"
        )
        self.assertEqual(host, "147.32.84.165")
        self.assertEqual(remote, "173.192.170.88")
        self.assertEqual(dport, "80")
        self.assertEqual(direction, "sortant")

    def test_inbound_keeps_internal_host(self):
        host, remote, host_port, _remote_port, direction = audit.orient(
            "222.160.227.154", "147.32.84.165", "1200", "32234"
        )
        self.assertEqual(host, "147.32.84.165")
        self.assertEqual(remote, "222.160.227.154")
        self.assertEqual(host_port, "32234")
        self.assertEqual(direction, "entrant")


class ConfusionTests(unittest.TestCase):
    def test_balanced_case(self):
        scored = metrics.confusion({"a", "b"}, {"b", "c"}, {"a", "b", "c", "d"})
        self.assertEqual((scored["tp"], scored["fp"], scored["tn"], scored["fn"]), (1, 1, 1, 1))
        self.assertEqual(scored["precision"], 0.5)
        self.assertEqual(scored["recall"], 0.5)
        self.assertEqual(scored["specificity"], 0.5)
        self.assertEqual(scored["accuracy"], 0.5)
        self.assertEqual(scored["f1"], 0.5)
        self.assertEqual(scored["false_negatives"], ["a"])

    def test_no_alert_makes_precision_undefined(self):
        scored = metrics.confusion({"a"}, set(), {"a", "b"})
        self.assertIsNone(scored["precision"])
        self.assertEqual(scored["recall"], 0.0)
        self.assertIsNone(scored["f1"])
        self.assertEqual(scored["fn"], 1)
        self.assertEqual(scored["tn"], 1)

    def test_universe_is_extended_when_incomplete(self):
        scored = metrics.confusion({"a"}, {"a"}, set())
        self.assertEqual(scored["tp"], 1)
        self.assertEqual(scored["universe"], 1)

    def test_pool_recomputes_rates_from_counts(self):
        pooled = metrics.pool_counts(
            [
                {"tp": 1, "fp": 1, "tn": 1, "fn": 1},
                {"tp": 1, "fp": 0, "tn": 2, "fn": 0},
            ]
        )
        self.assertEqual((pooled["tp"], pooled["fp"], pooled["tn"], pooled["fn"]), (2, 1, 3, 1))
        self.assertEqual(pooled["recall"], round(2 / 3, 4))
        self.assertEqual(pooled["precision"], round(2 / 3, 4))

    def test_p2p_pairs_are_not_c2_predictions(self):
        beacon = {("10.0.0.1", "1.2.3.4")}
        dedicated = {("10.0.0.1", "5.6.7.8")}
        predicted = metrics.c2_predictions(beacon, dedicated)
        self.assertEqual(predicted, beacon | dedicated)
        self.assertNotIn(("10.0.0.9", "9.9.9.9"), predicted)


class ThresholdTests(unittest.TestCase):
    def test_beacon_cv_threshold_changes_detection(self):
        rows = [
            {
                "host": "147.32.84.165",
                "remote": "1.2.3.4",
                "port": "6667",
                "cv": 0.39,
                "median": 60,
                "excluded_ports": {"80", "443"},
            },
            {
                "host": "147.32.84.170",
                "remote": "5.6.7.8",
                "port": "6667",
                "cv": 0.55,
                "median": 60,
                "excluded_ports": {"80", "443"},
            },
        ]
        strict_hosts, strict_channels = metrics.beacon_alerts(rows, 0.40)
        loose_hosts, _channels = metrics.beacon_alerts(rows, 0.60)
        self.assertEqual(strict_hosts, {"147.32.84.165"})
        self.assertEqual(strict_channels, {("147.32.84.165", "1.2.3.4")})
        self.assertEqual(loose_hosts, {"147.32.84.165", "147.32.84.170"})

    def test_beacon_ignores_web_ports(self):
        rows = [
            {
                "host": "147.32.84.165",
                "remote": "1.2.3.4",
                "port": "80",
                "cv": 0.1,
                "median": 60,
                "excluded_ports": {"80"},
            }
        ]
        hosts, channels = metrics.beacon_alerts(rows, 0.40)
        self.assertEqual(hosts, set())
        self.assertEqual(channels, set())

    def test_dedicated_web_threshold(self):
        rows = [
            {
                "host": "147.32.84.165",
                "remote": "1.2.3.4",
                "port": "80",
                "flows": 25,
                "span": 400,
                "web": True,
                "service": True,
            }
        ]
        current_hosts, _channels = metrics.dedicated_alerts(rows, 30, 300, 6, 60)
        looser_hosts, looser_channels = metrics.dedicated_alerts(rows, 20, 300, 6, 60)
        self.assertEqual(current_hosts, set())
        self.assertEqual(looser_channels, {("147.32.84.165", "1.2.3.4")})

    def test_icmp_and_scan_thresholds(self):
        icmp = [{"host": "147.32.84.165", "flows": 50}, {"host": "147.32.84.170", "flows": 90}]
        self.assertEqual(metrics.icmp_hosts_at(icmp, 80), {"147.32.84.170"})
        self.assertEqual(metrics.icmp_hosts_at(icmp, 40), {"147.32.84.165", "147.32.84.170"})
        scan = [
            {"host": "147.32.84.165", "destinations": 30, "avg_pkts": 1.5},
            {"host": "147.32.84.170", "destinations": 80, "avg_pkts": 10},
        ]
        self.assertEqual(metrics.scan_hosts_at(scan, 40), set())
        self.assertEqual(metrics.scan_hosts_at(scan, 20), {"147.32.84.165"})

    def test_gap_statistics_reject_too_few_flows(self):
        self.assertIsNone(metrics.cv_and_median_gap([1, 2, 3]) if False else audit.cv_and_median_gap([1, 2, 3]))
        variation, median = audit.cv_and_median_gap([0, 10, 20, 30, 40, 50])
        self.assertEqual(variation, 0.0)
        self.assertEqual(median, 10)


class ResultConsistencyTests(unittest.TestCase):
    def test_generated_results_match_the_host_count(self):
        if not RESULTS.exists():
            self.skipTest("resultats non generes")
        results = json.loads(RESULTS.read_text(encoding="utf-8"))
        self.assertIsInstance(results, list)
        if not results or "host_confusion" not in results[0]:
            self.skipTest("evaluation non encore presente dans le JSON")
        tp = sum(item["host_confusion"]["tp"] for item in results)
        fn = sum(item["host_confusion"]["fn"] for item in results)
        self.assertEqual(tp + fn, 8)
        for item in results:
            host = item["host_confusion"]
            self.assertEqual(host["tp"] + host["fp"] + host["tn"] + host["fn"], host["universe"])
            channel = item["c2_confusion"]
            self.assertEqual(
                channel["tp"] + channel["fp"] + channel["tn"] + channel["fn"],
                channel["universe"],
            )
            self.assertIsNone(item["rules"]["flood_icmp"]["c2_channel"])
            self.assertIsNone(item["rules"]["pair_a_pair"]["c2_channel"])


if __name__ == "__main__":
    unittest.main()
