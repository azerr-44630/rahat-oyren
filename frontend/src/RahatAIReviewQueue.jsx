import React, { useCallback, useEffect, useState } from 'react';
import { apiRequest } from './api';

const OUTCOME_LABELS = {
  confirmed: 'AI cavabı təsdiqləndi',
  refuted: 'AI cavabı təkzib edildi',
  needs_correction: 'Düzəliş tələb olunur',
};

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString();
}

export default function RahatAIReviewQueue({ organizationId, notify }) {
  const [cases, setCases] = useState([]);
  const [caseStatus, setCaseStatus] = useState('pending');
  const [loading, setLoading] = useState(false);
  const [outcomes, setOutcomes] = useState({});
  const [notes, setNotes] = useState({});
  const [resolvingId, setResolvingId] = useState('');

  const loadCases = useCallback(async () => {
    if (!organizationId) {
      setCases([]);
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams({
        organization_id: organizationId,
        case_status: caseStatus,
      });
      const result = await apiRequest(`/api/v1/ai/review-queue?${params.toString()}`);
      setCases(result);
    } catch (error) {
      setCases([]);
      notify(error.message || 'Müəllim yoxlamalarını yükləmək mümkün olmadı.', 'error');
    } finally {
      setLoading(false);
    }
  }, [organizationId, caseStatus, notify]);

  useEffect(() => {
    loadCases();
  }, [loadCases]);

  async function resolveCase(reviewCase) {
    const outcome = outcomes[reviewCase.id] || 'needs_correction';
    const resolutionNote = (notes[reviewCase.id] || '').trim();
    if (!resolutionNote) {
      notify('Yoxlamanı tamamlamaq üçün qısa əsaslandırma yaz.', 'error');
      return;
    }
    setResolvingId(reviewCase.id);
    try {
      await apiRequest(
        `/api/v1/ai/review-queue/${encodeURIComponent(reviewCase.id)}/resolve?organization_id=${encodeURIComponent(organizationId)}`,
        {
          method: 'POST',
          body: { outcome, resolution_note: resolutionNote },
        },
      );
      notify('Müəllim yoxlaması qeydə alındı. Bu nəticə avtomatik təlim məlumatına çevrilmir.', 'success');
      await loadCases();
    } catch (error) {
      notify(error.message || 'Yoxlamanı tamamlamaq mümkün olmadı.', 'error');
    } finally {
      setResolvingId('');
    }
  }

  if (!organizationId) {
    return (
      <section className="card">
        <h3>Rahat AI — müəllim yoxlaması</h3>
        <p className="muted">Əvvəlcə təşkilat seç. Yoxlamalar yalnız seçilmiş məktəbə aid olacaq.</p>
      </section>
    );
  }

  return (
    <div className="stack">
      <section className="card">
        <div className="section-heading">
          <div>
            <h3>Rahat AI — müəllim yoxlaması</h3>
            <p className="muted small">Şagirdin açıq razılıqla paylaşdığı sual, əvvəlki dialoq konteksti və AI cavabı.</p>
          </div>
          <label className="field">
            <span>Vəziyyət</span>
            <select value={caseStatus} onChange={(event) => setCaseStatus(event.target.value)}>
              <option value="pending">Gözləyənlər</option>
              <option value="reviewed">Yoxlanılanlar</option>
            </select>
          </label>
        </div>
        {loading && <p className="muted small">Yoxlamalar yüklənir…</p>}
        {!loading && cases.length === 0 && (
          <p className="muted">Bu bölmədə göstəriləcək yoxlama yoxdur.</p>
        )}
      </section>

      {cases.map((reviewCase) => (
        <section className="card stack" key={reviewCase.id}>
          <div className="rahat-ai-review-meta">
            <span className="badge">{reviewCase.rating === 'incorrect' ? 'Səhv cavab' : 'Aydın deyil'}</span>
            <span className="muted small">Mövzu: {reviewCase.topic_id}</span>
            <span className="muted small">Razılıq: {formatDate(reviewCase.consent_at)}</span>
            <span className="muted small">Silinmə tarixi: {formatDate(reviewCase.expires_at)}</span>
          </div>

          {reviewCase.context_messages?.length > 0 && (
            <details className="rahat-ai-review-context">
              <summary>Əvvəlki dialoq konteksti ({reviewCase.context_messages.length} mesaj)</summary>
              {reviewCase.context_messages.map((message, index) => (
                <p key={index}>
                  <strong>{message.role === 'assistant' ? 'Rahat AI' : 'Şagird'}:</strong> {message.content}
                </p>
              ))}
            </details>
          )}

          <div>
            <strong>Şagirdin son sualı</strong>
            <p>{reviewCase.question_text}</p>
          </div>
          <div>
            <strong>Rahat AI cavabı</strong>
            <p>{reviewCase.answer_text}</p>
          </div>
          {reviewCase.learner_comment && (
            <div>
              <strong>Şagirdin qeydi</strong>
              <p>{reviewCase.learner_comment}</p>
            </div>
          )}

          {reviewCase.status === 'reviewed' ? (
            <div className="banner banner-info" role="status">
              <strong>{OUTCOME_LABELS[reviewCase.review_outcome] || 'Yoxlanılıb'}</strong>
              <p>{reviewCase.resolution_note}</p>
              <p className="muted small">Yoxlanma tarixi: {formatDate(reviewCase.updated_at)}</p>
            </div>
          ) : (
            <div className="rahat-ai-review-resolution">
              <label className="field">
                <span>Yoxlamanın nəticəsi</span>
                <select
                  value={outcomes[reviewCase.id] || 'needs_correction'}
                  onChange={(event) => setOutcomes((items) => ({ ...items, [reviewCase.id]: event.target.value }))}
                >
                  <option value="confirmed">AI cavabı təsdiqləndi</option>
                  <option value="refuted">AI cavabı səhvdir</option>
                  <option value="needs_correction">Düzəliş tələb olunur</option>
                </select>
              </label>
              <label className="field">
                <span>Müəllimin əsaslandırması</span>
                <textarea
                  rows={3}
                  maxLength={2000}
                  value={notes[reviewCase.id] || ''}
                  onChange={(event) => setNotes((items) => ({ ...items, [reviewCase.id]: event.target.value }))}
                  placeholder="Düzgün cavabı və ya düzəliş səbəbini yaz…"
                />
              </label>
              <button
                type="button"
                className="btn-primary"
                disabled={resolvingId === reviewCase.id}
                onClick={() => resolveCase(reviewCase)}
              >
                {resolvingId === reviewCase.id ? 'Yoxlanır…' : 'Yoxlamanı tamamla'}
              </button>
            </div>
          )}
        </section>
      ))}
    </div>
  );
}
