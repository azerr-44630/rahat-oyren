import React, { useEffect, useRef, useState } from 'react';
import { apiRequest } from './api';

const TOPIC_STATUS_LABELS = {
  not_started: 'Başlanmayıb',
  introduced: 'Mövzu ilə tanışlıq',
  practicing: 'Məşq edilir',
  developing: 'Bilik inkişaf edir',
  mastered: 'Mənimsənilib',
};

const REVIEW_OUTCOME_LABELS = {
  confirmed: 'Müəllim cavabı təsdiqlədi',
  refuted: 'Müəllim cavabı səhv saydı',
  needs_correction: 'Müəllim düzəliş tələb etdi',
};

const INITIAL_MESSAGE = {
  role: 'assistant',
  content: 'Salam! Mən Rahat AI-yam. 😊 Hansı mövzunu birlikdə öyrənək? Başa düşmədiyin yerdə başqa üsulla izah edəcəyəm. Tələsmirik.',
};

async function chatRequestFingerprint(topic, message, language, classId, saveConversation) {
  try {
    if (!window.crypto?.subtle?.digest) return null;
    const bytes = new TextEncoder().encode(JSON.stringify([topic, message, language, classId || null, Boolean(saveConversation)]));
    const digest = await window.crypto.subtle.digest('SHA-256', bytes);
    return Array.from(new Uint8Array(digest))
      .map((value) => value.toString(16).padStart(2, '0'))
      .join('');
  } catch {
    return null;
  }
}

function gradeLabel(grade) {
  const suffix = {
    1: '-ci', 2: '-ci', 3: '-cü', 4: '-cü', 5: '-ci', 6: '-cı',
    7: '-ci', 8: '-ci', 9: '-cu', 10: '-cu', 11: '-ci',
  }[grade] || '-ci';
  return `${grade}${suffix} sinif`;
}

