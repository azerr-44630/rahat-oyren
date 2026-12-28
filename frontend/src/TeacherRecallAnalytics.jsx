import React, { useEffect, useState } from 'react';
import { apiRequest } from './api';

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString();
}

export default function TeacherRecallAnalytics() {
  const [classes, setClasses] = useState([]);
  const [classId, setClassId] = useState('');
  const [analytics, setAnalytics] = useState(null);
  const [loadingClasses, setLoadingClasses] = useState(true);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);
  const [error, setError] = useState('');
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    apiRequest('/api/v1/classes')
      .then((result) => {
        if (cancelled) return;
        const available = Array.isArray(result) ? result : [];
        setClasses(available);
        setClassId((current) => (
          current && available.some((item) => item.id === current)
            ? current
            : available[0]?.id || ''
        ));
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Siniflar yüklənmədi.');
      })
      .finally(() => {
        if (!cancelled) setLoadingClasses(false);
      });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!classId) {
      setAnalytics(null);
      return undefined;
    }
    let cancelled = false;
    setLoadingAnalytics(true);
    setError('');
    apiRequest(`/api/v1/classes/${encodeURIComponent(classId)}/recall-analytics`)
      .then((result) => {
        if (!cancelled) setAnalytics(result);
      })
      .catch((err) => {
        if (!cancelled) {
          setAnalytics(null);
          setError(err.message || 'Təkrar analitikası yüklənmədi.');
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingAnalytics(false);
      });
    return () => { cancelled = true; };
  }, [classId, refreshKey]);

  return (
    <div className="stack">
      <section className="card stack">
        <div>
          <div className="section-heading">
            <div>
              <h2>Sinif üzrə təkrar analitikası</h2>
              <p className="muted">Yalnız seçilmiş sinfin son təkrar planları göstərilir. Şagirdlərin xam cavabları və cavab açarları göstərilmir.</p>
            </div>
            <button type="button" className="btn-secondary" onClick={() => setRefreshKey((value) => value + 1)} disabled={loadingAnalytics || !classId}>
              Yenilə
            </button>
          </div>
        </div>
        {loadingClasses ? (
          <p className="muted">Siniflər yüklənir…</p>
        ) : classes.length === 0 ? (
          <p className="muted">Sizə aid sinif tapılmadı.</p>
        ) : (
          <label className="field">
            <span>Sinif</span>
            <select value={classId} onChange={(event) => setClassId(event.target.value)}>
              {classes.map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
        )}
        {error && <div className="banner banner-error" role="alert">{error}</div>}
      </section>

      {loadingAnalytics && <p className="muted">Analitika yüklənir…</p>}
      {analytics && !loadingAnalytics && (
        <>
          <div className="recall-summary-grid">
            <div className="recall-summary"><span className="muted small">Şagirdlər</span><strong>{analytics.student_count}</strong></div>
            <div className="recall-summary"><span className="muted small">Vaxtı çatıb</span><strong>{analytics.due_count}</strong></div>
            <div className="recall-summary"><span className="muted small">Planlaşdırılıb</span><strong>{analytics.scheduled_count}</strong></div>
          </div>
          {analytics.students.map((student) => (
            <section className="card stack" key={student.student_id}>
              <div className="row-between">
                <h3>{student.student_name}</h3>
                <div className="recall-meta">
                  <span className="badge recall-status-due">Vaxtı çatıb: {student.due_count}</span>
                  <span className="badge recall-status-scheduled">Plan: {student.scheduled_count}</span>
                </div>
              </div>
              {student.items.length === 0 ? (
                <p className="muted small">Hələ təkrar planı yoxdur.</p>
              ) : (
                <ul className="list">
                  {student.items.map((item) => (
                    <li className="list-item" key={item.review_id}>
                      <div>
                        <strong>{item.prompt}</strong>
                        <div className="muted small">
                          {item.subject_code || 'Fənn göstərilməyib'} · {item.interval_days} gün · {item.evidence_result === 'correct' ? 'Son cavab düzgün' : 'Son cavab səhv'}
                        </div>
                        <div className="muted small">Təkrar: {formatDate(item.due_at)}</div>
                      </div>
                      <span className={item.status === 'due' ? 'badge recall-status-due' : 'badge recall-status-scheduled'}>
                        {item.status === 'due' ? 'Vaxtı çatıb' : 'Planlaşdırılıb'}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          ))}
        </>
      )}
    </div>
  );
}
