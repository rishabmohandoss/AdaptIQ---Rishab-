"""Validate AdaptIQ interview analytics inputs and analyze speech patterns."""

import json
import math
import re
from statistics import median


class SessionValidationError(ValueError):
    """An input could not be prepared for analysis."""


_BOUNDS = ("startMs", "endMs")
_ANSWER_FIELDS = ("sessionId", "questionId", "answerId", *_BOUNDS, "transcriptSegments")
_SEGMENT_FIELDS = (*_BOUNDS, "text")
_MEASUREMENTS = ("wordCount", "speakingMs", "pauseCount", "pauseMs", "fillerCount")
_REFLECTION_COPY = {
    "faster": (
        "You spoke faster in this part of your answer than your typical pace in this interview.",
        "If you’d like to try a different pace, you could take a brief pause between your main points.",
    ),
    "slower": (
        "You spoke more slowly in this part of your answer than your typical pace in this interview.",
        "You could reflect on whether that pace gave you time to explain your point the way you wanted.",
    ),
    "pause": (
        "There was a pause between parts of your answer.",
        "If you’d like, think about whether the pause gave you time to gather your thoughts.",
    ),
    "possible_restart": (
        "You may have restarted a sentence here.",
        "If you’d like, reflect on whether beginning the sentence again helped you express your point.",
    ),
}
_RESTART_CUE = re.compile(
    r"(?:^|[.!?] ) *(?:(?:actually|sorry)[, ]+)?"
    r"(?:let me (?:start (?:again|over)|restart)|i(?:['’]ll| will) start (?:again|over)) *(?:[.!?]|$)",
    re.IGNORECASE | re.ASCII,
)
_INTERRUPTED_OPENING = re.compile(
    r"(?:^|[.!?] ) *([a-z]+ [a-z]+)(?: [a-z]+)* *(?:—|–|--|…|\.{3}) *\1\b",
    re.IGNORECASE | re.ASCII,
)
_REPEATED_OPENING = re.compile(
    r"(?:^|[.!?] ) *([a-z]+ [a-z]+ [a-z]+)(?: [a-z]+)*? \1 [a-z]+",
    re.IGNORECASE | re.ASCII,
)


def _restart_reason(text):
    normalized = " ".join(text.split())
    if _INTERRUPTED_OPENING.search(normalized) or _REPEATED_OPENING.search(normalized):
        return "The opening words of a sentence were repeated."
    if _RESTART_CUE.search(normalized):
        return "Transcript contains an explicit start-over phrase."
    return None


# checks that all fiels have data and there are no extra fields. if there is, returns an error w/ a path to file
def _check_fields(record, path, required, optional=()):
    if not isinstance(record, dict):
        raise SessionValidationError(f"{path}: expected an object")
    for field in required:
        if field not in record:
            raise SessionValidationError(f"{path}.{field}: required field is missing")
    for field in record:
        if field not in required and field not in optional:
            raise SessionValidationError(f"{path}: field outside the version 1 contract")

# checks that a value is a nonnegative integer
def _check_integer(value, path):
    if type(value) is not int or value < 0:
        raise SessionValidationError(f"{path}: expected a nonnegative integer")

#checks that a value is a nonempty string
def _check_text(value, path):
    if not isinstance(value, str) or not value.strip():
        raise SessionValidationError(f"{path}: expected a nonempty string")

# checks that startMs and endMs are nonnegative integers and that endMs is greater than startMs
def _check_bounds(record, path):
    for field in _BOUNDS:
        _check_integer(record[field], f"{path}.{field}")
    if record["endMs"] <= record["startMs"]:
        raise SessionValidationError(f"{path}.endMs: must be greater than startMs")

