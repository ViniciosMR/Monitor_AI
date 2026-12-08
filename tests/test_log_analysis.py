import unittest
from unittest.mock import patch

from app.services.log_analysis import analyze_logs


class AnalyzeLogsTests(unittest.TestCase):
    @patch("app.services.log_analysis.LLM_API_KEY", None)
    def test_detects_timeout_and_returns_actionable_recommendations(self):
        result = analyze_logs("ERROR: request timed out")

        self.assertEqual(result["source"], "rules")
        self.assertTrue(any("timeout" in cause.lower() for cause in result["likely_causes"]))
        self.assertTrue(result["recommendations"])
        self.assertEqual(result["anomalous_lines"], ["ERROR: request timed out"])
        self.assertIsNone(result["llm_suggestion"])

    @patch("app.services.log_analysis.LLM_API_KEY", None)
    def test_unknown_logs_return_an_explicit_fallback_explanation(self):
        result = analyze_logs("service started")

        self.assertEqual(result["anomalous_lines"], [])
        self.assertIn("Nenhum padrão", result["likely_causes"][0])
