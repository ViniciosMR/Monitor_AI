import unittest

from app.services.alerts import evaluate_alerts


class EvaluateAlertsTests(unittest.TestCase):
    def test_alerts_include_metrics_at_the_threshold(self):
        alerts = evaluate_alerts(
            {"cpu_percent": 85, "memory_percent": 84.9, "disk_percent": 90}
        )

        self.assertEqual([alert["alert"] for alert in alerts], ["HIGH_CPU_USAGE", "HIGH_DISK_USAGE"])

    def test_missing_metrics_do_not_create_alerts(self):
        self.assertEqual(evaluate_alerts({}), [])
