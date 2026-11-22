import React from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

function App() {
  return <main><p className="eyebrow">TƏDRİSƏ DƏSTƏK PLATFORMASI</p><h1>Rahat Öyrən</h1><p>Müəllim və şagird üçün sadə, aydın öyrənmə mühiti.</p><section><h2>İlkin texniki skelet</h2><p>Bu səhifə MVP interfeysinin başlanğıcıdır. Hələ hesab, sinif və tapşırıq funksiyaları qoşulmayıb.</p></section></main>;
}

createRoot(document.getElementById('root')).render(<App />);
