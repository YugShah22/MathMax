/**
 * Categorize student papers into mutually exclusive tabs:
 * - Forthcoming: unsubmitted with deadline > now
 * - Past due:    unsubmitted with deadline <= now
 * - No deadline: unsubmitted with deadline == null/empty
 * - Submitted:   submitted (regardless of deadline or grading status)
 */
export function categorizePapers(papers = [], filterSubject = null, now = new Date()) {
  const visiblePapers = filterSubject
    ? papers.filter(p => p.subjectId === filterSubject.subjectId)
    : papers;

  const nowMs = now instanceof Date ? now.getTime() : new Date(now).getTime();

  const forthcoming = [];
  const pastDue = [];
  const noDeadline = [];
  const submitted = [];

  for (const p of visiblePapers) {
    if (p.submitted) {
      submitted.push(p);
      continue;
    }
    if (!p.deadline) {
      noDeadline.push(p);
      continue;
    }
    const dlMs = new Date(p.deadline).getTime();
    if (dlMs > nowMs) {
      forthcoming.push(p);
    } else {
      pastDue.push(p);
    }
  }

  return { visiblePapers, forthcoming, pastDue, noDeadline, submitted };
}

