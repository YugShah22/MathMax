'use client';
import { useState } from 'react';
import { getAcademicFileUrl, updateMarks } from '@/app/lib/api';
import { scoreColor } from '@/app/lib/deadlineUtils';
import { PrimaryButton, GhostButton } from '@/app/components/ui/Button';
import styles from '@/app/components/shared/dashboard.module.css';

function statusDescription(status) {
  switch (status) {
    case 'submitted':
    case 'awaiting_processing':
      return 'Awaiting automated AI evaluation (OCR, mathematical verification, and rubric scoring).';
    case 'grading':
    case 'processing':
      return 'Automated evaluation pipeline is currently processing this answer sheet.';
    case 'ocr_review_required':
      return 'OCR disagreement detected — teacher review requested.';
    case 'review_required':
      return 'Low-confidence evaluation flagged for teacher review.';
    case 'failed':
      return 'Automated processing failed. You may inspect the sheet or apply a manual override.';
    case 'evaluated':
      return 'Automated evaluation completed.';
    case 'graded':
      return 'Evaluation finalized.';
    default:
      return status;
  }
}

/**
 * Submission monitoring & review view for teachers.
 * Displays automated evaluation status/outputs first; manual override is a
 * secondary action for flagged/exceptional cases rather than the default path.
 */
