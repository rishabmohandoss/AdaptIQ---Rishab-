import json
import unittest

from backend.sentiment_tracker import SessionValidationError, analyze_answer_moments, analyze_session


def answer(answer_id, start, end, *segments):
    return {
        "sessionId": "session",
        "questionId": f"question-{answer_id}",
        "answerId": answer_id,
        "startMs": start,
        "endMs": end,
        "transcriptSegments": [
            {"startMs": start, "endMs": end, "text": text}
            for start, end, text in segments
        ],
    }


class AnswerMomentsTest(unittest.TestCase):
    def test_dashboard_analysis_rejects_fields_outside_the_input_contract(self):
        for field in ("audio", "video", "transcript"):
            with self.subTest(field=field):
                sample = answer("1", 0, 5000)
                sample[field] = "synthetic payload"
                with self.assertRaisesRegex(SessionValidationError, "outside the version 1 contract"):
                    analyze_session(sample)

    def test_dashboard_response_combines_checks_without_transcript_text(self):
        summary = analyze_session([
            answer("1", 0, 15000, (100, 500, "Private transcript.")),
            answer("2", 15000, 30000, (15100, 15500, "Private transcript.")),
            answer("3", 30000, 45000,
                   (30100, 30500, "Private transcript."),
                   (33500, 34500, "Let me start again.")),
            answer("4", 45000, 47000),
        ])["session"]

        self.assertEqual(summary["analysisStatus"], "partial")
        self.assertEqual(summary["baselineWpm"], 8)
        self.assertEqual([item["relativeChange"] for item in summary["paceMeasurements"]], [0, 0, 2])
        self.assertEqual(
            [(item["kind"], item["startMs"], item["endMs"]) for item in summary["findings"]],
            [("pace", 30000, 45000), ("pause", 30500, 33500), ("possible_restart", 33500, 34500)],
        )
        evaluated, _, _, missing = summary["answers"]
        self.assertEqual((evaluated["paceStatus"], evaluated["restartStatus"]), ("ok", "ok"))
        self.assertEqual(missing["answerLengthMs"], 2000)
        self.assertEqual(missing["restartStatus"], "not enough data")
        self.assertNotIn("Private transcript", json.dumps(summary, allow_nan=False))
        self.assertNotIn("Let me start again", json.dumps(summary, allow_nan=False))
        self.assertEqual(
            [item["message"] for item in summary["findings"]],
            [
                "You spoke faster in this part of your answer than your typical pace in this interview.",
                "There was a pause between parts of your answer.",
                "You may have restarted a sentence here.",
            ],
        )
        self.assertTrue(all(item["suggestion"] for item in summary["findings"]))

    def test_only_bracketed_gaps_count_and_overlapping_speech_extends_the_bound(self):
        answers = [
            answer("1", 0, 22000, (4000, 8000, "First."),
                   (5000, 6000, "More."), (11000, 12000, "Last.")),
            answer("2", 30000, 42000, (36000, 37000, "Another answer.")),
            answer("3", 45000, 59000),
        ]
        summary = analyze_answer_moments(answers)["session"]
        self.assertEqual(summary["pauseTimingByAnswer"], {
            "1": "available", "2": "unavailable", "3": "unavailable",
        })
        self.assertEqual(len(summary["findings"]), 1)
        finding = summary["findings"][0]
        self.assertEqual(
            (finding["answerId"], finding["startMs"], finding["endMs"], finding["kind"]),
            ("1", 8000, 11000, "pause"),
        )
        self.assertTrue(finding["reason"])
        self.assertEqual(
            analyze_answer_moments(answers, pause_threshold_ms=3001)["session"]["findings"],
            [],
        )

    def test_explicit_restart_cues_are_possible_restarts_at_segment_time(self):
        sample = answer(
            "1", 0, 5000,
            (100, 1000, "My coach said let me start again."),
            (1200, 3000, "Actually, LET ME START AGAIN. I led a team."),
            (3400, 4000, "I'll start over."),
        )
        findings = analyze_answer_moments(sample)["session"]["findings"]
        self.assertEqual(
            [(item["kind"], item["answerId"], item["startMs"]) for item in findings],
            [("possible_restart", "1", 1200), ("possible_restart", "1", 3400)],
        )
        self.assertTrue(all(item["reason"] for item in findings))
