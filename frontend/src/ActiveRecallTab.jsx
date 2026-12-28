import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { apiRequest } from './api';

const RATING_LABELS = {
  again: 'Yenidən öyrənməliyəm',
  hard: 'Çətin oldu',
  good: 'Yaxşı xatırladım',
  easy: 'Asan idi',
};

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString();
}

function isDue(item) {
  const due = new Date(item.due_at).getTime();
  return Number.isFinite(due) && due <= Date.now();
}

function AnswerControl({ item, value, onChange }) {
  if (item.question_type === 'multiple_choice') {
    return (
      <select required value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Variant seç</option>
        {(item.options || []).map((option) => (
          <option key={option.id} value={option.id}>{option.id}. {option.text}</option>
        ))}
      </select>
    );
  }
  if (item.question_type === 'true_false') {
    return (
      <select required value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Cavab seç</option>
        <option value="true">Doğru</option>
        <option value="false">Səhv</option>
      </select>
    );
  }
  if (item.question_type === 'numeric') {
    return (
      <input
        required
        type="text"
        inputMode="decimal"
        maxLength={100}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Məs: 12 və ya 3,5"
      />
    );
  }
  return (
    <textarea
      required
      maxLength={2000}
      value={value}
      onChange={(event) => onChange(event.target.value)}
      placeholder="Cavabını yaz…"
    />
  );
}

