"""Compare speech analytics with hand-labeled synthetic interview answers."""

import unittest

from backend.sentiment_tracker import analyze_session


TOLERANCE_MS = 250
PATTERNS = ("pace_faster", "pace_slower", "pause", "possible_restart")


def synthetic_answer(session_id, end_ms, segments=(), window_word_counts=()):
    return {
        "sessionId": session_id,
        "questionId": "q1",
        "answerId": "a1",
        "startMs": 0,
        "endMs": end_ms,
        "transcriptSegments": [
            {"startMs": start, "endMs": end, "text": text}
            for start, end, text in segments
        ],
        "speechWindows": [
            {"startMs": index * 15000, "endMs": (index + 1) * 15000, "wordCount": words}
            for index, words in enumerate(window_word_counts)
        ],
    }


SAMPLES = [
    synthetic_answer("changes", 45000, [
        (500, 6500, "I coordinated the weekly release."),
        (10200, 14500, "Actually, let me start again. I led the release."),
        (15100, 29700, "The team agreed on a checklist."),
        (30200, 44700, "We used the checklist for each release."),
    ], (25, 40, 15)),
    synthetic_answer("steady", 45000, [
        (100, 12300, "I wrote the deployment guide."),
        (15200, 29800, "We tried the guide together."),
        (30100, 44700, "The team updated the examples."),
    ], (25, 25, 25)),
    synthetic_answer("short", 5000, [(400, 2200, "I wrote the guide.")]),
    synthetic_answer("missing_timing", 45000, window_word_counts=(25, 40, 15)),
    synthetic_answer("threshold_and_cue", 9000, [
        (200, 2000, "I managed the release."),
        (5000, 8000, "I'll start over. I managed the rollout."),
    ]),
    synthetic_answer("implicit_restart", 7000, [
        (300, 5000, "I worked on the— I worked on the accessibility project."),
    ]),
    synthetic_answer("quoted_cue", 6000, [
        (400, 4000, "Let me start again was the phrase I practiced yesterday."),
    ]),
]

# Session ID, answer ID, pattern, and hand-labeled start/end offsets in ms.
# The changes fixture uses approximate human annotations for the pause and restart.
LABELS = [
    ("changes", "a1", "pace_faster", 15000, 30000),
    ("changes", "a1", "pace_slower", 30000, 45000),
    ("changes", "a1", "pause", 6600, 10100),
    ("changes", "a1", "possible_restart", 10300, 14400),
    ("threshold_and_cue", "a1", "pause", 2000, 5000),
    ("threshold_and_cue", "a1", "possible_restart", 5000, 8000),
    ("implicit_restart", "a1", "possible_restart", 300, 5000),
]


def detected_moments(summaries):
    moments = []
    for session_id, summary in summaries.items():
        for finding in summary["findings"]:
            pattern = finding["kind"]
            if pattern == "pace":
                pattern = "pace_faster" if finding["relativeChange"] > 0 else "pace_slower"
            moments.append((session_id, finding["answerId"], pattern, finding["startMs"], finding["endMs"]))
    return moments


def compare_moments(labels, detections):
    """Match the nearest detection once per label in these nonoverlapping fixtures."""
    false_alarms = list(detections)
    correct = []
    missed = []
    for label in labels:
        matches = [
            moment for moment in false_alarms
            if moment[:3] == label[:3]
            and abs(moment[3] - label[3]) <= TOLERANCE_MS
            and abs(moment[4] - label[4]) <= TOLERANCE_MS
        ]
        if matches:
            nearest = min(matches, key=lambda moment: abs(moment[3] - label[3]) + abs(moment[4] - label[4]))
            correct.append(nearest)
            false_alarms.remove(nearest)
        else:
            missed.append(label)
    return correct, missed, false_alarms


class SpeechValidationTest(unittest.TestCase):
    def test_tolerance_is_inclusive_for_both_bounds_and_matches_only_once(self):
        label = ("session", "a1", "pause", 1000, 4000)
        at_limit = ("session", "a1", "pause", 1250, 3750)
        beyond_start = ("session", "a1", "pause", 1251, 4000)
        beyond_end = ("session", "a1", "pause", 1000, 4251)
        wrong_answer = ("session", "a2", "pause", 1000, 4000)
        wrong_pattern = ("session", "a1", "possible_restart", 1000, 4000)
        detections = [at_limit, beyond_start, beyond_end, wrong_answer, wrong_pattern, at_limit]
        self.assertEqual(
            compare_moments([label], detections),
            ([at_limit], [], [beyond_start, beyond_end, wrong_answer, wrong_pattern, at_limit]),
        )

    def test_labeled_moments(self):
        correct, missed, false_alarms = compare_moments(LABELS, detected_moments(analyze_session(SAMPLES)))
        for pattern in PATTERNS:
            counts = [sum(moment[2] == pattern for moment in group) for group in (correct, missed, false_alarms)]
            print(f"{pattern}: {counts[0]} correct, {counts[1]} missed, {counts[2]} false alarms")
        for label, group in (("Missed", missed), ("False alarm", false_alarms)):
            for moment in group:
                print(f"{label}: {moment}")

        self.assertEqual(missed, [])
        self.assertEqual(false_alarms, [])

    def test_negative_and_unavailable_cases(self):
        summaries = analyze_session(SAMPLES)
        self.assertEqual(analyze_session([]), {})
        for session_id, expected_statuses in {
            "steady": ("ok", "ok", "ok"),
            "short": ("not enough data", "not enough data", "ok"),
            "missing_timing": ("not enough data", "not enough data", "not enough data"),
        }.items():
            with self.subTest(session=session_id):
                summary = summaries[session_id]
                self.assertEqual(summary["findings"], [])
                answer = summary["answers"][0]
                self.assertEqual(
                    (answer["paceStatus"], answer["pauseStatus"], answer["restartStatus"]),
                    expected_statuses,
                )
