'use client';
import { useState, useEffect } from 'react';
import { getEnrollments, getReevaluations, getExaminationStats } from '@/app/lib/api';
import { PrimaryButton, SmOutlineButton } from '@/app/components/ui/Button';
import styles from '@/app/components/shared/dashboard.module.css';

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening';
}

function formatNow() {
  return new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' });
}

function StatCard({ label, value, sub, color, accent }) {
  return (
    <div style={{
      background: 'rgba(255,255,255,0.03)',
      border: '1px solid rgba(255,255,255,0.07)',
      borderTop: `2px solid ${accent || 'rgba(255,255,255,0.07)'}`,
      borderRadius: 14,
      padding: '18px 20px',
      flex: 1,
      minWidth: 160,
    }}>
      <div style={{
        fontSize: '0.72rem', fontWeight: 700, color: 'rgba(245,245,255,0.35)',
        textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 8,
      }}>
        {label}
      </div>
      <div style={{
        fontSize: '2rem', fontWeight: 900, lineHeight: 1,
        color: color || '#f5f5ff', fontFamily: "'JetBrains Mono',monospace",
      }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontSize: '0.73rem', color: 'rgba(245,245,255,0.35)', marginTop: 6 }}>
          {sub}
        </div>
      )}
    </div>
  );
}

