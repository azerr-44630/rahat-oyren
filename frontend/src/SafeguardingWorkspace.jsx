import React, { useCallback, useEffect, useState } from 'react';
import { apiRequest } from './api';

const RISK_LABELS = {
  support: 'Dəstək ehtiyacı',
  serious: 'Ciddi narahatlıq',
  urgent: 'Təcili risk',
};

const CATEGORY_LABELS = {
  self_harm: 'Özünə zərər riski',
  self_harm_indirect: 'Dolayı özünə zərər siqnalı',
  abuse: 'Zorakılıq / istismar',
  bullying: 'Bullinq',
  acute_distress: 'Kəskin emosional sıxıntı',
};

const STATUS_LABELS = {
  pending: 'Yeni',
  acknowledged: 'Qəbul edilib',
  in_progress: 'İş gedir',
  escalated: 'Yuxarı yönləndirilib',
  closed: 'Bağlanıb',
  pending_assignment: 'Psixoloqa təyin edilməyib',
};

const RESOLUTION_LABELS = {
  support_provided: 'Dəstək göstərildi',
  referred_to_service: 'Xidmətə yönləndirildi',
  no_contact: 'Əlaqə qurulmadı',
  duplicate: 'Təkrar müraciət',
  false_positive: 'Siqnal təsdiqlənmədi',
  other: 'Digər',
};

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : date.toLocaleString();
}

function categoryLabel(value) {
  return CATEGORY_LABELS[value] || value;
}

