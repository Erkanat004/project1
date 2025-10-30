import React, { useEffect, useMemo, useState } from 'react';
import { fetchConfirmedReports } from '../api';
import ApexChart from 'react-apexcharts';

const COLORS = {
  drug_stash: '#2563eb', // синий
  graffiti: '#f59e0b',   // янтарный
  den: '#ef4444',        // красный
};

function formatDate(date) {
  const d = new Date(date);
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
}

function generateLastDays(n = 14) {
  const days = [];
  const now = new Date();
  for (let i = n - 1; i >= 0; i--) {
    const d = new Date(now);
    d.setDate(now.getDate() - i);
    days.push(formatDate(d));
  }
  return days;
}

export default function ChartView() {
  const [reports, setReports] = useState([]);
  const [view, setView] = useState('bar'); // bar | donut | trend

  useEffect(() => {
    fetchConfirmedReports().then(setReports).catch(console.error);
  }, []);

  const countsByType = useMemo(() => {
    const base = { drug_stash: 0, graffiti: 0, den: 0 };
    reports.forEach(r => {
      if (base[r.report_type] !== undefined) base[r.report_type] += 1;
    });
    return base;
  }, [reports]);

  const trendData = useMemo(() => {
    const days = generateLastDays(14);
    const byDayType = {
      drug_stash: Object.fromEntries(days.map(d => [d, 0])),
      graffiti: Object.fromEntries(days.map(d => [d, 0])),
      den: Object.fromEntries(days.map(d => [d, 0]))
    };
    reports.forEach(r => {
      if (!r.created_at) return;
      const d = formatDate(r.created_at);
      if (byDayType[r.report_type] && d in byDayType[r.report_type]) {
        byDayType[r.report_type][d] += 1;
      }
    });
    return { days, byDayType };
  }, [reports]);

  return (
    <div style={{maxWidth: 1000, margin: '0 auto', padding: 16}}>
      <div style={{display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom: 12}}>
        <h2 style={{margin:0}}>Визуализация данных о правонарушениях</h2>
        <div style={{display:'flex', gap:8}}>
          <button className={`nav-btn ${view==='bar'?'active':''}`} onClick={()=>setView('bar')}>Столбцы</button>
          <button className={`nav-btn ${view==='donut'?'active':''}`} onClick={()=>setView('donut')}>Донат</button>
          <button className={`nav-btn ${view==='trend'?'active':''}`} onClick={()=>setView('trend')}>Тренд 14 дней</button>
        </div>
      </div>

      {view === 'bar' && (
        <ApexChart
          type="bar"
          height={420}
          series={[{ name: 'Количество', data: [countsByType.drug_stash, countsByType.graffiti, countsByType.den] }]}
          options={{
            chart: { toolbar: { show: false }},
            plotOptions: { bar: { borderRadius: 6, columnWidth: '45%' }},
            dataLabels: { enabled: true },
            colors: [COLORS.drug_stash, COLORS.graffiti, COLORS.den],
            xaxis: { categories: ['Наркозакладки','Граффити','Притоны']},
            yaxis: { labels: { formatter: (v)=> Math.floor(v) }},
            grid: { strokeDashArray: 4 },
          }}
        />
      )}

      {view === 'donut' && (
        <ApexChart
          type="donut"
          height={420}
          series={[countsByType.drug_stash, countsByType.graffiti, countsByType.den]}
          options={{
            labels: ['Наркозакладки','Граффити','Притоны'],
            colors: [COLORS.drug_stash, COLORS.graffiti, COLORS.den],
            legend: { position: 'bottom' },
            chart: { toolbar: { show: false }},
            dataLabels: { enabled: true },
          }}
        />
      )}

      {view === 'trend' && (
        <ApexChart
          type="area"
          height={420}
          series={[
            { name: 'Наркозакладки', data: trendData.days.map(d => trendData.byDayType.drug_stash[d]) },
            { name: 'Граффити', data: trendData.days.map(d => trendData.byDayType.graffiti[d]) },
            { name: 'Притоны', data: trendData.days.map(d => trendData.byDayType.den[d]) },
          ]}
          options={{
            colors: [COLORS.drug_stash, COLORS.graffiti, COLORS.den],
            xaxis: { categories: trendData.days },
            dataLabels: { enabled: false },
            stroke: { curve: 'smooth', width: 3 },
            fill: { type: 'gradient', gradient: { shadeIntensity: 1, opacityFrom: 0.35, opacityTo: 0.05 }},
            chart: { toolbar: { show: false }},
            grid: { strokeDashArray: 4 },
          }}
        />
      )}
    </div>
  );
}