export default function ActiveRecallTab() {
  const [items, setItems] = useState([]);
  const [answers, setAnswers] = useState({});
  const [ratings, setRatings] = useState({});
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const loadItems = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const result = await apiRequest('/api/v1/students/me/recall');
      setItems(Array.isArray(result) ? result : []);
    } catch (err) {
      setError(err.message || 'Təkrar planını yükləmək mümkün olmadı.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadItems();
  }, [loadItems]);

  const dueItems = useMemo(() => items.filter(isDue), [items]);
  const scheduledItems = useMemo(() => items.filter((item) => !isDue(item)), [items]);

  async function completeReview(item) {
    const answer = answers[item.id];
    if (answer === undefined || answer === null || String(answer).trim() === '') {
      setError('Əvvəlcə cavabını daxil et.');
      return;
    }
    setBusyId(item.id);
    setError('');
    setNotice('');
    try {
      const result = await apiRequest(
        `/api/v1/students/me/recall/${encodeURIComponent(item.id)}/complete`,
        {
          method: 'POST',
          body: {
            answer,
            rating: ratings[item.id] || 'good',
          },
        },
      );
      setNotice(
        result.evidence_result === 'correct'
          ? 'Düzgün cavab! Növbəti təkrar vaxtı planlaşdırıldı.'
          : 'Bu dəfə cavab düzgün olmadı. Sual yenidən qısa intervala salındı.',
      );
      setAnswers((current) => {
        const next = { ...current };
        delete next[item.id];
        return next;
      });
      await loadItems();
    } catch (err) {
      setError(err.message || 'Cavabı yoxlamaq mümkün olmadı.');
    } finally {
      setBusyId('');
    }
  }

  async function deleteHistory() {
    setDeleting(true);
    setError('');
    setNotice('');
    try {
      const result = await apiRequest('/api/v1/students/me/recall', { method: 'DELETE' });
      setItems([]);
      setAnswers({});
      setRatings({});
      setConfirmDelete(false);
      setNotice(`Təkrar tarixçəsindən ${result.deleted_count} qeyd silindi.`);
    } catch (err) {
      setError(err.message || 'Təkrar tarixçəsini silmək mümkün olmadı.');
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="stack">
      <section className="card stack">
        <div className="section-heading">
          <div>
            <h2>Yaddaşımı möhkəmləndir</h2>
            <p className="muted">Vaxtı çatmış sualları yenidən cavablandır. Sistem cavabını yoxlayıb növbəti təkrar vaxtını hesablayacaq.</p>
          </div>
          <button type="button" className="btn-secondary" onClick={loadItems} disabled={loading}>
            Yenilə
          </button>
        </div>
        <div className="recall-summary-grid">
          <div className="recall-summary"><span className="muted small">Vaxtı çatıb</span><strong>{dueItems.length}</strong></div>
          <div className="recall-summary"><span className="muted small">Sonrakı tarixlər</span><strong>{scheduledItems.length}</strong></div>
          <div className="recall-summary"><span className="muted small">Ümumi sual</span><strong>{items.length}</strong></div>
        </div>
        {notice && <div className="banner banner-info" role="status">{notice}</div>}
        {error && <div className="banner banner-error" role="alert">{error}</div>}
        {loading && <p className="muted">Təkrar planı yüklənir…</p>}
        {!loading && !error && dueItems.length === 0 && scheduledItems.length === 0 && (
          <p className="muted">Hələ təkrar planında sual yoxdur. Tapşırıq suallarını cavablandırdıqdan sonra burada görünəcəklər.</p>
        )}
      </section>

      {!loading && dueItems.map((item) => (
        <section className="card recall-card" key={item.id}>
          <div className="recall-meta">
            <span className="badge recall-status-due">Təkrar vaxtı çatıb</span>
            {item.subject_code && <span className="muted small">{item.subject_code}</span>}
            {item.topic_code && <span className="muted small">Mövzu: {item.topic_code}</span>}
          </div>
          <h3>{item.prompt}</h3>
          <p className="muted small">Son interval: {item.interval_days} gün · Son yoxlama: {formatDate(item.reviewed_at)}</p>
          <div className="recall-answer-form">
            <label className="field">
              <span>Cavabın</span>
              <AnswerControl
                item={item}
                value={answers[item.id] || ''}
                onChange={(value) => setAnswers((current) => ({ ...current, [item.id]: value }))}
              />
            </label>
            <label className="field">
              <span>Cavabdan sonra özünü necə hiss etdin?</span>
              <select
                value={ratings[item.id] || 'good'}
                onChange={(event) => setRatings((current) => ({ ...current, [item.id]: event.target.value }))}
              >
                {Object.entries(RATING_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className="btn-primary"
              disabled={busyId === item.id}
              onClick={() => completeReview(item)}
            >
              {busyId === item.id ? 'Yoxlanır…' : 'Cavabı yoxla'}
            </button>
          </div>
        </section>
      ))}

      {!loading && scheduledItems.length > 0 && (
        <section className="card stack">
          <h3>Sonrakı təkrarlar</h3>
          <ul className="list">
            {scheduledItems.map((item) => (
              <li className="list-item" key={item.id}>
                <div>
                  <strong>{item.prompt}</strong>
                  <div className="muted small">
                    {item.subject_code || 'Fənn göstərilməyib'} · {item.interval_days} gün interval
                  </div>
                  <div className="muted small">Təkrar vaxtı: {formatDate(item.due_at)}</div>
                </div>
                <span className="badge recall-status-scheduled">Planlaşdırılıb</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="card stack">
        <h3>Məxfilik və məlumatların idarəsi</h3>
        <p className="muted small">Təkrar qeydlərini istədiyin vaxt silə bilərsən. Texniki saxlama müddəti hazırda 365 gündür; bu, hüquqi təsdiq deyil.</p>
        {!confirmDelete ? (
          <button type="button" className="btn-danger" onClick={() => setConfirmDelete(true)} disabled={items.length === 0}>
            Təkrar tarixçəsini sil
          </button>
        ) : (
          <div className="stack">
            <p>Şəxsi təkrar planın və hadisə tarixçən silinəcək. Bu əməliyyat geri qaytarılmır.</p>
            <div className="inline-form">
              <button type="button" className="btn-danger" onClick={deleteHistory} disabled={deleting}>
                {deleting ? 'Silinir…' : 'Bəli, sil'}
              </button>
              <button type="button" className="btn-secondary" onClick={() => setConfirmDelete(false)} disabled={deleting}>
                Ləğv et
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
