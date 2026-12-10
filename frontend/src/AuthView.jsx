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
      .then((data) => setHealth(`Aktivdir (${data.service}: ${data.status})`))
      .catch((err) => setHealth(`Əlçatan deyil (${err.message})`));
  }, []);

  useEffect(() => {
    if (!verificationToken) return;
    setBusy(true);
    apiRequest('/api/v1/auth/verify-email', {
      method: 'POST',
      body: { token: verificationToken },
    })
      .then((data) => {
        setMessage(data.message);
        setMode('login');
        window.history.replaceState({}, '', window.location.pathname);
      })
      .catch((err) => {
        setError(err.message);
        setMode('login');
        window.history.replaceState({}, '', window.location.pathname);
      })
      .finally(() => setBusy(false));
  }, [verificationToken]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setMessage('');
    setBusy(true);
    try {
      if (mode === 'register') {
        const result = await apiRequest('/api/v1/auth/register', {
          method: 'POST',
          body: { email, password, display_name: displayName },
        });
        setMessage(
          result.email_verified
            ? 'Qeydiyyat tamamlandı. İndi daxil ola bilərsiniz.'
            : 'Hesab yaradıldı. E-poçtunuza təsdiq linki göndərildi. Linkə daxil olduqdan sonra giriş edin.'
        );
        setPassword('');
        setMode('login');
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
        {mode !== 'reset' && mode !== 'verify' && mode !== 'invite' && (
          <div className="tabs">
            <button
              type="button"
              className={mode === 'login' || mode === 'forgot' ? 'tab active' : 'tab'}
              onClick={() => { setMode('login'); setError(''); setMessage(''); }}
            >
              Daxil ol
            </button>
            <button
              type="button"
              className={mode === 'register' ? 'tab active' : 'tab'}
              onClick={() => { setMode('register'); setError(''); setMessage(''); }}
            >
              Qeydiyyat
            </button>
          </div>
        )}

        {error && <div className="banner banner-error" role="alert">{error}</div>}
        {message && <div className="banner banner-info" role="status">{message}</div>}

        {mode === 'verify' ? (
          <p className="muted">{busy ? 'E-poçt təsdiqlənir...' : 'Təsdiq linki yoxlanılır.'}</p>
        ) : (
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

            {(mode === 'login' || mode === 'register' || mode === 'reset' || mode === 'invite') && (
              <label className="field">
                <span>{mode === 'reset' || mode === 'invite' ? 'Yeni şifrə' : 'Şifrə'}</span>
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
                        : 'Daxil ol'}
            </button>
          </form>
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

        {(mode === 'forgot' || mode === 'reset' || mode === 'invite') && (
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