# validates transcript segments and speech windows, ensuring they are chronological and do not overlap. Also checks that speech windows have at least one measurement and that the measurements are valid.
def _prepare_intervals(answer, field, path, *, windows=False):
    intervals = answer[field]
    if not isinstance(intervals, list):
        raise SessionValidationError(f"{path}.{field}: expected an array")

    prepared = []
    earliest_start = answer["startMs"]
    for index, interval in enumerate(intervals):
        item_path = f"{path}.{field}[{index}]"
        if windows:
            _check_fields(interval, item_path, _BOUNDS, _MEASUREMENTS)
        else:
            _check_fields(interval, item_path, _SEGMENT_FIELDS, ("confidence",))
        _check_bounds(interval, item_path)
        start, end = interval["startMs"], interval["endMs"]
        if start < answer["startMs"] or end > answer["endMs"]:
            raise SessionValidationError(f"{item_path}: must lie within the answer")
        if start < earliest_start:
            rule = "must be chronological and nonoverlapping" if windows else "must be chronological"
            raise SessionValidationError(f"{item_path}.startMs: {rule}")

        if windows:
            measurements = interval.keys() & set(_MEASUREMENTS)
            if not measurements:
                raise SessionValidationError(f"{item_path}: at least one measurement is required")
            for name in _MEASUREMENTS:
                if name in measurements:
                    _check_integer(interval[name], f"{item_path}.{name}")
                    if name in ("speakingMs", "pauseMs") and interval[name] > end - start:
                        raise SessionValidationError(f"{item_path}.{name}: exceeds the window duration")
            earliest_start = end
        else:
            _check_text(interval["text"], f"{item_path}.text")
            if "confidence" in interval:
                confidence = interval["confidence"]
                if type(confidence) not in (int, float) or not 0 <= confidence <= 1:
                    raise SessionValidationError(f"{item_path}.confidence: expected a number from 0 to 1")
            earliest_start = start
        prepared.append(dict(interval))
    return prepared

# prepares a mapping from session ID to lists of validated answers, ensuring that answers are chronological and that there are no duplicate answer IDs within a session. Raises SessionValidationError for invalid input.
def prepare_sessions(data):
    """Return a mapping from session ID to chronological lists of validated answers.

    Accept a decoded answer object or list of answers, or a string containing that
    JSON. Use an empty list for no answers. Each answer retains its question ID,
    answer ID, and nested session-relative intervals. Invalid input raises
    SessionValidationError with the location and reason, without returning partial data.
    """
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError as error:
            raise SessionValidationError(
                f"Invalid JSON at line {error.lineno}, column {error.colno}: {error.msg}"
            ) from None

    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise SessionValidationError("Expected an answer object or an array of answers")

    sessions = {}
    seen_answers = {}
    for index, answer in enumerate(data):
        path = f"answers[{index}]"
        _check_fields(answer, path, _ANSWER_FIELDS, ("speechWindows",))
        for field in ("sessionId", "questionId", "answerId"):
            _check_text(answer[field], f"{path}.{field}")
        _check_bounds(answer, path)

        session_id = answer["sessionId"]
        answers = sessions.setdefault(session_id, [])
        answer_ids = seen_answers.setdefault(session_id, set())
        if answer["answerId"] in answer_ids:
            raise SessionValidationError(f"{path}.answerId: duplicate answer ID within the session")
        if answers and answer["startMs"] < answers[-1]["startMs"]:
            raise SessionValidationError(f"{path}.startMs: answers must be chronological within the session")

        prepared = dict(answer)
        prepared["transcriptSegments"] = _prepare_intervals(answer, "transcriptSegments", path)
        if "speechWindows" in answer:
            prepared["speechWindows"] = _prepare_intervals(answer, "speechWindows", path, windows=True)
        answers.append(prepared)
        answer_ids.add(answer["answerId"])

    return sessions