export default function RahatAITab({ isAwaitingSchool = false, userId = '' }) {
  const [memory, setMemory] = useState(null);
  const [classes, setClasses] = useState([]);
  const [selectedClassId, setSelectedClassId] = useState('');
  const [answerLanguage, setAnswerLanguage] = useState('az');
  const [topicId, setTopicId] = useState('riyaziyyat');
  const [message, setMessage] = useState('');
  const [messages, setMessages] = useState([INITIAL_MESSAGE]);
  const [interestText, setInterestText] = useState('');
  const [humorPreference, setHumorPreference] = useState('unknown');
  const [savingPreferences, setSavingPreferences] = useState(false);
  const [sending, setSending] = useState(false);
  const [loadingSession, setLoadingSession] = useState(false);
  const [saveConversation, setSaveConversation] = useState(false);
  const [sessionId, setSessionId] = useState('');
  const [notice, setNotice] = useState('');
  const [feedbackDraft, setFeedbackDraft] = useState(null);
  const [shareWithTeacher, setShareWithTeacher] = useState(false);
  const [teacherReviewEnabled, setTeacherReviewEnabled] = useState(false);
  const [reviewOrganizations, setReviewOrganizations] = useState([]);
  const [reviewOrganizationId, setReviewOrganizationId] = useState('');
  const [reviewComment, setReviewComment] = useState('');
  const [submittingFeedback, setSubmittingFeedback] = useState(false);
  const pendingChatRequestRef = useRef(null);
  const sessionStorageKey = userId ? `rahat_ai_chat_session_${userId}` : '';
  const classStorageKey = userId ? `rahat_ai_class_${userId}` : '';
  const languageStorageKey = userId ? `rahat_ai_language_${userId}` : '';
  const conversationStarted = Boolean(sessionId || messages.some((item) => item.role === 'user'));

  async function loadMemory() {
    try {
      const data = await apiRequest('/api/v1/ai/me/memory');
      setMemory(data);
      setInterestText((data.learner_stated_interests || []).join(', '));
      setHumorPreference(data.humor_preference || 'unknown');
    } catch (error) {
      setNotice(error.message || 'Öyrənmə yaddaşı yüklənmədi.');
    }
  }

  useEffect(() => {
    let cancelled = false;
    apiRequest('/api/v1/classes')
      .then((items) => {
        if (cancelled) return;
        const availableClasses = Array.isArray(items) ? items : [];
        setClasses(availableClasses);
        const savedClassId = classStorageKey
          ? window.localStorage.getItem(classStorageKey) || ''
          : '';
        if (savedClassId && availableClasses.some((item) => item.id === savedClassId)) {
          setSelectedClassId(savedClassId);
        } else {
          setSelectedClassId('');
          if (classStorageKey) window.localStorage.removeItem(classStorageKey);
        }
      })
      .catch((error) => {
        if (!cancelled) setNotice(error.message || 'Sinif siyahısı yüklənmədi.');
      });
    const savedLanguage = languageStorageKey
      ? window.localStorage.getItem(languageStorageKey)
      : '';
    if (['az', 'ru', 'en'].includes(savedLanguage)) setAnswerLanguage(savedLanguage);
    return () => {
      cancelled = true;
    };
  }, [classStorageKey, languageStorageKey]);

  useEffect(() => {
    apiRequest('/api/v1/ai/teacher-review/availability')
      .then((result) => setTeacherReviewEnabled(result.enabled === true))
      .catch(() => setTeacherReviewEnabled(false));
  }, []);

  useEffect(() => {
    loadMemory();
    if (!sessionStorageKey) return undefined;

    const savedSessionId = window.localStorage.getItem(sessionStorageKey);
    if (!savedSessionId) return undefined;

    let cancelled = false;
    setLoadingSession(true);
    apiRequest(`/api/v1/ai/chat/sessions/${encodeURIComponent(savedSessionId)}`)
      .then((data) => {
        if (cancelled) return;
        setSessionId(data.session_id);
        setTopicId(data.topic_id);
        setMessages(data.messages.length ? data.messages : [INITIAL_MESSAGE]);
        setSaveConversation(true);
        setNotice('Əvvəlki söhbətin bərpa edildi. Tarixçə 30 gün fəaliyyətsizlikdən sonra silinir.');
      })
      .catch((error) => {
        if (error.status === 404) {
          window.localStorage.removeItem(sessionStorageKey);
        } else if (!cancelled) {
          setNotice(error.message || 'Əvvəlki söhbəti yükləmək mümkün olmadı.');
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingSession(false);
      });

    return () => {
      cancelled = true;
    };
  }, [sessionStorageKey]);

  async function savePreferences(event) {
    event.preventDefault();
    setSavingPreferences(true);
    setNotice('');
    try {
      const interests = interestText.split(',').map((value) => value.trim()).filter(Boolean).slice(0, 5);
      const data = await apiRequest('/api/v1/ai/me/memory', {
        method: 'PATCH',
        body: { learner_stated_interests: interests, humor_preference: humorPreference },
      });
      setMemory(data);
      setNotice('Öyrənmə seçimlərin yadda saxlanıldı.');
    } catch (error) {
      setNotice(error.message || 'Seçimləri yadda saxlamaq mümkün olmadı.');
    } finally {
      setSavingPreferences(false);
    }
  }

  async function recordSignal(signal) {
    try {
      await apiRequest('/api/v1/ai/me/signals', {
        method: 'POST',
        body: { topic_id: topicId.trim() || null, signal },
      });
      await loadMemory();
      return true;
    } catch (error) {
      setNotice(error.message || 'Seçim qeydə alınmadı.');
      return false;
    }
  }

  async function sendText(rawText) {
    const clean = rawText.trim();
    if (!clean || sending) return;
    const history = messages
      .filter((item) => item.role === 'user' || item.role === 'assistant')
      .slice(-8)
      .map(({ role, content }) => ({ role, content }));
    const nextMessages = [...messages, { role: 'user', content: clean }];
    setMessages(nextMessages);
    setMessage('');
    setSending(true);
    setNotice('');
    const cleanTopic = topicId.trim() || 'ümumi dərs';
    const fingerprint = await chatRequestFingerprint(cleanTopic, clean, answerLanguage, selectedClassId, saveConversation);
    const memoryFingerprint = fingerprint || JSON.stringify([cleanTopic, clean, answerLanguage, selectedClassId || null, Boolean(saveConversation)]);
    const pendingStorageKey = userId ? `rahat_ai_pending_chat_${userId}` : '';
    let storedPending = null;
    if (pendingStorageKey) {
      try {
        storedPending = JSON.parse(window.sessionStorage.getItem(pendingStorageKey) || 'null');
      } catch {
        storedPending = null;
      }
    }
    const pendingRequest = pendingChatRequestRef.current;
    const reusableKey = pendingRequest?.fingerprint === memoryFingerprint
      ? pendingRequest.key
      : (storedPending?.fingerprint && fingerprint
        && storedPending.fingerprint === fingerprint
        ? storedPending.key
        : null);
    const idempotencyKey = reusableKey
      || (window.crypto?.randomUUID?.()
        || `rahat-${Date.now()}-${Math.random().toString(36).slice(2)}`);
    pendingChatRequestRef.current = { fingerprint: memoryFingerprint, key: idempotencyKey };
    if (pendingStorageKey && fingerprint) {
      try {
        window.sessionStorage.setItem(
          pendingStorageKey,
          JSON.stringify({ fingerprint, key: idempotencyKey }),
        );
      } catch {
        // The in-memory key still protects retries in this mounted component.
      }
    }
    try {
      let activeSessionId = sessionId;
      if (saveConversation && !activeSessionId) {
        const created = await apiRequest('/api/v1/ai/chat/sessions', {
          method: 'POST',
          body: {
            topic_id: cleanTopic,
            confirm_persistent_storage: true,
          },
        });
        activeSessionId = created.session_id;
        setSessionId(activeSessionId);
        if (sessionStorageKey) {
          window.localStorage.setItem(sessionStorageKey, activeSessionId);
        }
      }

      const chatBody = {
        topic_id: cleanTopic,
        message: clean,
        recent_messages: history,
        subject_code: 'az-math',
        language: answerLanguage,
      };
      if (selectedClassId) chatBody.class_id = selectedClassId;
      if (saveConversation && activeSessionId) {
        chatBody.session_id = activeSessionId;
      }
      const data = await apiRequest('/api/v1/ai/chat', {
        method: 'POST',
        headers: { 'Idempotency-Key': idempotencyKey },
        body: chatBody,
      });
      pendingChatRequestRef.current = null;
      if (pendingStorageKey) { try { window.sessionStorage.removeItem(pendingStorageKey); } catch { /* storage may be unavailable */ } }
      setMessages([
        ...nextMessages,
        {
          role: 'assistant',
          content: data.answer,
          decisionMap: data.decision_map,
          requestId: data.request_id,
          route: data.route,
          question: clean,
          contextMessages: data.context_messages || history,
          sources: data.sources || [],
          gradeLevel: data.grade_level ?? null,
          subjectCode: data.subject_code || 'az-math',
          answerLanguage: data.language || answerLanguage,
        },
      ]);
    } catch (error) {
      // A 502 is returned only after the backend has refunded the reservation;
      // the next explicit send is a new attempt and must get a fresh key.
      if (error.status === 502 || error.status === 503) {
        pendingChatRequestRef.current = null;
        if (pendingStorageKey) window.sessionStorage.removeItem(pendingStorageKey);
      }
      if (error.status === 404 && sessionId) {
        if (sessionStorageKey) window.localStorage.removeItem(sessionStorageKey);
        setSessionId('');
      }
      setNotice(error.message || 'Rahat AI hazırda cavab verə bilmir.');
    } finally {
      setSending(false);
    }
  }

  function openFeedbackForm(item, rating) {
    setFeedbackDraft({ item, rating });
    setShareWithTeacher(false);
    setReviewOrganizationId('');
    setReviewComment('');
  }

  async function submitSimpleFeedback(item, rating) {
    setFeedbackDraft(null);
    setShareWithTeacher(false);
    setSubmittingFeedback(true);
    try {
      const result = await apiRequest('/api/v1/ai/chat/feedback', {
        method: 'POST',
        body: { request_id: item.requestId, rating },
      });
      setMessages((items) => items.map((messageItem) => (
        messageItem.requestId === item.requestId
          ? { ...messageItem, feedbackStatus: result.review_status }
          : messageItem
      )));
      setNotice('Rəyin qeydə alındı. Təşəkkür edirəm!');
    } catch (error) {
      setNotice(error.message || 'Rəyi göndərmək mümkün olmadı.');
    } finally {
      setSubmittingFeedback(false);
    }
  }

  async function handleTeacherShareChange(event) {
    const enabled = event.target.checked;
    setShareWithTeacher(enabled);
    if (!enabled) return;
    if (reviewOrganizations.length > 0) {
      if (!reviewOrganizationId) setReviewOrganizationId(reviewOrganizations[0].id);
      return;
    }

    try {
      const organizations = await apiRequest('/api/v1/organizations');
      setReviewOrganizations(organizations);
      if (organizations.length > 0) {
        setReviewOrganizationId(organizations[0].id);
      } else {
        setShareWithTeacher(false);
        setNotice('Müəllim yoxlaması üçün aktiv məktəb üzvlüyün tapılmadı.');
      }
    } catch (error) {
      setShareWithTeacher(false);
      setNotice(error.message || 'Məktəb üzvlüklərini yükləmək mümkün olmadı.');
    }
  }

  async function submitFeedbackDraft(event) {
    event.preventDefault();
    if (!feedbackDraft || submittingFeedback) return;
    const { item, rating } = feedbackDraft;
    if (shareWithTeacher && !reviewOrganizationId) {
      setNotice('Müəllim yoxlaması üçün məktəb seç.');
      return;
    }

    const body = { request_id: item.requestId, rating };
    if (shareWithTeacher) {
      body.share_with_teacher = true;
      body.organization_id = reviewOrganizationId;
      body.question_text = item.question;
      body.answer_text = item.content;
      body.context_messages = item.contextMessages || [];
      body.comment = reviewComment.trim() || null;
    }

    setSubmittingFeedback(true);
    try {
      const result = await apiRequest('/api/v1/ai/chat/feedback', {
        method: 'POST',
        body,
      });
      setMessages((items) => items.map((messageItem) => (
        messageItem.requestId === item.requestId
          ? {
            ...messageItem,
            feedbackStatus: result.review_status,
            reviewCaseId: result.review_case_id,
          }
          : messageItem
      )));
      setFeedbackDraft(null);
      setShareWithTeacher(false);
      setReviewComment('');
      setNotice(
        result.review_status === 'pending_review'
          ? 'Sual, cavab və əvvəlki dialoq konteksti seçdiyin məktəbin müəllim yoxlamasına göndərildi.'
          : 'Rəyin qeydə alındı. Təşəkkür edirəm!',
      );
    } catch (error) {
      setNotice(error.message || 'Rəyi göndərmək mümkün olmadı.');
    } finally {
      setSubmittingFeedback(false);
    }
  }

  async function refreshTeacherReview(item) {
    try {
      const result = await apiRequest(
        `/api/v1/ai/chat/feedback/${encodeURIComponent(item.requestId)}/review-case`,
      );
      setMessages((items) => items.map((messageItem) => (
        messageItem.requestId === item.requestId
          ? {
            ...messageItem,
            feedbackStatus: result.status,
            reviewOutcome: result.review_outcome,
            reviewResolutionNote: result.resolution_note,
            reviewCaseId: result.id,
          }
          : messageItem
      )));
      setNotice(
        result.status === 'reviewed'
          ? 'Müəllim yoxlamasının nəticəsi yeniləndi.'
          : 'Müəllim yoxlaması hələ gözləyir.',
      );
    } catch (error) {
      if (error.status === 404) {
        setMessages((items) => items.map((messageItem) => (
          messageItem.requestId === item.requestId
            ? { ...messageItem, feedbackStatus: 'recorded', reviewCaseId: null }
            : messageItem
        )));
      }
      setNotice(error.message || 'Yoxlama nəticəsini almaq mümkün olmadı.');
    }
  }

  async function revokeTeacherShare(item) {
    if (!item.reviewCaseId || submittingFeedback) return;
    setSubmittingFeedback(true);
    try {
      await apiRequest(
        `/api/v1/ai/chat/feedback/${encodeURIComponent(item.requestId)}/review-case`,
        { method: 'DELETE' },
      );
      setMessages((items) => items.map((messageItem) => (
        messageItem.requestId === item.requestId
          ? { ...messageItem, feedbackStatus: 'recorded', reviewCaseId: null }
          : messageItem
      )));
      setNotice('Gözləyən müəllim paylaşımını geri götürdün.');
    } catch (error) {
      setNotice(error.message || 'Paylaşmanı geri götürmək mümkün olmadı.');
    } finally {
      setSubmittingFeedback(false);
    }
  }

  async function handleQuickAction(signal, prompt) {
    const recorded = await recordSignal(signal);
    if (recorded && prompt) await sendText(prompt);
    if (recorded && !prompt && signal === 'learner_requested_break') {
      setMessages((items) => [...items, {
        role: 'assistant',
        content: 'Əlbəttə, qısa fasilə verə bilərsən. Hazır olanda qaldığımız yerdən davam edərik. 🌿',
      }]);
    }
    if (recorded && !prompt && signal === 'learner_self_reported_understood') {
      setMessages((items) => [...items, {
        role: 'assistant',
        content: 'Əla! Bunu özünün mövzunu anladığını bildirməyin kimi qeyd etdim. Növbəti uyğun məşqdə bu biliyi yenə yoxlayacağıq. 🌱',
      }]);
    }
  }

  async function deleteStoredSession() {
    const activeSessionId = sessionId || (
      sessionStorageKey ? window.localStorage.getItem(sessionStorageKey) : ''
    );
    if (activeSessionId) {
      try {
        await apiRequest(`/api/v1/ai/chat/sessions/${encodeURIComponent(activeSessionId)}`, {
          method: 'DELETE',
        });
      } catch (error) {
        if (error.status !== 404) throw error;
      }
    }
    if (sessionStorageKey) window.localStorage.removeItem(sessionStorageKey);
    setSessionId('');
  }

  async function startNewConversation() {
    if (sending) return;
    try {
      await deleteStoredSession();
    } catch (error) {
      setNotice(error.message || 'Əvvəlki söhbəti silmək mümkün olmadı.');
      return;
    }
    setMessages([INITIAL_MESSAGE]);
    setMessage('');
    pendingChatRequestRef.current = null;
    if (userId) { try { window.sessionStorage.removeItem(`rahat_ai_pending_chat_${userId}`); } catch { /* storage may be unavailable */ } }
    setNotice('Yeni söhbət başladı.');
  }

  function handleClassChange(event) {
    const nextClassId = event.target.value;
    setSelectedClassId(nextClassId);
    if (classStorageKey) {
      if (nextClassId) window.localStorage.setItem(classStorageKey, nextClassId);
      else window.localStorage.removeItem(classStorageKey);
    }
  }

  function handleAnswerLanguageChange(event) {
    const nextLanguage = event.target.value;
    if (!['az', 'ru', 'en'].includes(nextLanguage)) return;
    setAnswerLanguage(nextLanguage);
    if (languageStorageKey) window.localStorage.setItem(languageStorageKey, nextLanguage);
  }

  async function handleTopicChange(event) {
    const nextTopic = event.target.value;
    const hasStoredSession = Boolean(sessionId || (
      sessionStorageKey && window.localStorage.getItem(sessionStorageKey)
    ));
    if (hasStoredSession && nextTopic.trim() !== topicId.trim()) {
      try {
        await deleteStoredSession();
        setMessages([INITIAL_MESSAGE]);
      } catch (error) {
        setNotice(error.message || 'Mövzunu dəyişməzdən əvvəl əvvəlki söhbəti silmək mümkün olmadı.');
        return;
      }
    }
    setTopicId(nextTopic);
  }

  async function handleConversationStorageChange(event) {
    const enabled = event.target.checked;
    if (enabled) {
      setSaveConversation(true);
      setNotice('Yadda saxlama növbəti mesajdan başlayır; əvvəlki mesajlar köçürülmür. Tarixçə 30 gün fəaliyyətsizlikdən sonra silinir.');
      return;
    }
    try {
      await deleteStoredSession();
    } catch (error) {
      setNotice(error.message || 'Söhbət tarixçəsini silmək mümkün olmadı.');
      return;
    }
    setSaveConversation(false);
    setNotice('Söhbət tarixçəsinin saxlanması dayandırıldı.');
  }

  async function clearMemory() {
    setNotice('');
    try {
      await deleteStoredSession();
      setSaveConversation(false);
      await apiRequest('/api/v1/ai/me/memory', { method: 'DELETE' });
      setMemory(null);
      setInterestText('');
      setHumorPreference('unknown');
      setMessages([INITIAL_MESSAGE]);
      setNotice('Rahat AI-də saxlanılan öyrənmə yaddaşın silindi.');
    } catch (error) {
      setNotice(error.message || 'Yaddaşı silmək mümkün olmadı.');
    }
  }

  return (
    <div className="rahat-ai-layout">
      <section className="card rahat-ai-main">
        <div className="rahat-ai-heading">
          <div>
            <p className="eyebrow">RAHAT ÖYRƏN • AI MÜƏLLİM</p>
            <h2>Rahat AI 🌱</h2>
            <p className="muted">Səbirli izah, kiçik addımlar və sənin öyrənmə yolunu xatırlayan köməkçi.</p>
          </div>
          <div className="rahat-ai-heading-actions">
            <button type="button" className="btn-secondary" onClick={startNewConversation} disabled={sending || loadingSession}>Yeni söhbət</button>
            <span className="badge">Sınaq versiyası</span>
          </div>
        </div>

        {isAwaitingSchool && (
          <div className="banner banner-info" role="status">
            Hələ məktəbə qoşulmamısan. Bu, Rahat AI-dən istifadə etməyinə mane olmur — burada dərslərini öyrənməyə davam edə bilərsən. Məktəb səni təşkilata əlavə etdikdə üzvlüyün burada görünəcək.
          </div>
        )}

        <label className="field">
          <span>
            <input
              type="checkbox"
              checked={saveConversation}
              onChange={handleConversationStorageChange}
              disabled={sending || loadingSession}
            />{' '}
            Söhbət tarixçəsini yadda saxla
          </span>
          <small className="muted">
            Aktiv olduqda dialoq serverdə saxlanılır və 30 gün fəaliyyətsizlikdən sonra silinir.
            İstənilən vaxt “Yeni söhbət” düyməsi ilə silə bilərsən. Məktəbli hesabları üçün
            valideyn/qəyyum razılığı ayrıca təmin edilməlidir.
          </small>
        </label>

        <div className="rahat-ai-context-selectors">
          <label className="field">
            <span>Sinif</span>
            <select
              value={selectedClassId}
              onChange={handleClassChange}
              disabled={sending || loadingSession || conversationStarted}
            >
              <option value="">Sinif seçilməyib — ümumi izah</option>
              {classes.map((classItem) => (
                <option key={classItem.id} value={classItem.id}>
                  {classItem.name}{classItem.grade_level ? ` — ${gradeLabel(classItem.grade_level)}` : ' — sinif səviyyəsi təsdiqlənməyib'}
                </option>
              ))}
            </select>
            <small className="muted">
              Sinif yalnız aktiv məktəb/sinif üzvlüyündən yoxlanılır. Sinif seçilməsə, cavab ümumi izah olacaq.
              Söhbət başlayandan sonra sinfi dəyişmək üçün yeni söhbət aç.
            </small>
          </label>
          <label className="field">
            <span>Cavab dili</span>
            <select
              value={answerLanguage}
              onChange={handleAnswerLanguageChange}
              disabled={sending || loadingSession || conversationStarted}
            >
              <option value="az">Azərbaycan dili</option>
              <option value="ru">Русский</option>
              <option value="en">English</option>
            </select>
            <small className="muted">Bir söhbətdə dil sabit qalır. Dili dəyişmək üçün yeni söhbət aç.</small>
          </label>
        </div>

        <label className="field">
          <span>Bu gün hansı mövzunu öyrənirik?</span>
          <input value={topicId} onChange={handleTopicChange} maxLength={120} placeholder="Məsələn: vurma cədvəli" disabled={sending || loadingSession} />
        </label>

        {loadingSession && <p className="muted small">Əvvəlki söhbət yüklənir…</p>}

        <div className="rahat-ai-chat" aria-live="polite">
          {messages.map((item, index) => (
            <div key={index} className={'rahat-ai-message ' + (item.role === 'user' ? 'learner' : 'tutor')}>
              <span className="rahat-ai-message-label">{item.role === 'user' ? 'Sən' : 'Rahat AI'}</span>
              <p>{item.content}</p>
              {item.role === 'assistant' && item.requestId && item.route !== 'blocked' && (
                <div className="rahat-ai-source-status">
                  {item.sources && item.sources.length > 0 ? (
                    <>
                      <span className="badge">Yoxlanmış tədris mənbəsi</span>
                      {item.sources.map((source) => (
                        <div key={source.record_id} className="rahat-ai-source-item">
                          <span className="muted small">
                            {source.grade_level ? `${gradeLabel(source.grade_level)}` : 'Sinif səviyyəsi göstərilməyib'}
                            {source.curriculum_standard_code ? ` · Standart ${source.curriculum_standard_code}` : ''}
                          </span>
                          {source.curriculum_source_reference && (
                            <a href={source.curriculum_source_reference} target="_blank" rel="noopener noreferrer">
                              Kurikulum mənbəsi
                            </a>
                          )}
                        </div>
                      ))}
                    </>
                  ) : (
                    <span className="badge">Ümumi izah · yoxlanmış yerli mənbə istifadə edilmədi</span>
                  )}
                </div>
              )}
              {item.decisionMap && (
                <details className="rahat-ai-decision">
                  <summary>Bu izahı niyə seçdim?</summary>
                  <p>{item.decisionMap.selected_action_label}</p>
                  <p className="muted small">Növbəti addım: {item.decisionMap.next_learning_step}</p>
                </details>
              )}
              {item.requestId && item.route !== 'blocked' && (
                <div className="rahat-ai-feedback">
                  {item.feedbackStatus ? (
                    <div className="muted small">
                      {item.feedbackStatus === 'pending_review' ? (
                        <>
                          Müəllim yoxlaması gözlənilir.
                          <button type="button" className="btn-ghost" onClick={() => refreshTeacherReview(item)}>Nəticəni yenilə</button>
                          {item.reviewCaseId && (
                            <button type="button" className="btn-ghost" onClick={() => revokeTeacherShare(item)} disabled={submittingFeedback}>Paylaşmanı geri götür</button>
                          )}
                        </>
                      ) : item.feedbackStatus === 'reviewed' ? (
                        <>
                          <strong>{REVIEW_OUTCOME_LABELS[item.reviewOutcome] || 'Müəllim yoxlamanı tamamladı'}</strong>
                          {item.reviewResolutionNote && <p>{item.reviewResolutionNote}</p>}
                          <button type="button" className="btn-ghost" onClick={() => refreshTeacherReview(item)}>Nəticəni yenilə</button>
                        </>
                      ) : 'Rəy qeydə alındı.'}
                    </div>
                  ) : (
                    <>
                      <p className="muted small">Bu cavab necə idi?</p>
                      <div className="rahat-ai-feedback-actions">
                        <button type="button" className="btn-secondary" disabled={submittingFeedback} onClick={() => submitSimpleFeedback(item, 'correct')}>Düzgündür</button>
                        <button type="button" className="btn-secondary" disabled={submittingFeedback} onClick={() => openFeedbackForm(item, 'incorrect')}>Səhvdir</button>
                        <button type="button" className="btn-secondary" disabled={submittingFeedback} onClick={() => openFeedbackForm(item, 'unclear')}>Aydın olmadı</button>
                      </div>
                      {feedbackDraft?.item.requestId === item.requestId && (
                        <form className="rahat-ai-feedback-form" onSubmit={submitFeedbackDraft}>
                          {teacherReviewEnabled ? (
                            <label className="field">
                              <span>
                                <input
                                  type="checkbox"
                                  checked={shareWithTeacher}
                                  onChange={handleTeacherShareChange}
                                  disabled={submittingFeedback}
                                />{' '}
                                Bu sualı, cavabı və əvvəlki dialoq kontekstini müəllimimlə paylaş
                              </span>
                              <small className="muted">
                                Paylaşım yalnız seçdiyin məktəbin müəllimlərinə görünür, 30 gün saxlanılır və AI təliminə daxil edilmir.
                                Şəxsi əlaqə məlumatlarını çıxar.
                              </small>
                            </label>
                          ) : (
                            <p className="muted small">
                              Müəllimlə paylaşım valideyn/qəyyum razılığı və məktəb qaydaları təsdiqlənənədək bağlıdır. Rəyin şəxsi qeydə alınacaq.
                            </p>
                          )}
                          {shareWithTeacher && (
                            <>
                              <label className="field">
                                <span>Məktəb</span>
                                <select value={reviewOrganizationId} onChange={(event) => setReviewOrganizationId(event.target.value)} required>
                                  {reviewOrganizations.map((organization) => (
                                    <option key={organization.id} value={organization.id}>{organization.name}</option>
                                  ))}
                                </select>
                              </label>
                              <label className="field">
                                <span>Müəllimə qeyd (istəyə bağlı)</span>
                                <textarea rows={2} maxLength={1000} value={reviewComment} onChange={(event) => setReviewComment(event.target.value)} placeholder="Nəyi yoxlamağı xahiş edirsən?" />
                              </label>
                            </>
                          )}
                          <div className="rahat-ai-feedback-actions">
                            <button type="submit" className="btn-primary" disabled={submittingFeedback || (shareWithTeacher && !reviewOrganizationId)}>{submittingFeedback ? 'Göndərilir…' : 'Rəyi göndər'}</button>
                            <button type="button" className="btn-ghost" disabled={submittingFeedback} onClick={() => setFeedbackDraft(null)}>Ləğv et</button>
                          </div>
                        </form>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          ))}
          {sending && <div className="rahat-ai-thinking">Rahat AI mövzunu izah etməyə hazırlaşır…</div>}
        </div>

        <form className="rahat-ai-compose" onSubmit={(event) => { event.preventDefault(); sendText(message); }}>
          <textarea rows={2} value={message} onChange={(event) => setMessage(event.target.value)} maxLength={3000} placeholder="Başa düşmədiyin sualı yaz…" disabled={sending} />
          <button type="submit" className="btn-primary" disabled={sending || !message.trim()}>
            {sending ? 'Göndərilir…' : 'Göndər'}
          </button>
        </form>

        <div className="rahat-ai-quick-actions">
          <button type="button" className="btn-secondary" disabled={sending} onClick={() => handleQuickAction('requested_simpler_example', 'Eyni mövzunu daha sadə, gündəlik həyatdan bir nümunə ilə izah et.')}>Daha sadə izah et</button>
          <button type="button" className="btn-secondary" disabled={sending} onClick={() => handleQuickAction('asked_for_reexplanation', 'Bu mövzunu əvvəlkindən fərqli üsulla izah et.')}>Başqa üsulla izah et</button>
          <button type="button" className="btn-secondary" onClick={() => handleQuickAction('learner_self_reported_understood', null)}>Bu hissəni anladım</button>
          <button type="button" className="btn-secondary" onClick={() => handleQuickAction('learner_requested_break', null)}>Fasilə ver</button>
        </div>

        {notice && <div className="banner banner-info" role="status">{notice}</div>}
      </section>

      <aside className="card rahat-ai-side stack">
        <div>
          <h3>Öyrənmə seçimlərim</h3>
          <p className="muted small">Yalnız özünün bildirdiyin maraq və yumor seçimləri saxlanılır. Psixoloji profil yaradılmır.</p>
        </div>
        <form className="stack" onSubmit={savePreferences}>
          <label className="field">
            <span>Maraqlandığın peşə və ya sahə (istəyə bağlı)</span>
            <input value={interestText} onChange={(event) => setInterestText(event.target.value)} maxLength={300} placeholder="Məsələn: memarlıq, hüquq, biologiya" />
          </label>
          <label className="field">
            <span>Dərs zamanı zarafat</span>
            <select value={humorPreference} onChange={(event) => setHumorPreference(event.target.value)}>
              <option value="unknown">Hələ seçim etməmişəm</option>
              <option value="welcome">Yüngül, dərsə uyğun zarafat olar</option>
              <option value="avoid">Zarafatsız izah et</option>
            </select>
          </label>
          <button className="btn-secondary" type="submit" disabled={savingPreferences}>{savingPreferences ? 'Saxlanılır…' : 'Seçimləri yadda saxla'}</button>
        </form>

        <div>
          <h3>Yadda saxlanılan mövzular</h3>
          {!memory || memory.topics.length === 0 ? (
            <p className="muted small">Hələ mövzu üzrə öyrənmə qeydi yoxdur. Öyrəndikcə bu bölmə yenilənəcək.</p>
          ) : (
            <ul className="rahat-ai-topic-list">
              {memory.topics.map((item) => (
                <li key={item.topic_id}>
                  <strong>{item.topic_id}</strong>
                  <span className="badge">{TOPIC_STATUS_LABELS[item.status] || 'Mərhələ qeydi'}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rahat-ai-memory-note">
          <strong>Yaddaşına nəzarət</strong>
          <p className="muted small">Öyrənmə yaddaşını və saxlanmasına razılıq verdiyin söhbət tarixçəsini istənilən vaxt silə bilərsən.</p>
          <button
            type="button"
            className="btn-danger"
            onClick={clearMemory}
            disabled={sending || savingPreferences || loadingSession}
          >
            Öyrənmə yaddaşını sil
          </button>
        </div>
      </aside>
    </div>
  );
}
