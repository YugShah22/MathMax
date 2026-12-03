import test from 'node:test';
import assert from 'node:assert/strict';
import { categorizePapers } from './paperCategories.js';

const NOW = new Date('2026-06-01T12:00:00.000Z');

test('categorizePapers places null, future, past, and submitted/graded papers into mutually exclusive tabs', () => {
  const papers = [
    { id: 'p-null', subjectId: 's1', title: 'Open Practice', deadline: null, submitted: false },
    { id: 'p-future', subjectId: 's1', title: 'Final Exam', deadline: '2026-06-10T12:00:00.000Z', submitted: false },
    { id: 'p-past', subjectId: 's1', title: 'Old Quiz', deadline: '2026-05-20T12:00:00.000Z', submitted: false },
    { id: 'p-sub-null', subjectId: 's1', title: 'Submitted Open', deadline: null, submitted: true, submissionStatus: 'submitted', score: null },
    { id: 'p-graded', subjectId: 's1', title: 'Graded Midterm', deadline: '2026-06-05T12:00:00.000Z', submitted: true, submissionStatus: 'graded', score: 91 },
  ];

  const { visiblePapers, forthcoming, pastDue, noDeadline, submitted } = categorizePapers(papers, null, NOW);

  assert.equal(visiblePapers.length, 5);
  assert.deepEqual(noDeadline.map(p => p.id), ['p-null']);
  assert.deepEqual(forthcoming.map(p => p.id), ['p-future']);
  assert.deepEqual(pastDue.map(p => p.id), ['p-past']);
  assert.deepEqual(submitted.map(p => p.id), ['p-sub-null', 'p-graded']);

  // Verify submitted/graded states are preserved
  assert.equal(submitted[0].submissionStatus, 'submitted');
  assert.equal(submitted[1].submissionStatus, 'graded');
  assert.equal(submitted[1].score, 91);

  // Verify no paper appears in multiple categories
  const allIds = [...forthcoming, ...pastDue, ...noDeadline, ...submitted].map(p => p.id);
  assert.equal(allIds.length, 5);
  assert.equal(new Set(allIds).size, 5);
});

test('categorizePapers respects subject filter', () => {
  const papers = [
    { id: 'p1', subjectId: 's1', title: 'S1 Open', deadline: null, submitted: false },
    { id: 'p2', subjectId: 's2', title: 'S2 Open', deadline: null, submitted: false },
  ];

  const res = categorizePapers(papers, { subjectId: 's1' }, NOW);
  assert.equal(res.visiblePapers.length, 1);
  assert.deepEqual(res.noDeadline.map(p => p.id), ['p1']);
});

