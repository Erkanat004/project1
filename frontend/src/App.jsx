import React, { useState } from 'react';
import MapView from './components/MapView';
import ChartView from './components/ChartView';

export default function App() {
  const [page, setPage] = useState('map');
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">AntiDrugMap VKO</div>
        <button className={`nav-btn ${page==='map'?'active':''}`} onClick={()=>setPage('map')}>Карта</button>
        <button className={`nav-btn ${page==='chart'?'active':''}`} onClick={()=>setPage('chart')}>Визуализация</button>
      </aside>
      <section className="content">
        <div className="header">
          <h3 style={{margin:0}}>{page==='map' ? 'Карта нарушений' : 'Визуализация данных'}</h3>
        </div>
        <div className="main">
          {page === 'map' ? <MapView /> : <ChartView />}
        </div>
      </section>
    </div>
  );
}