export default function SafeguardingWorkspace({ organizationId, notify }) {
  const [mode, setMode] = useState('loading');
  const [cases, setCases] = useState([]);
  const [psychologists, setPsychologists] = useState([]);
  const [assignments, setAssignments] = useState({});
  const [resolutions, setResolutions] = useState({});
  const [caseStatus, setCaseStatus] = useState('pending');
  const [loading, setLoading] = useState(false);
  const [savingId, setSavingId] = useState('');

  const load = useCallback(async () => {
    if (!organizationId) {
      setMode('no-school');
      setCases([]);
      return;
    }
    setLoading(true);
    try {
      const params = new URLSearchParams({
        organization_id: organizationId,
        case_status: caseStatus,
      });
      const result = await apiRequest(`/api/v1/safeguarding/cases?${params.toString()}`);
      setCases(Array.isArray(result) ? result : []);
      setMode('psychologist');
      return;
    } catch (psychologistError) {
      if (psychologistError.status !== 403) {
        setMode('error');
        notify(psychologistError.message || 'Müraciətləri yükləmək mümkün olmadı.', 'error');
        return;
      }
    }
    try {
      const params = new URLSearchParams({ organization_id: organizationId });
      const result = await apiRequest(`/api/v1/safeguarding/dispatch-queue?${params.toString()}`);
      setCases(Array.isArray(result) ? result : []);
      setMode('director');
      const members = await apiRequest(`/api/v1/organizations/${encodeURIComponent(organizationId)}/members`);
      setPsychologists((members || []).filter((member) => member.role === 'psychologist' && member.is_active));
    } catch (error) {
      setMode(error.status === 403 ? 'no-access' : 'error');
      setCases([]);
      if (error.status !== 403) notify(error.message || 'Yönləndirmə növbəsini yükləmək mümkün olmadı.', 'error');
    } finally {
      setLoading(false);
    }
  }, [organizationId, caseStatus, notify]);

  useEffect(() => {
    load();
  }, [load]);

  async function assignCase(item) {
    const psychologistUserId = assignments[item.id];
    if (!psychologistUserId) {
      notify('Əvvəlcə məktəb psixoloqunu seç.', 'error');
      return;
    }
    setSavingId(item.id);
    try {
      await apiRequest(
        `/api/v1/safeguarding/dispatch-queue/${encodeURIComponent(item.id)}/assign?organization_id=${encodeURIComponent(organizationId)}`,
        { method: 'POST', body: { psychologist_user_id: psychologistUserId } },
      );
      notify('Müraciət seçilmiş psixoloqa təyin edildi. Şagird məlumatları yalnız həmin psixoloqa açılır.', 'ok');
      await load();
    } catch (error) {
      notify(error.message || 'Müraciəti təyin etmək mümkün olmadı.', 'error');
    } finally {
      setSavingId('');
    }
  }

  async function updateCase(item, nextStatus) {
    const resolutionCode = resolutions[item.id] || 'support_provided';
    setSavingId(item.id);
    try {
      await apiRequest(
        `/api/v1/safeguarding/cases/${encodeURIComponent(item.id)}?organization_id=${encodeURIComponent(organizationId)}`,
        {
          method: 'PATCH',
          body: {
            status: nextStatus,
            ...(nextStatus === 'closed' ? { resolution_code: resolutionCode } : {}),
          },
        },
      );
      notify('Müraciətin statusu yeniləndi.', 'ok');
      await load();
    } catch (error) {
      notify(error.message || 'Müraciətin statusunu yeniləmək mümkün olmadı.', 'error');
    } finally {
      setSavingId('');
    }
  }

  if (mode === 'loading' && loading) return <section className="card"><p className="muted">Psixoloq otağı yüklənir…</p></section>;
  if (mode === 'no-school') return <section className="card"><h3>Məktəb psixoloqu otağı</h3><p className="muted">Əvvəlcə məktəb seçilməlidir.</p></section>;
  if (mode === 'no-access') return <section className="card"><h3>Məktəb psixoloqu otağı</h3><p className="muted">Bu bölməyə giriş hüququnuz yoxdur. Şagirdlərin psixoloji məlumatları adi müəllimlərə və ümumi administratorlara açılmır.</p></section>;
  if (mode === 'error') return <section className="card"><h3>Məktəb psixoloqu otağı</h3><p className="muted">Məlumatı yükləmək mümkün olmadı. Yenidən cəhd edin.</p><button type="button" className="btn-secondary" onClick={load}>Yenidən yoxla</button></section>;

  return (
    <div className="stack">
      <section className="card">
        <div className="section-heading">
          <div>
            <h3>Məktəb psixoloqu otağı</h3>
            <p className="muted small">
              {mode === 'psychologist'
                ? 'Yalnız sizə təyin edilmiş müraciətlər və zəruri şagird məlumatları görünür. AI söhbət tarixçəsi bu bölməyə köçürülmür.'
                : 'Bu növbədə şagirdin kimliyi göstərilmir. Direktor və ya müavin müraciəti səlahiyyətli psixoloqa təyin edir.'}
            </p>
          </div>
          {mode === 'psychologist' && (
            <label className="field">
              <span>Vəziyyət</span>
              <select value={caseStatus} onChange={(event) => setCaseStatus(event.target.value)}>
                <option value="pending">Yeni</option>
                <option value="acknowledged">Qəbul edilib</option>
                <option value="in_progress">İş gedir</option>
                <option value="escalated">Yuxarı yönləndirilib</option>
                <option value="closed">Bağlanıb</option>
              </select>
            </label>
          )}
        </div>
        {loading && <p className="muted small">Yüklənir…</p>}
        {!loading && cases.length === 0 && (
          <p className="muted">Hazırda göstəriləcək müraciət yoxdur.</p>
        )}
      </section>

      {mode === 'director' && cases.map((item) => (
        <section className="card stack" key={item.id}>
          <div className="rahat-ai-review-meta">
            <span className="badge">{RISK_LABELS[item.risk_level] || item.risk_level}</span>
            <span className="muted small">Yaranma: {formatDate(item.created_at)}</span>
            <span className="muted small">{STATUS_LABELS[item.status]}</span>
          </div>
          <p>{(item.categories || []).map(categoryLabel).join(' · ')}</p>
          <label className="field">
            <span>Təyin ediləcək psixoloq</span>
            <select
              value={assignments[item.id] || ''}
              onChange={(event) => setAssignments((current) => ({ ...current, [item.id]: event.target.value }))}
            >
              <option value="">Psixoloq seçin</option>
              {psychologists.map((person) => (
                <option key={person.user_id} value={person.user_id}>{person.user_display_name}</option>
              ))}
            </select>
          </label>
          <button type="button" className="btn-primary" disabled={savingId === item.id || psychologists.length === 0} onClick={() => assignCase(item)}>
            {savingId === item.id ? 'Təyin edilir…' : 'Psixoloqa təyin et'}
          </button>
          {psychologists.length === 0 && <p className="muted small">Bu məktəbdə aktiv psixoloq rolu təyin edilməyib.</p>}
        </section>
      ))}

      {mode === 'psychologist' && cases.map((item) => (
        <section className="card stack" key={item.id}>
          <div className="rahat-ai-review-meta">
            <span className="badge">{RISK_LABELS[item.risk_level] || item.risk_level}</span>
            <span className="muted small">Təyinat: {formatDate(item.assigned_at)}</span>
            <span className="muted small">Müraciət: {formatDate(item.created_at)}</span>
            <span className="muted small">{STATUS_LABELS[item.status]}</span>
          </div>
          <div>
            <strong>Şagird</strong>
            <p>{item.learner_display_name}</p>
          </div>
          <div>
            <strong>AI-nin aşkarladığı siqnallar</strong>
            <p>{(item.categories || []).map(categoryLabel).join(' · ') || 'Kateqoriya göstərilməyib'}</p>
          </div>
          <p className="muted small">Bu qeyd klinik diaqnoz deyil. Şagirdin söhbəti, tam mesajları və AI yaddaşı burada saxlanılmır.</p>
          {item.status !== 'closed' && (
            <div className="stack">
              {item.status === 'pending' && <button type="button" className="btn-secondary" disabled={savingId === item.id} onClick={() => updateCase(item, 'acknowledged')}>Müraciəti qəbul et</button>}
              {['pending', 'acknowledged', 'escalated'].includes(item.status) && <button type="button" className="btn-secondary" disabled={savingId === item.id} onClick={() => updateCase(item, 'in_progress')}>İşə başla / davam et</button>}
              {item.status !== 'escalated' && <button type="button" className="btn-secondary" disabled={savingId === item.id} onClick={() => updateCase(item, 'escalated')}>Yuxarı yönləndir</button>}
              <label className="field">
                <span>Bağlanma nəticəsi</span>
                <select value={resolutions[item.id] || 'support_provided'} onChange={(event) => setResolutions((current) => ({ ...current, [item.id]: event.target.value }))}>
                  {Object.entries(RESOLUTION_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                </select>
              </label>
              <button type="button" className="btn-danger" disabled={savingId === item.id || !['acknowledged', 'in_progress', 'escalated'].includes(item.status)} onClick={() => updateCase(item, 'closed')}>Müraciəti bağla</button>
            </div>
          )}
          {item.status === 'closed' && <p className="muted small">Nəticə: {RESOLUTION_LABELS[item.resolution_code] || 'Qeyd edilməyib'} · Bağlanma: {formatDate(item.closed_at)}</p>}
        </section>
      ))}
    </div>
  );
}