export default function TeacherHome({
  subjects = [],
  onSelectSubject,
  onGoSubjects,
  onGoStudents,
  onGoReeval,
}) {
  const [enrollments, setEnrollments] = useState([]);
  const [reevals, setReevals] = useState([]);
  const [examStats, setExamStats] = useState({ total: 0, draft: 0, published: 0, archived: 0 });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [enrRes, reevRes, examRes] = await Promise.allSettled([
          getEnrollments(),
          getReevaluations(),
          getExaminationStats(),
        ]);
        if (!active) return;
        if (enrRes.status === 'fulfilled') setEnrollments(enrRes.value.enrollments || []);
        if (reevRes.status === 'fulfilled') setReevals(reevRes.value.reevaluations || []);
        if (examRes.status === 'fulfilled' && examRes.value) setExamStats(examRes.value);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, []);

  const totalPapers = subjects.reduce((sum, s) => sum + (s.paperCount ?? s.papers ?? 0), 0);
  const approvedStudents = enrollments.filter(e => e.status === 'approved').length;
  const pendingStudents = enrollments.filter(e => e.status === 'pending').length;
  const pendingReevals = reevals.filter(r => r.status === 'pending').length;

  return (
    <div className={styles.fadeIn} style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'rgba(245,245,255,0.35)', marginBottom: 4 }}>
            {formatNow()}
          </div>
          <h1 className={styles.pageTitle} style={{ margin: 0 }}>{greeting()}</h1>
          <p className={styles.pageSubtitle} style={{ marginTop: 4 }}>
            Overview of your subjects, question papers, students, and AI evaluation workflow
          </p>
        </div>
        <PrimaryButton onClick={onGoSubjects}>
          Manage Subjects & Papers
        </PrimaryButton>
      </div>

      {/* Stat Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 14 }}>
        <StatCard
          label="Subjects"
          value={subjects.length}
          sub="Active courses"
          color="#a78bfa"
          accent="#7c3aed"
        />
        <StatCard
          label="Question Papers"
          value={totalPapers}
          sub={`${examStats.total || 0} exam rubric${(examStats.total || 0) === 1 ? '' : 's'} configured`}
          color="#38bdf8"
          accent="#0ea5e9"
        />
        <StatCard
          label="Enrolled Students"
          value={loading ? '…' : approvedStudents}
          sub={loading ? 'Loading…' : `${pendingStudents} pending request${pendingStudents === 1 ? '' : 's'}`}
          color="#34d399"
          accent="#10b981"
        />
        <StatCard
          label="Re-evaluations"
          value={loading ? '…' : pendingReevals}
          sub={loading ? 'Loading…' : `${reevals.length} total request${reevals.length === 1 ? '' : 's'}`}
          color="#fbbf24"
          accent="#f59e0b"
        />
      </div>

      {/* Main Two-Column Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 18 }}>
        {/* Subjects & Papers Quick Access */}
        <div style={{
          background: 'rgba(255,255,255,0.025)',
          border: '1px solid rgba(255,255,255,0.07)',
          borderRadius: 16,
          padding: 20,
          display: 'flex',
          flexDirection: 'column',
          gap: 14,
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div style={{ fontSize: '0.95rem', fontWeight: 700, color: '#f8fafc' }}>Your Subjects</div>
              <div style={{ fontSize: '0.76rem', color: 'rgba(245,245,255,0.38)' }}>
                Select a subject to upload papers or manage rubrics
              </div>
            </div>
            <SmOutlineButton onClick={onGoSubjects}>View all</SmOutlineButton>
          </div>

          {subjects.length === 0 ? (
            <div style={{
              padding: '28px 16px', textAlign: 'center',
              border: '1px dashed rgba(255,255,255,0.1)', borderRadius: 12,
              color: 'rgba(245,245,255,0.4)', fontSize: '0.84rem',
            }}>
              No subjects yet. Create your first subject, then add question papers inside it.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {subjects.slice(0, 5).map(s => {
                const paperCount = s.paperCount ?? s.papers ?? 0;
                const enrolledCount = s.enrolledCount ?? s.enrolled ?? 0;
                return (
                  <div
                    key={s.id || s._id}
                    onClick={() => onSelectSubject?.(s)}
                    style={{
                      display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12,
                      padding: '12px 14px', borderRadius: 11, cursor: 'pointer',
                      background: 'rgba(255,255,255,0.03)',
                      border: '1px solid rgba(255,255,255,0.06)',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      <div style={{
                        width: 34, height: 34, borderRadius: 9,
                        background: (s.color || '#7c3aed') + '22',
                        color: s.color || '#a78bfa',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        fontWeight: 800, fontSize: '0.95rem',
                      }}>
                        {s.name?.[0] || 'S'}
                      </div>
                      <div>
                        <div style={{ fontSize: '0.88rem', fontWeight: 700, color: '#f5f5ff' }}>{s.name}</div>
                        <div style={{ fontSize: '0.73rem', color: 'rgba(245,245,255,0.4)' }}>
                          {paperCount} paper{paperCount !== 1 ? 's' : ''} · {enrolledCount} student{enrolledCount !== 1 ? 's' : ''}
                          {s.joinCode ? ` · Code: ${s.joinCode}` : ''}
                        </div>
                      </div>
                    </div>
                    <span style={{ fontSize: '0.75rem', color: '#a78bfa', fontWeight: 600 }}>Open →</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Pending Actions & Workflow */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div style={{
            background: 'rgba(255,255,255,0.025)',
            border: '1px solid rgba(255,255,255,0.07)',
            borderRadius: 16,
            padding: 20,
            display: 'flex',
            flexDirection: 'column',
            gap: 12,
          }}>
            <div style={{ fontSize: '0.95rem', fontWeight: 700, color: '#f8fafc' }}>Pending Actions</div>

            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '12px 14px', borderRadius: 11,
              background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)',
            }}>
              <div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f5f5ff' }}>Student Join Requests</div>
                <div style={{ fontSize: '0.74rem', color: 'rgba(245,245,255,0.4)' }}>
                  {pendingStudents > 0 ? `${pendingStudents} awaiting approval` : 'All caught up'}
                </div>
              </div>
              <SmOutlineButton onClick={onGoStudents}>Review</SmOutlineButton>
            </div>

            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '12px 14px', borderRadius: 11,
              background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)',
            }}>
              <div>
                <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f5f5ff' }}>Re-evaluation Queue</div>
                <div style={{ fontSize: '0.74rem', color: 'rgba(245,245,255,0.4)' }}>
                  {pendingReevals > 0 ? `${pendingReevals} pending review` : 'No pending requests'}
                </div>
              </div>
              <SmOutlineButton onClick={onGoReeval}>Open Queue</SmOutlineButton>
            </div>
          </div>

          <div style={{
            background: 'rgba(124,58,237,0.06)',
            border: '1px solid rgba(124,58,237,0.18)',
            borderRadius: 16,
            padding: 20,
          }}>
            <div style={{ fontSize: '0.9rem', fontWeight: 700, color: '#e2e8f0', marginBottom: 10 }}>
              Evaluation Workflow
            </div>
            <ol style={{
              margin: 0, paddingLeft: 18, display: 'flex', flexDirection: 'column', gap: 6,
              fontSize: '0.78rem', color: 'rgba(245,245,255,0.62)', lineHeight: 1.45,
            }}>
              <li>Create a <strong style={{ color: '#f5f5ff' }}>Subject</strong> and share the join code with students.</li>
              <li>Upload a <strong style={{ color: '#f5f5ff' }}>Question Paper</strong>, solution key, and step-wise rubrics inside that subject.</li>
              <li>Students upload handwritten answer sheets, which await automated OCR &amp; SymPy evaluation.</li>
              <li>Review flagged submissions, adjust marks if needed, and resolve re-evaluation requests.</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
}
