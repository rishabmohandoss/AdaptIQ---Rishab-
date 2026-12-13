const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const test = require('node:test');
const createSpeakingPace = require('../speaking-pace.js');

function segment(startMs, endMs, text, words = text.split(/\s+/u).length) {
  const extra = words - text.split(/\s+/u).length;
  const padding = Array.from({ length: extra }, (_, index) => `detail${index + 1}`);
  return { startMs, endMs, text: [text, ...padding].join(' '), confidence: 0.9 };
}

function answer(sessionId, questionId, answerId, startMs, endMs, transcriptSegments) {
  return { sessionId, questionId, answerId, startMs, endMs, transcriptSegments };
}

function browserSummary(answers) {
  let now = 0;
  const pace = createSpeakingPace({ now: () => now });
  pace.start(answers[0].sessionId, answers[0].questionId);
  for (const item of answers) {
    now = item.startMs;
    pace.next(item.questionId);
    for (const { startMs, endMs, text, confidence } of item.transcriptSegments) {
      now = startMs;
      pace.speechStart();
      now = endMs;
      pace.speechEnd();
      pace.finalResult(text, confidence);
    }
  }
  return pace.finish(answers.at(-1).endMs);
}

test('browser and Python agree on summaries from equivalent timed speech', () => {
  const cases = [
    [
      answer('mixed', 'q1', '1', 0, 45000, [
        segment(500, 4000, 'I helped with the release.', 10),
        segment(7600, 14000, 'I worked on the— I worked on the release.', 15),
        segment(15500, 29000, 'I explained how we deployed it.', 40),
        segment(30500, 44000, 'I reviewed the rollout with everyone.', 15),
      ]),
      answer('mixed', 'q2', '2', 45000, 50000, []),
    ],
    [
      answer('cue-and-repetition', 'q1', '1', 0, 14000, [
        segment(500, 1500, 'Let me start again was the phrase I practiced.'),
        segment(1800, 2400, 'I was very very happy.'),
        segment(2600, 4600, 'I led the I led the first test.'),
        segment(5000, 7000, 'Sorry, let me start again.'),
        segment(7500, 8500, 'I led the first test. I led the first test.'),
      ]),
    ],
    [answer('missing', 'q1', '1', 0, 5000, [])],
  ];
  const script = [
    'import json, sys',
    'from backend.sentiment_tracker import analyze_session',
    'print(json.dumps(analyze_session(json.load(sys.stdin)), allow_nan=False))',
  ].join('\n');
  const python = JSON.parse(execFileSync('python', ['-B', '-X', 'utf8', '-c', script], {
    cwd: path.join(__dirname, '..'),
    input: JSON.stringify(cases.flat()),
    encoding: 'utf8',
  }));
  for (const sample of cases) {
    const browser = browserSummary(sample);
    assert.deepEqual(browser, python[browser.sessionId], browser.sessionId);
  }
  assert.deepEqual(python.mixed.findings.map(item => item.kind), ['pause', 'possible_restart', 'pace', 'pace']);
  assert.deepEqual(python['cue-and-repetition'].findings.map(item => item.startMs), [2600, 5000]);
  assert.equal(python.missing.analysisStatus, 'not enough data');
});
