import unittest
import feature


class WorkflowTest(unittest.TestCase):
    def test_identity_faq_intake_escalation_and_fallback(self):
        s, at = feature.initial(), 2000000000
        feature.act(s, "profile", {**s["profile"], "business": "Example Auto", "hours": "Open at ten",
                                   "instructions": "Welcome to the test desk."}, at)
        self.assertIn("Example Auto", feature.act(s, "call", {"utterance": "Hello"}, at)["reply"])
        self.assertEqual(feature.act(s, "call", {"utterance": "What are your hours?"}, at)["reply"], "Open at ten")
        self.assertEqual(feature.act(s, "call", {"utterance": "I am unsure"}, at)["route"], "fallback")
        self.assertEqual(feature.act(s, "call", {"utterance": "Fire emergency"}, at)["route"], "emergency")
        calls = {"utterance": "I need a person", "name": "Demo Caller", "callback": "202 555 0100"}
        response = feature.act(s, "call", calls, at)
        self.assertEqual(response["route"], "escalation")
        self.assertNotIn("callback", response)
        self.assertEqual(feature.act(s, "resolve", {"id": response["reference"]}, at)["status"], "resolved")
        self.assertEqual(len(s["intake"]), 1)
