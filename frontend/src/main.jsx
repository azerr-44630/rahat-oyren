import React, { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

function App() {
  const [health, setHealth] = useState({
    state: 'loading',
    service: null,
    status: null,
    error: null,
  });

  const checkHealth = useCallback(async (signal) => {
    setHealth((prev) => ({ ...prev, state: 'loading', error: null }));
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/health`, {
        headers: { Accept: 'application/json' },
        signal,
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      setHealth({
        state: 'ok',
        service: data.service ?? 'rahat-oyren-api',
        status: data.status ?? 'ok',
        error: null,
      });
    } catch (err) {
      if (err.name === 'AbortError') return;
      setHealth({
        state: 'error',
        service: null,
        status: null,
        error: err.message || 'API cavab vermədi',
      });
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

  return (
    <main>
      <p className="eyebrow">TƏDRİSƏ DƏSTƏK PLATFORMASI</p>
      <h1>Rahat Öyrən</h1>
      <p>Müəllim və şagird üçün sadə, aydın öyrənmə mühiti.</p>
      <section>
        <h2>İlkin texniki skelet</h2>
        <p>Bu səhifə MVP interfeysinin başlanğıcıdır. Hələ hesab, sinif və tapşırıq funksiyaları qoşulmayıb.</p>
        <div className="health-row" role="status" aria-live="polite">
          <span className={`health-badge health-${health.state}`}>
            {health.state === 'loading' && 'API yoxlanılır...'}
            {health.state === 'ok' && `API aktivdir (${health.service}: ${health.status})`}
            {health.state === 'error' && `API əlçatan deyil (${health.error})`}
          </span>
          <button type="button" className="health-retry" onClick={() => checkHealth()}>
            Yenidən yoxla
          </button>
        </div>
      </section>
    </main>
  );
}

createRoot(document.getElementById('root')).render(<App />);
