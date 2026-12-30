import React, { useEffect, useState } from 'react';
import { apiRequest, setToken } from './api';

export default function AuthView({ onAuthenticated }) {
  const initialParams = new URLSearchParams(window.location.hash.slice(1));
  const [mode, setMode] = useState(
    initialParams.get('teacher_invite_token')
      ? 'invite'
      : initialParams.get('reset_token')
        ? 'reset'
        : initialParams.get('verify_token')
          ? 'verify'
          : 'login'
  );
  const [verificationToken] = useState(initialParams.get('verify_token') || '');
  const [resetToken, setResetToken] = useState(initialParams.get('reset_token') || '');
  const [teacherInviteToken, setTeacherInviteToken] = useState(
    initialParams.get('teacher_invite_token') || ''
  );
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState('Yoxlanılır...');

  useEffect(() => {
    apiRequest('/api/v1/health')
      .then((data) => setHealth('Platforma ilə əlaqə var'))
      .catch((err) => setHealth('Hazırda platformaya qoşulmaq mümkün olmadı. Bir az sonra yenidən yoxla.'));
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setMessage('');
    setBusy(true);
    try {
      if (mode === 'register') {
        await apiRequest('/api/v1/auth/register', {
          method: 'POST',
          body: { email, display_name: displayName },
        });
        setMessage('E-poçtunuza təsdiq linki göndərildi. Linki açıb hesabınız üçün şifrə yaradın.');
        setPassword('');
        setMode('login');
        return;
      }

      if (mode === 'verify') {
        const result = await apiRequest('/api/v1/auth/verify-email', {
          method: 'POST',
          body: { token: verificationToken, new_password: password },
        });
        setMessage(result.message);
        setPassword('');
        setMode('login');
        window.history.replaceState({}, '', window.location.pathname);
        return;
      }

      if (mode === 'forgot') {
        const result = await apiRequest('/api/v1/auth/forgot-password', {
          method: 'POST',
          body: { email },
        });
        setMessage(result.message);
        setMode('login');
        return;
      }

      if (mode === 'invite') {
        const result = await apiRequest('/api/v1/auth/accept-teacher-invitation', {
          method: 'POST',
          body: { token: teacherInviteToken, new_password: password },
        });
        setMessage(result.message);
        setPassword('');
        setTeacherInviteToken('');
        setMode('login');
        window.history.replaceState({}, '', window.location.pathname);
        return;
      }

      if (mode === 'reset') {
        const result = await apiRequest('/api/v1/auth/reset-password', {
          method: 'POST',
          body: { token: resetToken, new_password: password },
        });
        setMessage(result.message);
        setPassword('');
        setResetToken('');
        setMode('login');
        window.history.replaceState({}, '', window.location.pathname);
        return;
      }

      const result = await apiRequest('/api/v1/auth/login', {
        method: 'POST',
        body: { email, password },
      });
      setToken(result.access_token);
      onAuthenticated(result.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function resendVerification() {
    setError('');
    setMessage('');
    setBusy(true);
    try {
      const result = await apiRequest('/api/v1/auth/resend-verification', {
        method: 'POST',
        body: { email },
      });
      setMessage(result.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-wrap">
      <p className="eyebrow">TƏDRİSƏ DƏSTƏK PLATFORMASI</p>
      <h1>Rahat Öyrən</h1>
      <p className="muted">API statusu: {health}</p>

      <section className="card">
        {(mode === 'login' || mode === 'forgot') && (
          <div className="auth-guidance">
            <div className="auth-guidance-card">
              <span className="auth-guidance-kicker">ŞAGİRD</span>
              <h2>Öyrənməyə başla</h2>
              <p>Şagird hesabı yarat və əsas öyrənmə imkanlarından pulsuz istifadə et.</p>
              <button
                type="button"
                className="btn-primary"
                onClick={() => { setMode('register'); setError(''); setMessage(''); }}
              >
                Şagird qeydiyyatı
              </button>
            </div>
            <div className="auth-guidance-card">
              <span className="auth-guidance-kicker">MÜƏLLİM</span>
              <h2>Məktəbinə qoşul</h2>
              <p>Müəllim hesabı məktəb rəhbərliyinin göndərdiyi fərdi dəvət linki ilə aktivləşdirilir.</p>
              <span className="auth-guidance-note">Dəvət linkin varsa, onu aç.</span>
            </div>
          </div>
        )}
        {mode === 'register' && (
          <p className="auth-mode-note">
            Bu qeydiyyat şagirdlər üçündür. Müəllim hesabı məktəb rəhbərliyinin dəvəti ilə yaradılır.
          </p>
        )}

        {error && <div className="banner banner-error" role="alert">{error}</div>}
        {message && <div className="banner banner-info" role="status">{message}</div>}

        <form onSubmit={handleSubmit} className="stack">
            {(mode === 'login' || mode === 'register' || mode === 'forgot') && (
              <label className="field">
                <span>E-poçt</span>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="ad@rahat.az"
                />
              </label>
            )}

            {mode === 'register' && (
              <label className="field">
                <span>Ad və Soyad</span>
                <input
                  required
                  value={displayName}
                  onChange={(event) => setDisplayName(event.target.value)}
                  placeholder="Məs: Aysel Məmmədova"
                />
              </label>
            )}

            {(mode === 'login' || mode === 'reset' || mode === 'invite' || mode === 'verify') && (
              <label className="field">
                <span>{mode === 'reset' || mode === 'invite' || mode === 'verify' ? 'Yeni şifrə' : 'Şifrə'}</span>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Minimum 8 simvol"
                />
              </label>
            )}

            <button type="submit" className="btn-primary" disabled={busy}>
              {busy
                ? 'Gözləyin...'
                : mode === 'register'
                  ? 'Qeydiyyatdan keç'
                  : mode === 'forgot'
                    ? 'Bərpa linki göndər'
                    : mode === 'reset'
                      ? 'Şifrəni yenilə'
                      : mode === 'invite'
                        ? 'Dəvəti qəbul et'
                        : mode === 'verify'
                          ? 'E-poçtu təsdiqlə və şifrə yarat'
                          : 'Daxil ol'}
            </button>
          </form>

        {mode === 'register' && (
          <button type="button" className="btn-ghost" onClick={() => { setMode('login'); setError(''); setMessage(''); }}>
            Artıq hesabım var — daxil ol
          </button>
        )}

        {mode === 'login' && (
          <div className="stack">
            <button type="button" className="btn-ghost" onClick={() => { setMode('forgot'); setError(''); setMessage(''); }}>
              Şifrəni unutdum
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busy || !email.trim()}
              onClick={resendVerification}
            >
              Təsdiq məktubunu yenidən göndər
            </button>
          </div>
        )}

        {(mode === 'forgot' || mode === 'reset' || mode === 'invite' || mode === 'verify') && (
          <button type="button" className="btn-ghost" onClick={() => {
            setMode('login');
            setResetToken('');
            setTeacherInviteToken('');
            window.history.replaceState({}, '', window.location.pathname);
          }}>
            Girişə qayıt
          </button>
        )}
      </section>
    </main>
  );
}