export default function SheetDetail({ paper, subject, sheet, onBack }) {
  const [marks, setMarks] = useState(() => sheet.qBreakdown || []);
  const [showOverride, setShowOverride] = useState(() => (sheet.qBreakdown || []).length > 0);
  const [evalSource, setEvalSource] = useState(sheet.evaluationSource || null);
  const validMarks = marks.length > 0 && marks.every(q =>
    q.got !== '' && Number(q.full) > 0 && Number(q.got) >= 0 && Number(q.got) <= Number(q.full)
  );
  const [saving, setSaving] = useState(false);
  const [saved, setSaved]   = useState(false);
  const [error, setError]   = useState('');

  const total   = marks.reduce((a, q) => a + Number(q.got), 0);
  const fullMks = marks.reduce((a, q) => a + Number(q.full), 0);
  const pct     = fullMks > 0 ? (total / fullMks) * 100 : 0;
  const col     = scoreColor(pct);

  const update = (index, field, value) => {
    setMarks(prev => prev.map((mark, i) => i === index ? { ...mark, [field]: value } : mark));
    setSaved(false);
  };

  const handleSave = async () => {
    setSaving(true);
    setError('');
    try {
      const res = await updateMarks(sheet.id, marks.map(q => ({ got: Number(q.got), full: Number(q.full) })));
      setEvalSource(res?.submission?.evaluationSource || 'teacher_override');
      setSaved(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={styles.fadeIn}>
      <div className={styles.pageHeader}>
        <div>
          <div className={styles.subjectBadge} style={{ background: subject.color + '1a', color: subject.color, borderColor: subject.color + '44' }}>{subject.name}</div>
          <h1 className={styles.pageTitle}>{sheet.studentName || sheet.student || 'Student'}</h1>
          <p className={styles.pageSubtitle}>{paper.title}</p>
        </div>
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: '2.8rem', fontWeight: 900, color: fullMks > 0 || sheet.score != null ? col : 'rgba(245,245,255,0.45)', lineHeight: 1 }}>
            {fullMks > 0 ? total : (sheet.score ?? 'Pending')}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'rgba(245,245,255,0.3)', marginTop: 2 }}>
            {fullMks > 0 ? `out of ${fullMks}` : sheet.score != null ? 'out of 100' : 'Awaiting AI evaluation'}
          </div>
        </div>
      </div>

      {/* Evaluation status & provenance */}
      <div className={styles.formCard} style={{ maxWidth: 620, marginBottom: 18 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'rgba(245,245,255,0.75)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Evaluation Status
          </span>
          {evalSource && (
            <span style={{
              fontSize: '0.72rem', fontWeight: 700, padding: '3px 10px', borderRadius: 999,
              background: evalSource === 'teacher_override' ? 'rgba(245,158,11,0.12)' : 'rgba(16,185,129,0.12)',
              color: evalSource === 'teacher_override' ? '#f59e0b' : '#10b981',
              border: `1px solid ${evalSource === 'teacher_override' ? 'rgba(245,158,11,0.3)' : 'rgba(16,185,129,0.3)'}`,
            }}>
              {evalSource === 'teacher_override' ? 'Teacher Override' : 'AI Evaluated'}
            </span>
          )}
        </div>
        <p style={{ fontSize: '0.84rem', color: 'rgba(245,245,255,0.65)', margin: '8px 0 0', lineHeight: 1.5 }}>
          {statusDescription(sheet.status)}
        </p>
        {sheet.confidenceScore != null && (
          <p style={{ fontSize: '0.78rem', color: 'rgba(245,245,255,0.5)', margin: '6px 0 0' }}>
            Confidence score: {Math.round(sheet.confidenceScore * 100)}%
          </p>
        )}
        {sheet.reviewFlags && sheet.reviewFlags.length > 0 && (
          <p style={{ fontSize: '0.78rem', color: '#f59e0b', margin: '6px 0 0' }}>
            Review flags: {sheet.reviewFlags.join(', ')}
          </p>
        )}
        {sheet.filePath && (
          <div style={{ marginTop: 12 }}>
            <a href={getAcademicFileUrl(sheet.filePath)} style={{ color: '#a78bfa', fontSize: '0.84rem' }}>
              Download answer sheet
            </a>
          </div>
        )}
      </div>

      {sheet.feedback && (
        <div style={{
          background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.07)',
          borderRadius: 10, padding: '14px 18px', marginBottom: 18, maxWidth: 620, fontSize: '0.82rem',
          color: 'rgba(245,245,255,0.5)', lineHeight: 1.6, fontStyle: 'italic',
        }}>
          &ldquo;{sheet.feedback}&rdquo;
        </div>
      )}

      {!showOverride ? (
        <div style={{ maxWidth: 620, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
          <GhostButton onClick={onBack}>Back to sheets</GhostButton>
          <GhostButton onClick={() => setShowOverride(true)}>Manual override (exceptional)</GhostButton>
        </div>
      ) : (
        <div className={styles.formCard} style={{ maxWidth: 620 }}>
          <p style={{ fontSize: '0.78rem', color: 'rgba(245,245,255,0.35)', margin: 0 }}>
            {evalSource === 'ai'
              ? 'Review AI-assigned marks below. Override any question mark only when necessary.'
              : 'Manual override mode — teacher-entered marks are recorded as a teacher override.'}
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {marks.map((q, i) => (
              <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <span style={{ fontFamily: "'JetBrains Mono',monospace", fontSize: '0.78rem', color: 'rgba(245,245,255,0.35)', width: 32 }}>Q{i + 1}</span>
                <div className={styles.scoreBarTrack} style={{ flex: 1, height: 6 }}>
                  <div className={styles.scoreBarFill} style={{ width: `${(q.full > 0 ? q.got / q.full : 0) * 100}%`, background: scoreColor((q.full > 0 ? q.got / q.full : 0) * 100) }} />
                </div>
                <input
                  type="number" min={0} max={q.full} value={q.got}
                  aria-label={`Question ${i + 1} awarded marks`} step="any"
                  onChange={e => update(i, 'got', e.target.value)}
                  style={{
                    width: 52, padding: '5px 8px', borderRadius: 7,
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    color: '#f5f5ff', fontSize: '0.85rem', fontFamily: "'JetBrains Mono',monospace",
                    textAlign: 'center', outline: 'none',
                  }}
                />
                <input type="number" min="0" step="any" value={q.full}
                  aria-label={`Question ${i + 1} maximum marks`}
                  onChange={e => update(i, 'full', e.target.value)}
                  className={styles.textInput} style={{ width: 84 }} />
                <GhostButton onClick={() => {
                  setMarks(prev => prev.filter((_, index) => index !== i));
                  setSaved(false);
                }}>Remove</GhostButton>
              </div>
            ))}
          </div>

          <div>
            <GhostButton onClick={() => {
              setMarks(prev => [...prev, { got: '', full: '' }]);
              setSaved(false);
            }}>Add question</GhostButton>
          </div>

          {error && <p style={{ color: '#ef4444', fontSize: '0.8rem', marginTop: 8 }}>{error}</p>}

          <div className={styles.formActions}>
            <GhostButton onClick={onBack}>Back to sheets</GhostButton>
            <PrimaryButton onClick={handleSave} disabled={saving || !validMarks}>
              {saving ? 'Saving…' : saved ? '✓ Override saved' : 'Save manual override'}
            </PrimaryButton>
          </div>
        </div>
      )}
    </div>
  );
}