def _pace_windows(answer, window_ms, min_confidence):
    """Yield measured WPM for full windows with usable transcript evidence."""
    segments = answer["transcriptSegments"]
    if not segments:
        return
    measurements = [
        window for window in answer.get("speechWindows", ()) if "wordCount" in window
    ]
    segment_index = measurement_index = 0
    for start in range(answer["startMs"], answer["endMs"] - window_ms + 1, window_ms):
        end = start + window_ms
        while segment_index < len(segments) and segments[segment_index]["endMs"] <= start:
            segment_index += 1
        overlapping = []
        for index in range(segment_index, len(segments)):
            segment = segments[index]
            if segment["startMs"] >= end:
                break
            if segment["endMs"] > start:
                overlapping.append(segment)
        if any(
            segment.get("confidence", 1) < min_confidence for segment in overlapping
        ):
            continue

        while (
            measurement_index < len(measurements)
            and measurements[measurement_index]["endMs"] <= start
        ):
            measurement_index += 1
        cursor = start
        word_count = 0
        for index in range(measurement_index, len(measurements)):
            measurement = measurements[index]
            if measurement["startMs"] != cursor or measurement["endMs"] > end:
                break
            cursor = measurement["endMs"]
            word_count += measurement["wordCount"]
            if cursor == end:
                break

        if cursor != end:
            # Segment timing cannot determine which words fell across a boundary.
            cursor = start
            word_count = 0
            for segment in overlapping:
                if segment["startMs"] < cursor or segment["endMs"] > end:
                    break
                word_count += sum(
                    any(character.isalnum() for character in token)
                    for token in segment["text"].split()
                )
                cursor = segment["endMs"]
            else:
                if word_count:
                    yield start, end, word_count * 60000 / window_ms
            continue
        yield start, end, word_count * 60000 / window_ms


def analyze_pace(
    data, *, window_ms=15000, threshold=0.25, min_windows=3, min_confidence=0.6
):
    """Return version 1 pace summaries keyed by session ID.

    Each session represents one student. Its baseline is the median of its
    eligible full windows. Flag relative deviations at or above threshold.
    Confidence is checked when supplied. Short trailing windows are excluded.
    """
    return _analyze_pace(
        prepare_sessions(data), window_ms, threshold, min_windows, min_confidence
    )


def _analyze_pace(sessions, window_ms, threshold, min_windows, min_confidence, *, detailed=False):
    _check_integer(window_ms, "window_ms")
    _check_integer(min_windows, "min_windows")
    if window_ms == 0 or min_windows < 2:
        raise ValueError("window_ms must be positive and min_windows must be at least two")
    if type(threshold) not in (int, float) or not 0 < threshold < math.inf:
        raise ValueError("threshold must be a finite positive relative change")
    if type(min_confidence) not in (int, float) or not 0 <= min_confidence <= 1:
        raise ValueError("min_confidence must be between zero and one")

    summaries = {}
    for session_id, answers in sessions.items():
        observations = sorted([
            (answer, start, end, wpm)
            for answer in answers
            for start, end, wpm in _pace_windows(answer, window_ms, min_confidence)
        ], key=lambda item: item[1])
        baseline = None
        if len(observations) >= min_windows:
            baseline = median(wpm for _, _, _, wpm in observations)
        if baseline == 0:
            baseline = None
        summary = {
            "version": 1,
            "sessionId": session_id,
            "status": "ok" if baseline is not None else "not enough data",
            "findings": [],
        }
        summaries[session_id] = summary
        measurements = [
            {
                "questionId": answer["questionId"],
                "answerId": answer["answerId"],
                "startMs": start,
                "endMs": end,
                "wpm": wpm,
                "relativeChange": (wpm - baseline) / baseline if baseline is not None else None,
            }
            for answer, start, end, wpm in observations
        ]
        if detailed:
            summary.update(baselineWpm=baseline, paceMeasurements=measurements)
        for measurement in measurements:
            change = measurement["relativeChange"]
            if change is not None and abs(change) >= threshold:
                finding = dict(measurement, kind="pace", baselineWpm=baseline)
                if not detailed:
                    del finding["relativeChange"]
                summary["findings"].append(finding)
    return summaries


