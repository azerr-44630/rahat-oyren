import React, { useCallback, useEffect, useState } from 'react';
import { apiRequest, clearToken, downloadFile, getToken } from './api';
import AuthView from './AuthView';
import RahatAITab from './RahatAITab';
import RahatAIReviewQueue from './RahatAIReviewQueue';
import SafeguardingWorkspace from './SafeguardingWorkspace';
import ActiveRecallTab from './ActiveRecallTab';
import TeacherRecallAnalytics from './TeacherRecallAnalytics';


const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function UserPicker({
  value,
  onChange,
  placeholder = 'Ad, e-poçt və ya UUID',
  organizationId,
  role,
  includeUnassigned = false,
}) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);

  useEffect(() => {
    if (!value) setQuery('');
  }, [value]);

  useEffect(() => {
    setResults([]);
    setQuery('');
    onChange('');
  }, [organizationId, role, includeUnassigned]);

  async function handleInput(val) {
    setQuery(val);
    const trimmed = val.trim();
    if (UUID_RE.test(trimmed)) {
      onChange(trimmed);
      setResults([]);
      return;
    }
    onChange('');
    if (trimmed.length < 2 || !organizationId || !role) {
      setResults([]);
      return;
    }
    try {
      const params = new URLSearchParams({
        q: trimmed,
        organization_id: organizationId,
        role,
      });
      if (includeUnassigned) params.set('include_unassigned', 'true');
      const list = await apiRequest(`/api/v1/users/lookup?${params.toString()}`);
      setResults(list);
    } catch {
      setResults([]);
    }
  }

  function selectUser(u) {
    onChange(u.id);
    setQuery(`${u.display_name} (${u.email})`);
    setResults([]);
  }

  return (
    <div className="picker-wrap">
      <input
        value={query}
        onChange={(e) => handleInput(e.target.value)}
        placeholder={placeholder}
      />
      {results.length > 0 && (
        <div className="picker-menu">
          {results.map((u) => (
            <button
              key={u.id}
              type="button"
              className="picker-item"
              onClick={() => selectUser(u)}
            >
              <strong>{u.display_name}</strong> <span className="muted small">{u.email}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function StatusBanner({ message, type = 'info', onClose }) {
  if (!message) return null;
  return (
    <div className={`banner banner-${type}`} role="status">
      <span>{message}</span>
      {onClose && (
        <button type="button" className="btn-ghost" onClick={onClose}>
          Bağla
        </button>
      )}
    </div>
  );
}

function OrganizationsTab({ user, orgs, activeOrgId, onSelectOrg, onRefreshOrgs, notify }) {
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [orgType, setOrgType] = useState('school');
  const [members, setMembers] = useState([]);
  const [memberUserId, setMemberUserId] = useState('');
  const [memberRole, setMemberRole] = useState('teacher');
  const [teacherInviteName, setTeacherInviteName] = useState('');
  const [teacherInviteEmail, setTeacherInviteEmail] = useState('');
  const [canManageMembers, setCanManageMembers] = useState(false);

  const loadMembers = useCallback(async () => {
    if (!activeOrgId) {
      setMembers([]);
      setCanManageMembers(false);
      return;
    }
    try {
      const list = await apiRequest(`/api/v1/organizations/${activeOrgId}/members`);
      setMembers(list);
      setCanManageMembers(true);
    } catch {
      setMembers([]);
      setCanManageMembers(false);
    }
  }, [activeOrgId]);

  useEffect(() => {
    loadMembers();
  }, [loadMembers]);

  async function handleCreateOrg(e) {
    e.preventDefault();
    try {
      const created = await apiRequest('/api/v1/organizations', {
        method: 'POST',
        body: { name, slug, organization_type: orgType },
      });
      setName('');
      setSlug('');
      notify('Təşkilat yaradıldı', 'ok');
      await onRefreshOrgs(created.id);
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleAddMember(e) {
    e.preventDefault();
    if (!activeOrgId) return;
    try {
      await apiRequest(`/api/v1/organizations/${activeOrgId}/members`, {
        method: 'POST',
        body: { user_id: memberUserId.trim(), role: memberRole },
      });
      setMemberUserId('');
      notify('Üzvlük əlavə edildi', 'ok');
      await loadMembers();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleInviteTeacher(e) {
    e.preventDefault();
    if (!activeOrgId) return;
    try {
      const result = await apiRequest(
        `/api/v1/organizations/${activeOrgId}/teacher-invitations`,
        {
          method: 'POST',
          body: {
            email: teacherInviteEmail.trim(),
            display_name: teacherInviteName.trim(),
          },
        },
      );
      setTeacherInviteName('');
      setTeacherInviteEmail('');
      notify(result.message || 'Müəllim dəvəti göndərildi', 'ok');
      await loadMembers();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleEndMembership(membershipId) {
    if (!activeOrgId) return;
    try {
      await apiRequest(`/api/v1/organizations/${activeOrgId}/members/${membershipId}`, {
        method: 'DELETE',
      });
      notify('Üzvlük bitirildi (tarixçə qorundu)', 'ok');
      await loadMembers();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  return (
    <div className="stack">
      <section className="card">
        <h3>Təşkilatlarım ({orgs.length})</h3>
        {orgs.length === 0 ? (
          <p className="muted">Hələ aktiv təşkilat üzvlüyünüz yoxdur.</p>
        ) : (
          <ul className="list">
            {orgs.map((o) => (
              <li key={o.id} className={o.id === activeOrgId ? 'list-item active-row' : 'list-item'}>
                <div>
                  <strong>{o.name}</strong> <span className="badge">{o.organization_type}</span>
                  <div className="muted small">slug: {o.slug}</div>
                </div>
                <button type="button" className="btn-secondary" onClick={() => onSelectOrg(o.id)}>
                  {o.id === activeOrgId ? 'Seçilib' : 'Seç'}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      {user.role === 'admin' && (
        <section className="card">
          <h3>Yeni Təşkilat Yarat (Admin)</h3>
          <form onSubmit={handleCreateOrg} className="stack">
            <label className="field">
              <span>Ad</span>
              <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Bakı 1 saylı Məktəb" />
            </label>
            <label className="field">
              <span>Slug</span>
              <input required value={slug} onChange={(e) => setSlug(e.target.value)} placeholder="baki-1" />
            </label>
            <label className="field">
              <span>Növ</span>
              <select value={orgType} onChange={(e) => setOrgType(e.target.value)}>
                <option value="school">Məktəb (school)</option>
                <option value="education_center">Təhsil Mərkəzi (education_center)</option>
              </select>
            </label>
            <button type="submit" className="btn-primary">Yarat</button>
          </form>
        </section>
      )}

      {activeOrgId && canManageMembers && (
        <section className="card">
          <h3>Təşkilat Üzvləri</h3>
          {(user.role === 'admin' || members.some((m) => m.user_id === user.id && m.role === 'director')) && (
            <form onSubmit={handleInviteTeacher} className="stack">
              <strong>Müəllim dəvət et</strong>
              <p className="muted small">Müəllimə təhlükəsiz dəvət linki göndəriləcək. O, link vasitəsilə öz şifrəsini təyin edəcək.</p>
              <input
                required
                type="text"
                value={teacherInviteName}
                onChange={(e) => setTeacherInviteName(e.target.value)}
                placeholder="Müəllimin adı və soyadı"
              />
              <input
                required
                type="email"
                value={teacherInviteEmail}
                onChange={(e) => setTeacherInviteEmail(e.target.value)}
                placeholder="Müəllimin e-poçtu"
              />
              <button type="submit" className="btn-primary">Dəvət göndər</button>
            </form>
          )}
          <form onSubmit={handleAddMember} className="inline-form">
            <UserPicker
              value={memberUserId}
              onChange={setMemberUserId}
              organizationId={activeOrgId}
              role={memberRole === 'student' ? 'student' : 'teacher'}
              includeUnassigned
              placeholder="Ad, e-poçt və ya UUID"
            />
            <select value={memberRole} onChange={(e) => setMemberRole(e.target.value)}>
              {user.role === 'admin' && <option value="director">director</option>}
              <option value="deputy">deputy</option>
              <option value="teacher">teacher</option>
              {(user.role === 'admin' || members.some((m) => m.user_id === user.id && m.role === 'director')) && (
                <option value="psychologist">psychologist</option>
              )}
              <option value="student">student</option>
            </select>
            <button type="submit" className="btn-primary">Əlavə et</button>
          </form>

          <ul className="list">
            {members.map((m) => (
              <li key={m.id} className="list-item">
                <div>
                  <span className="badge">{m.role}</span>{' '}
                  <strong>{m.user_display_name || m.user_id}</strong>
                  {m.user_email && <span className="muted small"> ({m.user_email})</span>}
                </div>
                <button
                  type="button"
                  className="btn-danger"
                  onClick={() => handleEndMembership(m.id)}
                >
                  Bitir
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function ClassesTab({ activeOrgId, notify, user }) {
  const [classes, setClasses] = useState([]);
  const [selectedClass, setSelectedClass] = useState(null);
  const [className, setClassName] = useState('');
  const [classGradeLevel, setClassGradeLevel] = useState('');
  const [selectedClassGrade, setSelectedClassGrade] = useState('');
  const [classDesc, setClassDesc] = useState('');
  const [teacherId, setTeacherId] = useState('');
  const [joinCode, setJoinCode] = useState('');
  const [joiningClass, setJoiningClass] = useState(false);

  const [memberUserId, setMemberUserId] = useState('');
  const [memberRole, setMemberRole] = useState('student');

  const [assignments, setAssignments] = useState([]);
  const [classAnalytics, setClassAnalytics] = useState(null);
  const [loadingClassAnalytics, setLoadingClassAnalytics] = useState(false);
  const [assignmentQuestions, setAssignmentQuestions] = useState([]);
  const [questionAttempts, setQuestionAttempts] = useState({});
  const [questionAnswers, setQuestionAnswers] = useState({});
  const [questionAnswerBusyId, setQuestionAnswerBusyId] = useState('');
  const [selectedQuestionIds, setSelectedQuestionIds] = useState([]);
  const [rightsLicenseMap, setRightsLicenseMap] = useState({});
  const [rightsSourceMap, setRightsSourceMap] = useState({});
  const [rightsStatusMap, setRightsStatusMap] = useState({});
  const [questionReviewBusyId, setQuestionReviewBusyId] = useState('');
  const [attachingQuestions, setAttachingQuestions] = useState(false);
  const [publishingAssignmentId, setPublishingAssignmentId] = useState('');
  const [asgTitle, setAsgTitle] = useState('');
  const [asgInstructions, setAsgInstructions] = useState('');
  const [asgDueAt, setAsgDueAt] = useState('');
  const [asgMaxScore, setAsgMaxScore] = useState('100');
  const [asgPublished, setAsgPublished] = useState(true);

  const [activeAsg, setActiveAsg] = useState(null);
  const [submissions, setSubmissions] = useState([]);
  const [mySubmission, setMySubmission] = useState(null);
  const [subContent, setSubContent] = useState('');
  const [gradeMap, setGradeMap] = useState({});
  const [exportingGradebook, setExportingGradebook] = useState(false);
  const [questionItems, setQuestionItems] = useState([]);
  const [questionGrade, setQuestionGrade] = useState('1');
  const [questionTopicCode, setQuestionTopicCode] = useState('');
  const [questionLearningOutcomeCode, setQuestionLearningOutcomeCode] = useState('');
  const [questionType, setQuestionType] = useState('multiple_choice');
  const [questionPrompt, setQuestionPrompt] = useState('');
  const [questionOptionsText, setQuestionOptionsText] = useState('');
  const [questionAnswerText, setQuestionAnswerText] = useState('');
  const [questionSourceReference, setQuestionSourceReference] = useState('');
  const [questionLicenseReference, setQuestionLicenseReference] = useState('');
  const [savingQuestion, setSavingQuestion] = useState(false);

  const loadClasses = useCallback(async () => {
    try {
      const list = await apiRequest('/api/v1/classes');
      const filtered = activeOrgId && user?.role !== 'student'
        ? list.filter((c) => c.organization_id === activeOrgId)
        : list;
      setClasses(filtered);
    } catch (err) {
      notify(err.message, 'error');
    }
  }, [activeOrgId, notify, user?.role]);

  useEffect(() => {
    loadClasses();
    setSelectedClass(null);
    setAssignments([]);
    setClassAnalytics(null);
    setActiveAsg(null);
    setAssignmentQuestions([]);
    setQuestionAttempts({});
    setQuestionAnswers({});
    setQuestionAnswerBusyId('');
    setSelectedQuestionIds([]);
  }, [loadClasses]);

  const loadQuestionItems = useCallback(async () => {
    if (!activeOrgId || !['teacher', 'admin'].includes(user?.role)) {
      setQuestionItems([]);
      return;
    }
    try {
      const items = await apiRequest(
        `/api/v1/question-bank/items?organization_id=${encodeURIComponent(activeOrgId)}`,
      );
      setQuestionItems(items);
    } catch (err) {
      notify(err.message, 'error');
    }
  }, [activeOrgId, notify, user?.role]);

  useEffect(() => {
    loadQuestionItems();
  }, [loadQuestionItems]);

  async function handleJoinClass(event) {
    event.preventDefault();
    const code = joinCode.trim();
    if (!code) return;
    setJoiningClass(true);
    try {
      const joined = await apiRequest('/api/v1/classes/join', {
        method: 'POST',
        body: { join_code: code },
      });
      setJoinCode('');
      notify(`“${joined.name}” sinfinə qoşuldunuz`, 'ok');
      await loadClasses();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setJoiningClass(false);
    }
  }

  async function loadAssignments(classObj) {
    setSelectedClass(classObj);
    setSelectedClassGrade(classObj.grade_level ? String(classObj.grade_level) : '');
    setActiveAsg(null);
    setSubmissions([]);
    setMySubmission(null);
    setClassAnalytics(null);
    setAssignmentQuestions([]);
    setQuestionAttempts({});
    setQuestionAnswers({});
    setQuestionAnswerBusyId('');
    setSelectedQuestionIds([]);
    try {
      const list = await apiRequest(`/api/v1/classes/${classObj.id}/assignments`);
      setAssignments(list);
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function openAssignment(asg) {
    setActiveAsg(asg);
    setSubmissions([]);
    setMySubmission(null);
    setAssignmentQuestions([]);
    setQuestionAttempts({});
    setQuestionAnswers({});
    setQuestionAnswerBusyId('');
    setSelectedQuestionIds([]);
    const questionList = await apiRequest(`/api/v1/assignments/${asg.id}/questions`).catch(() => []);
    const safeQuestionList = Array.isArray(questionList) ? questionList : [];
    setAssignmentQuestions(safeQuestionList);
    if (user?.role === 'student' && safeQuestionList.length > 0) {
      const attemptList = await apiRequest(`/api/v1/assignments/${asg.id}/attempts/me`).catch(() => []);
      const grouped = {};
      for (const attempt of Array.isArray(attemptList) ? attemptList : []) {
        grouped[attempt.snapshot_id] = [...(grouped[attempt.snapshot_id] || []), attempt];
      }
      setQuestionAttempts(grouped);
    }
    try {
      const list = await apiRequest(`/api/v1/assignments/${asg.id}/submissions`);
      setSubmissions(list);
    } catch {
      try {
        const mine = await apiRequest(`/api/v1/assignments/${asg.id}/submissions/me`);
        setMySubmission(mine);
      } catch {
        setMySubmission(null);
      }
    }
  }

  async function handleCreateClass(e) {
    e.preventDefault();
    if (!activeOrgId) {
      notify('Əvvəlcə aktiv təşkilat seçin', 'error');
      return;
    }
    try {
      await apiRequest('/api/v1/classes', {
        method: 'POST',
        body: {
          organization_id: activeOrgId,
          name: className,
          grade_level: classGradeLevel ? Number(classGradeLevel) : null,
          description: classDesc || null,
          teacher_id: teacherId.trim() ? teacherId.trim() : null,
        },
      });
      setClassName('');
      setClassGradeLevel('');
      setClassDesc('');
      setTeacherId('');
      notify('Sinif yaradıldı', 'ok');
      await loadClasses();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleUpdateClassGrade(e) {
    e.preventDefault();
    if (!selectedClass) return;
    try {
      const updated = await apiRequest(`/api/v1/classes/${selectedClass.id}`, {
        method: 'PATCH',
        body: { grade_level: selectedClassGrade ? Number(selectedClassGrade) : null },
      });
      setSelectedClass(updated);
      setClasses((items) => items.map((item) => (item.id === updated.id ? updated : item)));
      notify('Sinif səviyyəsi yeniləndi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleAddClassMember(e) {
    e.preventDefault();
    if (!selectedClass) return;
    try {
      await apiRequest(`/api/v1/classes/${selectedClass.id}/members`, {
        method: 'POST',
        body: { user_id: memberUserId.trim(), role: memberRole },
      });
      setMemberUserId('');
      notify('Sinif üzvü əlavə edildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleCreateAssignment(e) {
    e.preventDefault();
    if (!selectedClass) return;
    let createdAssignment = null;
    const questionIds = [...selectedQuestionIds];
    try {
      createdAssignment = await apiRequest(`/api/v1/classes/${selectedClass.id}/assignments`, {
        method: 'POST',
        body: {
          title: asgTitle,
          instructions: asgInstructions || null,
          max_score: asgMaxScore ? Number(asgMaxScore) : null,
          due_at: asgDueAt ? new Date(asgDueAt).toISOString() : null,
          // Question snapshots can only be attached before publication.
          is_published: questionIds.length > 0 ? false : asgPublished,
        },
      });
      if (questionIds.length > 0) {
        await apiRequest(`/api/v1/assignments/${createdAssignment.id}/questions`, {
          method: 'POST',
          body: { question_ids: questionIds },
        });
        if (asgPublished) {
          await apiRequest(`/api/v1/assignments/${createdAssignment.id}`, {
            method: 'PATCH',
            body: { is_published: true },
          });
        }
      }
      setAsgTitle('');
      setAsgInstructions('');
      setAsgDueAt('');
      setSelectedQuestionIds([]);
      notify(questionIds.length ? 'Tapşırıq yaradıldı və sual dəsti əlavə edildi' : 'Tapşırıq yaradıldı', 'ok');
      await loadAssignments(selectedClass);
    } catch (err) {
      notify(
        createdAssignment
          ? `Tapşırıq qaralama kimi yaradıldı. Sual əlavə etmə və ya dərc mərhələsi tamamlanmadı: ${err.message}`
          : err.message,
        'error',
      );
      if (createdAssignment) await loadAssignments(selectedClass);
    }
  }

  async function handleAttachQuestions() {
    if (!activeAsg || activeAsg.is_published || selectedQuestionIds.length === 0) return;
    setAttachingQuestions(true);
    try {
      const rows = await apiRequest(`/api/v1/assignments/${activeAsg.id}/questions`, {
        method: 'POST',
        body: { question_ids: selectedQuestionIds },
      });
      setAssignmentQuestions(rows);
      setSelectedQuestionIds([]);
      notify('Sual dəsti tapşırığa əlavə edildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setAttachingQuestions(false);
    }
  }

  async function handlePublishAssignment(assignment) {
    if (!assignment || assignment.is_published) return;
    setPublishingAssignmentId(assignment.id);
    try {
      const updated = await apiRequest(`/api/v1/assignments/${assignment.id}`, {
        method: 'PATCH',
        body: { is_published: true },
      });
      setAssignments((items) => items.map((item) => item.id === updated.id ? updated : item));
      if (activeAsg?.id === updated.id) setActiveAsg(updated);
      notify('Tapşırıq dərc edildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setPublishingAssignmentId('');
    }
  }

  async function handleSubmitAnswer(e) {
    e.preventDefault();
    if (!activeAsg) return;
    try {
      const sub = await apiRequest(`/api/v1/assignments/${activeAsg.id}/submissions`, {
        method: 'POST',
        body: { content: subContent, submit: true },
      });
      setMySubmission(sub);
      setSubContent('');
      notify('Cavab göndərildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleSubmitQuestionAnswer(question) {
    if (!activeAsg || !question) return;
    const answer = questionAnswers[question.id];
    if (answer === undefined || answer === null || String(answer).trim() === '') {
      notify('Cavabınızı daxil edin', 'error');
      return;
    }
    setQuestionAnswerBusyId(question.id);
    try {
      const result = await apiRequest(
        `/api/v1/assignments/${activeAsg.id}/questions/${question.id}/answer`,
        {
          method: 'POST',
          body: { answer },
        },
      );
      setQuestionAttempts((current) => ({
        ...current,
        [question.id]: [...(current[question.id] || []), result],
      }));
      setQuestionAnswers((current) => ({ ...current, [question.id]: '' }));
      if (result.result_status === 'correct') {
        notify('Düzgün cavab!', 'ok');
      } else if (result.result_status === 'manual_review') {
        notify('Bu cavab müəllim yoxlamasına göndərildi', 'info');
      } else {
        notify(`Cavab düzgün deyil. Qalan cəhd: ${result.attempts_remaining}`, 'info');
      }
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setQuestionAnswerBusyId('');
    }
  }

  async function handleExportGradebook(classObj) {
    if (!classObj) return;
    setExportingGradebook(true);
    try {
      await downloadFile(
        `/api/v1/classes/${classObj.id}/gradebook.csv`,
        `gradebook-${classObj.id}.csv`,
      );
      notify('Sinif nəticələri CSV faylına ixrac edildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setExportingGradebook(false);
    }
  }

  async function handleLoadClassAnalytics(classObj) {
    if (!classObj) return;
    setLoadingClassAnalytics(true);
    try {
      const report = await apiRequest(`/api/v1/classes/${classObj.id}/learning-analytics`);
      setClassAnalytics(report);
    } catch (err) {
      setClassAnalytics(null);
      notify(err.message, 'error');
    } finally {
      setLoadingClassAnalytics(false);
    }
  }

  async function handleCreateQuestion(event) {
    event.preventDefault();
    if (!activeOrgId) {
      notify('Əvvəlcə məktəb və ya təşkilat seçin', 'error');
      return;
    }

    let options = null;
    let answerKey;
    const answerText = questionAnswerText.trim();
    const sourceReference = questionSourceReference.trim();
    if (!sourceReference) {
      notify('Sualın mənbə və ya müəlliflik sübutunu daxil edin', 'error');
      return;
    }

    if (questionType === 'multiple_choice') {
      const lines = questionOptionsText.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
      options = lines.map((line) => {
        const separator = line.indexOf('|');
        if (separator < 1) return null;
        return {
          id: line.slice(0, separator).trim(),
          text: line.slice(separator + 1).trim(),
        };
      });
      if (options.some((option) => !option || !option.id || !option.text)) {
        notify('Variantları hər sətirdə ID|Mətn formatında yazın', 'error');
        return;
      }
      answerKey = { option_id: answerText };
    } else if (questionType === 'true_false') {
      if (!['true', 'false'].includes(answerText.toLowerCase())) {
        notify('Cavab true və ya false olmalıdır', 'error');
        return;
      }
      answerKey = { value: answerText.toLowerCase() === 'true' };
    } else if (questionType === 'numeric') {
      const numericValue = Number(answerText.replace(',', '.'));
      if (!answerText || !Number.isFinite(numericValue)) {
        notify('Düzgün rəqəm cavabı daxil edin', 'error');
        return;
      }
      answerKey = { value: numericValue, tolerance: 0 };
    } else {
      const acceptedAnswers = questionAnswerText
        .split(/\r?\n/)
        .map((item) => item.trim())
        .filter(Boolean);
      if (!acceptedAnswers.length) {
        notify('Ən azı bir qəbul edilən cavab daxil edin', 'error');
        return;
      }
      answerKey = { accepted_answers: acceptedAnswers };
    }

    setSavingQuestion(true);
    try {
      await apiRequest('/api/v1/question-bank/items', {
        method: 'POST',
        body: {
          organization_id: activeOrgId,
          grade_level: Number(questionGrade),
          topic_code: questionTopicCode.trim() || null,
          learning_outcome_code: questionLearningOutcomeCode.trim() || null,
          question_type: questionType,
          prompt: questionPrompt.trim(),
          options,
          answer_key: answerKey,
          source_reference: sourceReference,
          license_reference: questionLicenseReference.trim() || null,
        },
      });
      await loadQuestionItems();
      setQuestionPrompt('');
      setQuestionTopicCode('');
      setQuestionLearningOutcomeCode('');
      setQuestionOptionsText('');
      setQuestionAnswerText('');
      setQuestionSourceReference('');
      setQuestionLicenseReference('');
      notify('Sual qaralama kimi saxlanıldı; hüquq və müəllim yoxlaması olmadan dərc edilmir', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setSavingQuestion(false);
    }
  }

  async function handlePedagogicalReview(item) {
    if (!item?.can_review_pedagogy) return;
    setQuestionReviewBusyId(item.id);
    try {
      await apiRequest(`/api/v1/question-bank/items/${item.id}/pedagogical-review`, {
        method: 'POST',
        body: { decision: 'approve' },
      });
      notify('Pedaqoji yoxlama təsdiqləndi', 'ok');
      await loadQuestionItems();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setQuestionReviewBusyId('');
    }
  }

  async function handleRightsReview(item) {
    if (!item?.can_review_rights) return;
    const rightsStatus = rightsStatusMap[item.id] || '';
    const sourceReference = (rightsSourceMap[item.id] ?? item.source_reference ?? '').trim();
    const licenseReference = (rightsLicenseMap[item.id] ?? item.license_reference ?? '').trim();
    if (!rightsStatus) {
      notify('Hüquq yoxlamasının nəticəsini seçin', 'error');
      return;
    }
    if (rightsStatus === 'verified_commercial' && !sourceReference) {
      notify('Kommersiya təsdiqi üçün mənbə istinadı tələb olunur', 'error');
      return;
    }
    if (rightsStatus === 'verified_commercial' && !licenseReference) {
      notify('Kommersiya təsdiqi üçün lisenziya sübutu tələb olunur', 'error');
      return;
    }
    setQuestionReviewBusyId(item.id);
    try {
      await apiRequest(`/api/v1/question-bank/items/${item.id}/rights-review`, {
        method: 'POST',
        body: {
          rights_status: rightsStatus,
          source_reference: sourceReference || null,
          license_reference: licenseReference || null,
        },
      });
      setRightsStatusMap((current) => {
        const next = { ...current };
        delete next[item.id];
        return next;
      });
      setRightsLicenseMap((current) => {
        const next = { ...current };
        delete next[item.id];
        return next;
      });
      setRightsSourceMap((current) => {
        const next = { ...current };
        delete next[item.id];
        return next;
      });
      notify('Hüquq yoxlamasının nəticəsi qeydə alındı', 'ok');
      await loadQuestionItems();
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setQuestionReviewBusyId('');
    }
  }

  async function handleGrade(subId) {
    const entry = gradeMap[subId] || {};
    const submission = submissions.find((item) => item.id === subId);
    const isCorrection = submission?.status === 'reviewed';
    const scoreValue = entry.score ?? (isCorrection ? String(submission.score) : '');
    if (scoreValue === '') {
      notify('Qiyməti daxil edin', 'error');
      return;
    }
    const correctionReason = (entry.correctionReason || '').trim();
    if (isCorrection && !correctionReason) {
      notify('Qiymət düzəlişi üçün səbəb yazılmalıdır', 'error');
      return;
    }
    try {
      const updated = await apiRequest(`/api/v1/submissions/${subId}/grade`, {
        method: 'POST',
        body: {
          score: Number(scoreValue),
          feedback: entry.feedback ?? submission?.feedback ?? null,
          correction_reason: isCorrection ? correctionReason : null,
        },
      });
      setSubmissions((prev) => prev.map((s) => (s.id === subId ? updated : s)));
      setGradeMap((prev) => ({
        ...prev,
        [subId]: {
          ...prev[subId],
          score: String(updated.score),
          feedback: updated.feedback || '',
          correctionReason: '',
        },
      }));
      notify(isCorrection ? 'Qiymət düzəlişi audit jurnalında qeydə alındı' : 'Qiymətləndirildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  const attachableQuestionItems = selectedClass
    ? questionItems.filter((item) => (
        item.organization_id === selectedClass.organization_id
        && item.review_status === 'approved'
        && item.rights_status === 'verified_commercial'
        && (!selectedClass.grade_level || item.grade_level === selectedClass.grade_level)
      ))
    : [];

  return (
    <div className="stack">
      {(user?.role === 'teacher' || user?.role === 'admin') && (
      <section className="card">
        <h3>Sinif Yarat</h3>
        <form onSubmit={handleCreateClass} className="stack">
          <input
            required
            value={className}
            onChange={(e) => setClassName(e.target.value)}
            placeholder="Sinif adı (məs: 9A Riyaziyyat)"
          />
          <select value={classGradeLevel} onChange={(e) => setClassGradeLevel(e.target.value)}>
            <option value="">Sinif səviyyəsi qeyd edilməyib</option>
            <option value="1">1-ci sinif</option>
            <option value="2">2-ci sinif</option>
            <option value="3">3-cü sinif</option>
            <option value="4">4-cü sinif</option>
            <option value="5">5-ci sinif</option>
            <option value="6">6-cı sinif</option>
            <option value="7">7-ci sinif</option>
            <option value="8">8-ci sinif</option>
            <option value="9">9-cu sinif</option>
            <option value="10">10-cu sinif</option>
            <option value="11">11-ci sinif</option>
          </select>
          <input
            value={classDesc}
            onChange={(e) => setClassDesc(e.target.value)}
            placeholder="Qısa təsvir (opsional)"
          />
          <UserPicker
            value={teacherId}
            onChange={setTeacherId}
            organizationId={activeOrgId}
            role="teacher"
            placeholder="Müəllim adı, e-poçt və ya UUID (opsional)"
          />
          <button type="submit" className="btn-primary">Sinif yarat</button>
        </form>
      </section>
      )}

      {user?.role === 'student' && (
        <section className="card stack">
          <h3>Qoşulma kodu ilə sinfə qoşul</h3>
          <p className="muted small">Müəllimin verdiyi kodu daxil edin. Kod yalnız aktiv sinifə qoşulmaq üçündür.</p>
          <form onSubmit={handleJoinClass} className="inline-form">
            <input
              required
              minLength={4}
              maxLength={16}
              autoComplete="off"
              value={joinCode}
              onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
              placeholder="Sinif qoşulma kodu"
            />
            <button type="submit" className="btn-primary" disabled={joiningClass}>
              {joiningClass ? 'Qoşulursunuz…' : 'Sinfə qoşul'}
            </button>
          </form>
        </section>
      )}

      {(user?.role === 'teacher' || user?.role === 'admin') && (
      <section className="card stack">
        <div className="section-heading">
          <h3>Məktəbin sual bankı ({questionItems.length})</h3>
          <button type="button" className="btn-secondary" onClick={loadQuestionItems}>Yenilə</button>
        </div>
        <p className="muted small">
          Eyni təşkilatın müəllimləri sualları bir-birinin yoxlaması üçün görə bilər. Şagird məlumatı daxil etməyin. Sual yalnız müstəqil pedaqoji yoxlama və direktorun hüquq təsdiqindən sonra tapşırığa əlavə oluna bilər.
        </p>
        <form onSubmit={handleCreateQuestion} className="stack">
          <div className="inline-form">
            <select value={questionGrade} onChange={(e) => setQuestionGrade(e.target.value)}>
              <option value="1">1-ci sinif</option>
              <option value="2">2-ci sinif</option>
              <option value="3">3-cü sinif</option>
              <option value="4">4-cü sinif</option>
              <option value="5">5-ci sinif</option>
              <option value="6">6-cı sinif</option>
              <option value="7">7-ci sinif</option>
              <option value="8">8-ci sinif</option>
              <option value="9">9-cu sinif</option>
              <option value="10">10-cu sinif</option>
              <option value="11">11-ci sinif</option>
            </select>
            <input
              value={questionTopicCode}
              onChange={(e) => setQuestionTopicCode(e.target.value)}
              placeholder="Mövzu kodu (opsional)"
              maxLength={100}
            />
            <input
              value={questionLearningOutcomeCode}
              onChange={(e) => setQuestionLearningOutcomeCode(e.target.value)}
              placeholder="Kurikulum / təlim nəticəsi kodu (opsional)"
              maxLength={100}
            />
            <select value={questionType} onChange={(e) => {
              setQuestionType(e.target.value);
              setQuestionOptionsText('');
              setQuestionAnswerText('');
            }}>
              <option value="multiple_choice">Çoxseçimli</option>
              <option value="true_false">Doğru / səhv</option>
              <option value="numeric">Rəqəm cavabı</option>
              <option value="short_text">Qısa mətn cavabı</option>
            </select>
          </div>
          <textarea
            required
            rows={3}
            maxLength={4000}
            value={questionPrompt}
            onChange={(e) => setQuestionPrompt(e.target.value)}
            placeholder="Sualın mətni"
          />
          {questionType === 'multiple_choice' && (
            <textarea
              required
              rows={4}
              value={questionOptionsText}
              onChange={(e) => setQuestionOptionsText(e.target.value)}
              placeholder={'Variantlar — hər sətirdə ID|Mətn\nA|4\nB|5'}
            />
          )}
          {questionType === 'true_false' ? (
            <select value={questionAnswerText} onChange={(e) => setQuestionAnswerText(e.target.value)}>
              <option value="">Düzgün cavabı seçin</option>
              <option value="true">Doğru</option>
              <option value="false">Səhv</option>
            </select>
          ) : (
            <textarea
              required
              rows={questionType === 'short_text' ? 3 : 1}
              value={questionAnswerText}
              onChange={(e) => setQuestionAnswerText(e.target.value)}
              placeholder={
                questionType === 'multiple_choice'
                  ? 'Düzgün variant ID-si (məs: B)'
                  : questionType === 'numeric'
                    ? 'Dəqiq rəqəm cavabı'
                    : 'Qəbul edilən cavablar — hər sətirdə bir cavab'
              }
            />
          )}
          <input
            required
            value={questionSourceReference}
            onChange={(e) => setQuestionSourceReference(e.target.value)}
            placeholder="Mənbə URL-i və ya müəlliflik sübutunun qeydiyyat nömrəsi"
            maxLength={500}
          />
          <input
            value={questionLicenseReference}
            onChange={(e) => setQuestionLicenseReference(e.target.value)}
            placeholder="Lisenziya sübutu (opsional; direktor yoxlamasında əlavə edilə bilər)"
            maxLength={500}
          />
          <button type="submit" className="btn-primary" disabled={!activeOrgId || savingQuestion}>
            {savingQuestion ? 'Saxlanılır…' : 'Sualı qaralama kimi saxla'}
          </button>
        </form>
        {questionItems.length > 0 && (
          <ul className="list">
            {questionItems.map((item) => (
              <li key={item.id} className="list-item stack">
                <div className="row-between">
                  <div>
                    <strong>{item.prompt}</strong>
                    <div className="muted small">
                      {item.grade_level}-ci sinif · {item.topic_code || 'Mövzu kodu yoxdur'} · {item.learning_outcome_code || 'Təlim nəticəsi kodu yoxdur'} · {item.question_type}
                    </div>
                  </div>
                  <span className="badge">{item.review_status}</span>
                </div>
                <div className="muted small">
                  Hüquq: {item.rights_status} · Mənbə: {item.source_reference || 'göstərilməyib'} · Lisenziya: {item.license_reference || 'göstərilməyib'}
                </div>
                <div className="muted small">
                  Müəllim üçün düzgün cavab: <code>{JSON.stringify(item.answer_key)}</code>
                </div>
                {item.can_review_pedagogy && (
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={questionReviewBusyId === item.id}
                    onClick={() => handlePedagogicalReview(item)}
                  >
                    {questionReviewBusyId === item.id ? 'Yoxlanır…' : 'Pedaqoji təsdiq et'}
                  </button>
                )}
                {item.can_review_rights && (
                  <div className="stack">
                    <p className="muted small">Direktor səlahiyyəti tələb olunur. Kommersiya təsdiqini yalnız ilkin mənbə və lisenziya sübutunu yoxladıqdan sonra seçin.</p>
                    <input
                      value={rightsSourceMap[item.id] ?? item.source_reference ?? ''}
                      onChange={(event) => setRightsSourceMap((current) => ({
                        ...current,
                        [item.id]: event.target.value,
                      }))}
                      placeholder="Mənbə URL-i və ya müəlliflik sübutunun istinadı"
                      maxLength={500}
                    />
                    <input
                      value={rightsLicenseMap[item.id] ?? item.license_reference ?? ''}
                      onChange={(event) => setRightsLicenseMap((current) => ({
                        ...current,
                        [item.id]: event.target.value,
                      }))}
                      placeholder="Lisenziya sənədi / hüquq sübutu istinadı"
                      maxLength={500}
                    />
                    <select
                      value={rightsStatusMap[item.id] || ''}
                      onChange={(event) => setRightsStatusMap((current) => ({
                        ...current,
                        [item.id]: event.target.value,
                      }))}
                    >
                      <option value="">Hüquq nəticəsini seçin</option>
                      <option value="verified_commercial">Kommersiya istifadəsi təsdiqləndi</option>
                      <option value="verified_noncommercial">Yalnız qeyri-kommersiya</option>
                      <option value="unknown">Naməlum</option>
                      <option value="review_required">Əlavə yoxlama tələb olunur</option>
                    </select>
                    <button
                      type="button"
                      className="btn-secondary"
                      disabled={questionReviewBusyId === item.id}
                      onClick={() => handleRightsReview(item)}
                    >
                      {questionReviewBusyId === item.id ? 'Yoxlanır…' : 'Hüquq qərarını saxla'}
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
      )}

      <section className="card">
        <h3>Siniflər ({classes.length})</h3>
        {classes.length === 0 ? (
          <p className="muted">Sinif tapılmadı.</p>
        ) : (
          <ul className="list">
            {classes.map((c) => (
              <li
                key={c.id}
                className={selectedClass?.id === c.id ? 'list-item active-row' : 'list-item'}
              >
                <div>
                  <strong>{c.name}</strong> <span className="badge">{c.join_code}</span>
                  <div className="muted small">Sinif səviyyəsi: {c.grade_level ?? 'qeyd edilməyib'}</div>
                  {c.description && <div className="muted small">{c.description}</div>}
                </div>
                <button type="button" className="btn-secondary" onClick={() => loadAssignments(c)}>
                  Aç
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      {selectedClass && (
        <section className="card stack">
          <div className="row-between">
            <h3>{selectedClass.name} — İdarəetmə və Tapşırıqlar</h3>
            {user?.role === 'teacher' && (
              <div className="inline-form">
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={loadingClassAnalytics}
                  onClick={() => handleLoadClassAnalytics(selectedClass)}
                >
                  {loadingClassAnalytics ? 'Yüklənir…' : 'Öyrənmə analitikası'}
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={exportingGradebook}
                  onClick={() => handleExportGradebook(selectedClass)}
                >
                  {exportingGradebook ? 'İxrac edilir…' : 'CSV ixrac et'}
                </button>
              </div>
            )}
          </div>

          {classAnalytics?.class_id === selectedClass.id && (
            <section className="subbox stack">
              <div className="row-between">
                <h4>Sinif üzrə öyrənmə analitikası</h4>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={loadingClassAnalytics}
                  onClick={() => handleLoadClassAnalytics(selectedClass)}
                >
                  Yenilə
                </button>
              </div>
              <div className="inline-form">
                <div>
                  <strong>{classAnalytics.student_count}</strong>
                  <div className="muted small">Şagird</div>
                </div>
                <div>
                  <strong>{classAnalytics.attempt_count}</strong>
                  <div className="muted small">Cavab cəhdi</div>
                </div>
                <div>
                  <strong>{classAnalytics.correct_count}</strong>
                  <div className="muted small">Düzgün</div>
                </div>
                <div>
                  <strong>{classAnalytics.incorrect_count}</strong>
                  <div className="muted small">Səhv</div>
                </div>
                <div>
                  <strong>{classAnalytics.manual_review_count}</strong>
                  <div className="muted small">Müəllim yoxlaması</div>
                </div>
                <div>
                  <strong>{classAnalytics.accuracy_percent == null ? '—' : `${classAnalytics.accuracy_percent}%`}</strong>
                  <div className="muted small">Avtomatik qiymətləndirmə dəqiqliyi</div>
                </div>
              </div>
              {classAnalytics.students.length === 0 ? (
                <p className="muted small">Sinifdə aktiv şagird yoxdur.</p>
              ) : (
                <ul className="list">
                  {classAnalytics.students.map((student) => (
                    <li key={student.student_id} className="list-item">
                      <div>
                        <strong>{student.student_name}</strong>
                        <div className="muted small">
                          Sual: {student.questions_attempted} · Cəhd: {student.attempt_count} ·
                          Düzgün: {student.correct_count} · Səhv: {student.incorrect_count} ·
                          Müəllim yoxlaması: {student.manual_review_count}
                        </div>
                      </div>
                      <span className="badge">
                        {student.accuracy_percent == null ? '—' : `${student.accuracy_percent}%`}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="muted small">
                Dəqiqlik yalnız avtomatik qiymətləndirilən düzgün və səhv cavablardan hesablanır; müəllim yoxlamasına göndərilən cavablar bu faizdən kənardır.
              </p>
            </section>
          )}

          {(user?.role === 'teacher' || user?.role === 'admin') && (
            <form onSubmit={handleUpdateClassGrade} className="inline-form">
              <select value={selectedClassGrade} onChange={(e) => setSelectedClassGrade(e.target.value)}>
                <option value="">Sinif səviyyəsi qeyd edilməyib</option>
                <option value="1">1-ci sinif</option>
                <option value="2">2-ci sinif</option>
                <option value="3">3-cü sinif</option>
                <option value="4">4-cü sinif</option>
                <option value="5">5-ci sinif</option>
                <option value="6">6-cı sinif</option>
                <option value="7">7-ci sinif</option>
                <option value="8">8-ci sinif</option>
                <option value="9">9-cu sinif</option>
                <option value="10">10-cu sinif</option>
                <option value="11">11-ci sinif</option>
              </select>
              <button type="submit" className="btn-secondary">Sinif səviyyəsini saxla</button>
            </form>
          )}
          <form onSubmit={handleAddClassMember} className="inline-form">
            <UserPicker
              value={memberUserId}
              onChange={setMemberUserId}
              organizationId={selectedClass.organization_id}
              role={memberRole}
              placeholder="Ad, e-poçt və ya UUID"
            />
            <select value={memberRole} onChange={(e) => setMemberRole(e.target.value)}>
              <option value="student">student</option>
              <option value="teacher">teacher</option>
            </select>
            <button type="submit" className="btn-secondary">Üzv əlavə et</button>
          </form>

          <form onSubmit={handleCreateAssignment} className="stack">
            <strong>Yeni Tapşırıq (Sinif müəllimi)</strong>
            <input
              required
              value={asgTitle}
              onChange={(e) => setAsgTitle(e.target.value)}
              placeholder="Tapşırıq başlığı"
            />
            <textarea
              rows={2}
              value={asgInstructions}
              onChange={(e) => setAsgInstructions(e.target.value)}
              placeholder="Təlimat"
            />
            <label className="stack small">
              Son tarix (opsional)
              <input
                type="datetime-local"
                value={asgDueAt}
                onChange={(e) => setAsgDueAt(e.target.value)}
              />
            </label>
            <div className="stack">
              <strong>Təsdiqlənmiş sualları tapşırığa əlavə et</strong>
              <p className="muted small">Yalnız pedaqoji yoxlamadan və kommersiya hüquq təsdiqindən keçmiş, sinif səviyyəsinə uyğun suallar seçilə bilər.</p>
              {attachableQuestionItems.length === 0 ? (
                <p className="muted small">Bu sinif üçün hələ təsdiqlənmiş sual yoxdur.</p>
              ) : (
                <div className="stack">
                  {attachableQuestionItems.map((item) => (
                    <label className="checkbox-row" key={item.id}>
                      <input
                        type="checkbox"
                        checked={selectedQuestionIds.includes(item.id)}
                        disabled={!selectedQuestionIds.includes(item.id) && selectedQuestionIds.length >= 100}
                        onChange={(event) => setSelectedQuestionIds((current) => (
                          event.target.checked
                            ? [...current, item.id]
                            : current.filter((id) => id !== item.id)
                        ))}
                      />
                      <span>{item.prompt} <span className="muted small">({item.grade_level}-ci sinif · {item.subject_code})</span></span>
                    </label>
                  ))}
                </div>
              )}
            </div>
            <div className="inline-form">
              <input
                type="number"
                min="0"
                value={asgMaxScore}
                onChange={(e) => setAsgMaxScore(e.target.value)}
                placeholder="Maksimum bal"
              />
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={asgPublished}
                  onChange={(e) => setAsgPublished(e.target.checked)}
                />
                <span>Dərc et</span>
              </label>
              <button type="submit" className="btn-primary">Tapşırıq yarat</button>
            </div>
          </form>

          <ul className="list">
            {assignments.map((a) => (
              <li
                key={a.id}
                className={activeAsg?.id === a.id ? 'list-item active-row' : 'list-item'}
              >
                <div>
                  <strong>{a.title}</strong>{' '}
                  <span className="badge">{a.is_published ? 'Dərc edilib' : 'Qaralama'}</span>
                  {a.max_score !== null && <span className="muted small"> • {a.max_score} bal</span>}
                </div>
                <div className="inline-form">
                  <button type="button" className="btn-secondary" onClick={() => openAssignment(a)}>
                    Aç
                  </button>
                  {!a.is_published && (
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={publishingAssignmentId === a.id}
                      onClick={() => handlePublishAssignment(a)}
                    >
                      {publishingAssignmentId === a.id ? 'Dərc edilir…' : 'Dərc et'}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>

          {activeAsg && (
            <div className="subbox stack">
              <strong>{activeAsg.title} — Təhvillər</strong>
              {assignmentQuestions.length > 0 && user?.role !== 'student' && (
                <section className="stack">
                  <h4>Tapşırıq sualları ({assignmentQuestions.length})</h4>
                  <ol className="list">
                    {assignmentQuestions.map((question) => (
                      <li key={question.id} className="list-item stack">
                        <strong>{question.prompt}</strong>
                        <div className="muted small">
                          {question.subject_code} · {question.grade_level}-ci sinif · {question.question_type}
                        </div>
                        {question.options?.map((option) => (
                          <div className="muted small" key={option.id}>{option.id}. {option.text}</div>
                        ))}
                      </li>
                    ))}
                  </ol>
                </section>
              )}
              {!activeAsg.is_published && assignmentQuestions.length === 0 && (user?.role === 'teacher' || user?.role === 'admin') && (
                <section className="stack">
                  <strong>Qaralama tapşırığa sual dəsti əlavə et</strong>
                  {attachableQuestionItems.length === 0 ? (
                    <p className="muted small">Əlavə etmək üçün təsdiqlənmiş sual yoxdur.</p>
                  ) : (
                    attachableQuestionItems.map((item) => (
                      <label className="checkbox-row" key={item.id}>
                        <input
                          type="checkbox"
                          checked={selectedQuestionIds.includes(item.id)}
                          disabled={!selectedQuestionIds.includes(item.id) && selectedQuestionIds.length >= 100}
                          onChange={(event) => setSelectedQuestionIds((current) => (
                            event.target.checked
                              ? [...current, item.id]
                              : current.filter((id) => id !== item.id)
                          ))}
                        />
                        <span>{item.prompt} <span className="muted small">({item.grade_level}-ci sinif)</span></span>
                      </label>
                    ))
                  )}
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={attachingQuestions || selectedQuestionIds.length === 0}
                    onClick={handleAttachQuestions}
                  >
                    {attachingQuestions ? 'Əlavə edilir…' : 'Sual dəstini əlavə et'}
                  </button>
                </section>
              )}
              {submissions.length > 0 ? (
                <ul className="list">
                  {submissions.map((s) => (
                    <li key={s.id} className="list-item stack">
                      <div>
                        <span className="badge">{s.status}</span>{' '}
                        <code className="small">{s.student_id}</code>
                        <p>{s.content}</p>
                        {s.score !== null && (
                          <p className="small">Bal: <strong>{s.score}</strong> — {s.feedback}</p>
                        )}
                      </div>
                      <div className="inline-form">
                        <input
                          type="number"
                          min="0"
                          placeholder="Bal"
                          value={gradeMap[s.id]?.score ?? (s.status === 'reviewed' ? String(s.score) : '')}
                          onChange={(e) =>
                            setGradeMap((p) => ({
                              ...p,
                              [s.id]: { ...p[s.id], score: e.target.value },
                            }))
                          }
                        />
                        <input
                          placeholder="Rəy"
                          value={gradeMap[s.id]?.feedback ?? s.feedback ?? ''}
                          onChange={(e) =>
                            setGradeMap((p) => ({
                              ...p,
                              [s.id]: { ...p[s.id], feedback: e.target.value },
                            }))
                          }
                        />
                        {s.status === 'reviewed' && (
                          <input
                            required
                            maxLength={500}
                            placeholder="Düzəliş səbəbi (şəxsi məlumat yazmayın)"
                            value={gradeMap[s.id]?.correctionReason ?? ''}
                            onChange={(e) =>
                              setGradeMap((p) => ({
                                ...p,
                                [s.id]: { ...p[s.id], correctionReason: e.target.value },
                              }))
                            }
                          />
                        )}
                        <button type="button" className="btn-primary" onClick={() => handleGrade(s.id)}>
                          {s.status === 'reviewed' ? 'Qiyməti düzəlt' : 'Qiymətləndir'}
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : user?.role === 'student' && assignmentQuestions.length > 0 ? (
                <section className="stack">
                  <h4>Tapşırıq sualları</h4>
                  {assignmentQuestions.map((question) => {
                    const attempts = questionAttempts[question.id] || [];
                    const latest = attempts[attempts.length - 1];
                    const locked = Boolean(
                      latest && (
                        latest.result_status === 'correct'
                        || latest.result_status === 'manual_review'
                        || latest.attempts_remaining === 0
                      )
                    );
                    const resultLabel = (status) => (
                      status === 'correct'
                        ? 'Düzgün'
                        : status === 'manual_review'
                          ? 'Müəllim yoxlaması'
                          : 'Səhv'
                    );
                    return (
                      <div key={question.id} className="subbox stack">
                        <strong>{question.position + 1}. {question.prompt}</strong>
                        <div className="muted small">
                          {question.subject_code} · {question.grade_level}-ci sinif · {question.question_type}
                        </div>
                        {question.question_type === 'multiple_choice' ? (
                          <select
                            value={questionAnswers[question.id] ?? ''}
                            disabled={locked || questionAnswerBusyId === question.id}
                            onChange={(event) => setQuestionAnswers((current) => ({
                              ...current,
                              [question.id]: event.target.value,
                            }))}
                          >
                            <option value="">Variant seçin</option>
                            {question.options?.map((option) => (
                              <option key={option.id} value={option.id}>{option.id}. {option.text}</option>
                            ))}
                          </select>
                        ) : question.question_type === 'true_false' ? (
                          <select
                            value={questionAnswers[question.id] ?? ''}
                            disabled={locked || questionAnswerBusyId === question.id}
                            onChange={(event) => setQuestionAnswers((current) => ({
                              ...current,
                              [question.id]: event.target.value,
                            }))}
                          >
                            <option value="">Cavab seçin</option>
                            <option value="true">Doğru</option>
                            <option value="false">Səhv</option>
                          </select>
                        ) : question.question_type === 'numeric' ? (
                          <input
                            type="text"
                            inputMode="decimal"
                            value={questionAnswers[question.id] ?? ''}
                            disabled={locked || questionAnswerBusyId === question.id}
                            onChange={(event) => setQuestionAnswers((current) => ({
                              ...current,
                              [question.id]: event.target.value,
                            }))}
                            placeholder="Rəqəm cavabını daxil edin"
                          />
                        ) : (
                          <textarea
                            rows={2}
                            maxLength={2000}
                            value={questionAnswers[question.id] ?? ''}
                            disabled={locked || questionAnswerBusyId === question.id}
                            onChange={(event) => setQuestionAnswers((current) => ({
                              ...current,
                              [question.id]: event.target.value,
                            }))}
                            placeholder="Cavabınızı yazın"
                          />
                        )}
                        {attempts.length > 0 && (
                          <div className="stack">
                            <div className="muted small">
                              Cəhd: {attempts.length}/3 · Son nəticə: {resultLabel(latest.result_status)}
                              {latest.result_status === 'incorrect' ? ` · Qalan cəhd: ${latest.attempts_remaining}` : ''}
                            </div>
                            <ul className="list">
                              {attempts.map((attempt) => (
                                <li key={attempt.id} className="muted small">
                                  {attempt.attempt_number}-ci cəhd: {resultLabel(attempt.result_status)}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {locked ? (
                          <p className="muted small">
                            {latest.result_status === 'correct'
                              ? 'Bu sual düzgün cavablandırılıb.'
                              : latest.result_status === 'manual_review'
                                ? 'Cavab müəllim yoxlamasına göndərilib.'
                                : 'Cəhd limiti tamamlanıb.'}
                          </p>
                        ) : (
                          <button
                            type="button"
                            className="btn-primary"
                            disabled={questionAnswerBusyId === question.id}
                            onClick={() => handleSubmitQuestionAnswer(question)}
                          >
                            {questionAnswerBusyId === question.id ? 'Yoxlanır…' : 'Cavabı yoxla'}
                          </button>
                        )}
                      </div>
                    );
                  })}
                </section>
              ) : mySubmission ? (
                <div>
                  <span className="badge">{mySubmission.status}</span>
                  <p>{mySubmission.content}</p>
                  {mySubmission.score !== null && (
                    <p>Qiymət: <strong>{mySubmission.score}</strong> • Rəy: {mySubmission.feedback}</p>
                  )}
                </div>
              ) : user?.role === 'student' ? (
                <form onSubmit={handleSubmitAnswer} className="stack">
                  <textarea
                    required
                    rows={3}
                    value={subContent}
                    onChange={(e) => setSubContent(e.target.value)}
                    placeholder="Cavabınızı yazın..."
                  />
                  <button type="submit" className="btn-primary">Cavabı göndər</button>
                </form>
              ) : (
                <p className="muted small">Hələ şagird təhvili yoxdur.</p>
              )}
            </div>
          )}
        </section>
      )}
    </div>
  );
}

function MeetingsTab({ activeOrgId, notify }) {
  const [meetings, setMeetings] = useState([]);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [meetingUrl, setMeetingUrl] = useState('');
  const [inviteUserId, setInviteUserId] = useState({});

  const loadMeetings = useCallback(async () => {
    if (!activeOrgId) return;
    try {
      const list = await apiRequest(`/api/v1/organizations/${activeOrgId}/meetings`);
      setMeetings(list);
    } catch (err) {
      notify(err.message, 'error');
    }
  }, [activeOrgId, notify]);

  useEffect(() => {
    loadMeetings();
  }, [loadMeetings]);

  async function handleCreate(e) {
    e.preventDefault();
    try {
      await apiRequest(`/api/v1/organizations/${activeOrgId}/meetings`, {
        method: 'POST',
        body: { title, description: description || null, meeting_url: meetingUrl || null },
      });
      setTitle('');
      setDescription('');
      setMeetingUrl('');
      notify('İclas otağı yaradıldı', 'ok');
      await loadMeetings();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleInvite(meetingId) {
    const uid = (inviteUserId[meetingId] || '').trim();
    if (!uid) return;
    try {
      await apiRequest(`/api/v1/meetings/${meetingId}/participants`, {
        method: 'POST',
        body: { user_id: uid },
      });
      setInviteUserId((p) => ({ ...p, [meetingId]: '' }));
      notify('Müəllim iclasa dəvət edildi', 'ok');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleRespond(meetingId, status) {
    try {
      await apiRequest(`/api/v1/meetings/${meetingId}/participants/me`, {
        method: 'PATCH',
        body: { status },
      });
      notify(`Cavab qeydə alındı: ${status}`, 'ok');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  if (!activeOrgId) return <p className="muted">Əvvəlcə təşkilat seçin.</p>;

  return (
    <div className="stack">
      <section className="card">
        <h3>Yeni İclas Otağı (Direktor)</h3>
        <form onSubmit={handleCreate} className="stack">
          <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="İclas başlığı" />
          <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Gündəlik" />
          <input value={meetingUrl} onChange={(e) => setMeetingUrl(e.target.value)} placeholder="Görüş linki (opsional)" />
          <button type="submit" className="btn-primary">Yarat</button>
        </form>
      </section>

      <section className="card">
        <h3>İclas Otaqları ({meetings.length})</h3>
        <ul className="list">
          {meetings.map((m) => (
            <li key={m.id} className="list-item stack">
              <div>
                <strong>{m.title}</strong>
                {m.description && <div className="muted small">{m.description}</div>}
                {m.meeting_url && <div className="small">{m.meeting_url}</div>}
              </div>
              <div className="inline-form">
                <UserPicker
                  value={inviteUserId[m.id] || ''}
                  onChange={(val) => setInviteUserId((p) => ({ ...p, [m.id]: val }))}
                  placeholder="Müəllim adı və ya e-poçt"
                />
                <button type="button" className="btn-secondary" onClick={() => handleInvite(m.id)}>
                  Çağır
                </button>
                <button type="button" className="btn-primary" onClick={() => handleRespond(m.id, 'accepted')}>
                  Qəbul et
                </button>
                <button type="button" className="btn-danger" onClick={() => handleRespond(m.id, 'declined')}>
                  Rədd et
                </button>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function DocumentsTab({ activeOrgId, notify }) {
  const [docs, setDocs] = useState([]);
  const [docType, setDocType] = useState('document');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [audience, setAudience] = useState('all');

  const loadDocs = useCallback(async () => {
    if (!activeOrgId) return;
    try {
      const list = await apiRequest(`/api/v1/organizations/${activeOrgId}/documents`);
      setDocs(list);
    } catch (err) {
      notify(err.message, 'error');
    }
  }, [activeOrgId, notify]);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  async function handleCreate(e) {
    e.preventDefault();
    try {
      await apiRequest(`/api/v1/organizations/${activeOrgId}/documents`, {
        method: 'POST',
        body: { doc_type: docType, title, content: content || null, audience },
      });
      setTitle('');
      setContent('');
      notify('Sənəd əlavə edildi', 'ok');
      await loadDocs();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleDelete(docId) {
    try {
      await apiRequest(`/api/v1/documents/${docId}`, { method: 'DELETE' });
      notify('Sənəd silindi', 'ok');
      await loadDocs();
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  if (!activeOrgId) return <p className="muted">Əvvəlcə təşkilat seçin.</p>;

  return (
    <div className="stack">
      <section className="card">
        <h3>Sənəd / Summativ Əlavə Et (Direktor və Müavin)</h3>
        <form onSubmit={handleCreate} className="stack">
          <div className="inline-form">
            <select value={docType} onChange={(e) => setDocType(e.target.value)}>
              <option value="document">Sənəd (document)</option>
              <option value="summative">Summativ (summative)</option>
              <option value="other">Digər (other)</option>
            </select>
            <select value={audience} onChange={(e) => setAudience(e.target.value)}>
              <option value="all">Hamı (all)</option>
              <option value="teachers">Müəllimlər (teachers)</option>
              <option value="leadership">Rəhbərlik (leadership)</option>
            </select>
          </div>
          <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Başlıq" />
          <textarea rows={3} value={content} onChange={(e) => setContent(e.target.value)} placeholder="Mətn / Qeydlər" />
          <button type="submit" className="btn-primary">Əlavə et</button>
        </form>
      </section>

      <section className="card">
        <h3>Sənədlər və Summativlər ({docs.length})</h3>
        <ul className="list">
          {docs.map((d) => (
            <li key={d.id} className="list-item">
              <div>
                <strong>{d.title}</strong>{' '}
                <span className="badge">{d.doc_type}</span>{' '}
                <span className="badge">{d.audience}</span>
                {d.content && <p className="small">{d.content}</p>}
              </div>
              <button type="button" className="btn-danger" onClick={() => handleDelete(d.id)}>
                Sil
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function AuditTab({ activeOrgId, notify }) {
  const [logs, setLogs] = useState([]);

  const loadLogs = useCallback(async () => {
    if (!activeOrgId) return;
    try {
      const list = await apiRequest(`/api/v1/organizations/${activeOrgId}/audit-logs?limit=50`);
      setLogs(list);
    } catch (err) {
      setLogs([]);
      notify(err.message, 'error');
    }
  }, [activeOrgId, notify]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  if (!activeOrgId) return <p className="muted">Əvvəlcə təşkilat seçin.</p>;

  return (
    <section className="card">
      <div className="row-between">
        <h3>Audit Jurnalı (Admin & Direktor)</h3>
        <button type="button" className="btn-secondary" onClick={loadLogs}>Yenilə</button>
      </div>
      <ul className="list">
        {logs.map((l) => (
          <li key={l.id} className="list-item stack">
            <div>
              <strong>{l.action}</strong>{' '}
              <span className="badge">{l.target_type}</span>
              <span className="muted small"> • {new Date(l.created_at).toLocaleString()}</span>
            </div>
            <div className="muted small">İcraçı: <code>{l.actor_id}</code></div>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function App() {
  const [user, setUser] = useState(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [orgs, setOrgs] = useState([]);
  const [organizationsLoaded, setOrganizationsLoaded] = useState(false);
  const [activeOrgId, setActiveOrgId] = useState('');
  const [tab, setTab] = useState('orgs');
  const [banner, setBanner] = useState({ message: '', type: 'info' });

  useEffect(() => {
    if (user?.role === 'student') setTab('rahat_ai');
  }, [user?.id, user?.role]);

  const notify = useCallback((message, type = 'info') => {
    setBanner({ message, type });
  }, []);

  const refreshOrgs = useCallback(async (preferredId = '') => {
    try {
      const list = await apiRequest('/api/v1/organizations');
      setOrgs(list);
      setOrganizationsLoaded(true);
      if (preferredId) {
        setActiveOrgId(preferredId);
      } else if (list.length > 0) {
        setActiveOrgId((prev) => (list.some((o) => o.id === prev) ? prev : list[0].id));
      } else {
        setActiveOrgId('');
      }
    } catch (err) {
      notify(err.message, 'error');
    }
  }, [notify]);

  useEffect(() => {
    const tok = getToken();
    if (!tok) {
      setLoadingUser(false);
      return;
    }
    apiRequest('/api/v1/users/me')
      .then((u) => {
        setUser(u);
        return refreshOrgs();
      })
      .catch(() => {
        clearToken();
        setUser(null);
      })
      .finally(() => setLoadingUser(false));
  }, [refreshOrgs]);

  function handleLogout() {
    clearToken();
    setUser(null);
    setOrgs([]);
    setOrganizationsLoaded(false);
    setActiveOrgId('');
  }

  if (loadingUser) {
    return <main className="container"><p>Yüklənir...</p></main>;
  }

  if (!user) {
    return (
      <AuthView
        onAuthenticated={(u) => {
          setUser(u);
          refreshOrgs();
        }}
      />
    );
  }

  return (
    <main className="container">
      <header className="topbar card">
        <div>
          <p className="eyebrow">RAHAT ÖYRƏN</p>
          <h2>{user.display_name} <span className="badge">{user.role}</span></h2>
          <div className="muted small">
            Mənim ID-m: <code>{user.id}</code>
          </div>
        </div>
        <div className="inline-form">
          {orgs.length > 0 && (
            <select value={activeOrgId} onChange={(e) => setActiveOrgId(e.target.value)}>
              {orgs.map((o) => (
                <option key={o.id} value={o.id}>{o.name}</option>
              ))}
            </select>
          )}
          <button type="button" className="btn-secondary" onClick={handleLogout}>Çıxış</button>
        </div>
      </header>

      <nav className="tabs">
        {user.role === 'student' && (
          <>
            <button type="button" className={tab === 'rahat_ai' ? 'tab active' : 'tab'} onClick={() => setTab('rahat_ai')}>Rahat AI</button>
            <button type="button" className={tab === 'recall' ? 'tab active' : 'tab'} onClick={() => setTab('recall')}>Təkrar məşqləri</button>
          </>
        )}
        {user.role === 'teacher' && (
          <>
            <button type="button" className={tab === 'ai_review' ? 'tab active' : 'tab'} onClick={() => setTab('ai_review')}>AI yoxlamaları</button>
            {user.role === 'teacher' && <button type="button" className={tab === 'safeguarding' ? 'tab active' : 'tab'} onClick={() => setTab('safeguarding')}>Psixoloq otağı</button>}
            <button type="button" className={tab === 'recall_analytics' ? 'tab active' : 'tab'} onClick={() => setTab('recall_analytics')}>Təkrar analitikası</button>
          </>
        )}
        <button type="button" className={tab === 'orgs' ? 'tab active' : 'tab'} onClick={() => setTab('orgs')}>Təşkilatlar</button>
        <button type="button" className={tab === 'classes' ? 'tab active' : 'tab'} onClick={() => setTab('classes')}>Siniflər</button>
        <button type="button" className={tab === 'meetings' ? 'tab active' : 'tab'} onClick={() => setTab('meetings')}>İclaslar</button>
        <button type="button" className={tab === 'docs' ? 'tab active' : 'tab'} onClick={() => setTab('docs')}>Sənədlər</button>
        <button type="button" className={tab === 'audit' ? 'tab active' : 'tab'} onClick={() => setTab('audit')}>Audit</button>
      </nav>

      <StatusBanner
        message={banner.message}
        type={banner.type}
        onClose={() => setBanner({ message: '', type: 'info' })}
      />

      {tab === 'rahat_ai' && user.role === 'student' && (
        <RahatAITab isAwaitingSchool={organizationsLoaded && orgs.length === 0} userId={user.id} />
      )}
      {tab === 'recall' && user.role === 'student' && <ActiveRecallTab />}
      {tab === 'recall_analytics' && user.role === 'teacher' && <TeacherRecallAnalytics />}
      {tab === 'ai_review' && user.role === 'teacher' && (
        <RahatAIReviewQueue organizationId={activeOrgId} notify={notify} />
      )}
      {tab === 'safeguarding' && user.role === 'teacher' && (
        <SafeguardingWorkspace organizationId={activeOrgId} notify={notify} />
      )}
      {tab === 'orgs' && (
        <OrganizationsTab
          user={user}
          orgs={orgs}
          activeOrgId={activeOrgId}
          onSelectOrg={setActiveOrgId}
          onRefreshOrgs={refreshOrgs}
          notify={notify}
        />
      )}
      {tab === 'classes' && <ClassesTab activeOrgId={activeOrgId} notify={notify} user={user} />}
      {tab === 'meetings' && <MeetingsTab activeOrgId={activeOrgId} notify={notify} />}
      {tab === 'docs' && <DocumentsTab activeOrgId={activeOrgId} notify={notify} />}
      {tab === 'audit' && <AuditTab activeOrgId={activeOrgId} notify={notify} />}
    </main>
  );
}