def analyze_answer_moments(data, *, pause_threshold_ms=3000):
    """Return version 1 pause and possible restart summaries by session ID.

    Timed transcript segments serve as speech intervals. Only gaps bracketed
    by speech within one answer are eligible. A restart cue is timestamped at
    the start of its containing segment because word timing is unavailable.
    """
    return _analyze_answer_moments(prepare_sessions(data), pause_threshold_ms)


def _analyze_answer_moments(sessions, pause_threshold_ms):
    _check_integer(pause_threshold_ms, "pause_threshold_ms")
    if pause_threshold_ms == 0:
        raise ValueError("pause_threshold_ms must be positive")

    summaries = {}
    for session_id, answers in sessions.items():
        findings = []
        pause_timing = {}
        for answer in answers:
            answer_id = answer["answerId"]
            identity = {"questionId": answer["questionId"], "answerId": answer_id}
            segments = answer["transcriptSegments"]
            pause_timing[answer_id] = "available" if len(segments) >= 2 else "unavailable"
            speech_end = None
            for segment in segments:
                start, end = segment["startMs"], segment["endMs"]
                if speech_end is not None and start - speech_end >= pause_threshold_ms:
                    findings.append({
                        **identity,
                        "startMs": speech_end,
                        "endMs": start,
                        "kind": "pause",
                        "reason": "Gap between timed speech segments reached the pause threshold.",
                    })
                speech_end = end if speech_end is None else max(speech_end, end)

                reason = _restart_reason(segment["text"])
                if reason:
                    findings.append({
                        **identity,
                        "startMs": start,
                        "endMs": end,
                        "kind": "possible_restart",
                        "reason": reason,
                    })

        summaries[session_id] = {
            "version": 1,
            "sessionId": session_id,
            "pauseTimingByAnswer": pause_timing,
            "findings": sorted(findings, key=lambda finding: finding["startMs"]),
        }
    return summaries


def analyze_session(
    data, *, window_ms=15000, threshold=0.25, min_windows=3, min_confidence=0.6,
    pause_threshold_ms=3000,
):
    """Return JSON-ready dashboard summaries keyed by session ID."""
    sessions = prepare_sessions(data)
    summaries = _analyze_pace(
        sessions, window_ms, threshold, min_windows, min_confidence, detailed=True
    )
    moments = _analyze_answer_moments(sessions, pause_threshold_ms)
    for session_id, summary in summaries.items():
        moment_summary = moments[session_id]
        pause_timing = moment_summary["pauseTimingByAnswer"]
        measured_answers = {window["answerId"] for window in summary["paceMeasurements"]}
        answers = []
        for answer in sessions[session_id]:
            answer_id = answer["answerId"]
            pace_available = summary["status"] == "ok" and answer_id in measured_answers
            answers.append({
                "questionId": answer["questionId"],
                "answerId": answer_id,
                "startMs": answer["startMs"],
                "endMs": answer["endMs"],
                "answerLengthMs": answer["endMs"] - answer["startMs"],
                "paceStatus": "ok" if pace_available else "not enough data",
                "pauseStatus": "ok" if pause_timing[answer_id] == "available" else "not enough data",
                "restartStatus": "ok" if answer["transcriptSegments"] else "not enough data",
            })
        checks = {
            answer[field]
            for answer in answers
            for field in ("paceStatus", "pauseStatus", "restartStatus")
        }
        analysis_status = "not enough data"
        if "ok" in checks:
            analysis_status = "ok" if len(checks) == 1 else "partial"
        findings = sorted(
            summary["findings"] + moment_summary["findings"],
            key=lambda finding: finding["startMs"],
        )
        for finding in findings:
            pattern = finding["kind"]
            if pattern == "pace":
                pattern = "faster" if finding["relativeChange"] > 0 else "slower"
            finding["message"], finding["suggestion"] = _REFLECTION_COPY[pattern]
        summary.update(
            analysisStatus=analysis_status,
            answers=answers,
            pauseTimingByAnswer=pause_timing,
            findings=findings,
        )
    return summaries
