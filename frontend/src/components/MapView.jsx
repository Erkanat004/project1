import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { fetchConfirmedReports } from '../api';

const vkoCenter = [49.9485, 82.6287];
const bounds = L.latLngBounds(
  [47.0, 79.0],
  [51.5, 87.0]
);

const typeColors = {
  drug_stash: 'blue',
  graffiti: 'orange',
  den: 'red',
  syringes: 'violet',
  suspicious_package: 'green',
  other: 'grey',
};

function getIcon(type) {
  return new L.Icon({
    iconUrl: `https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-${typeColors[type] || 'blue'}.png`,
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
  });
}

function typeLabel(t) {
  switch (t) {
    case 'drug_stash': return 'Наркозакладка';
    case 'graffiti': return 'Граффити';
    case 'den': return 'Притон';
    case 'syringes': return 'Шприцы';
    case 'suspicious_package': return 'Подозрительные пакетики';
    default: return 'Другое';
  }
}

function LocateButton({ onLocated }) {
  const map = useMap();
  const handleLocate = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      const { latitude, longitude } = pos.coords;
      onLocated([latitude, longitude]);
      map.setView([latitude, longitude], 12);
    });
  };
  return (
    <button
      onClick={handleLocate}
      style={{
        position: 'absolute', zIndex: 1000, top: 12, right: 12,
        background: '#3b82f6', color: '#fff', border: 0, padding: '8px 10px',
        borderRadius: 8, cursor: 'pointer'
      }}
    >Моё местоположение</button>
  );
}

export default function MapView() {
  const [reports, setReports] = useState([]);
  const [myPos, setMyPos] = useState(null);
  useEffect(() => {
    fetchConfirmedReports().then(setReports).catch(console.error);
  }, []);
  return (
    <MapContainer
      center={vkoCenter}
      zoom={8}
      minZoom={7}
      maxZoom={12}
      scrollWheelZoom
      style={{ height: '100%', width: '100%' }}
      maxBounds={bounds}
      maxBoundsViscosity={1.0}
    >
      <TileLayer
        attribution='&copy; OpenStreetMap contributors'
        url='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
      />
      <LocateButton onLocated={setMyPos} />
      {myPos && (
        <Marker position={myPos} icon={getIcon('other')}>
          <Popup>Вы здесь</Popup>
        </Marker>
      )}
      {reports.map(rep => (
        <Marker
          key={rep.id}
          position={[rep.latitude, rep.longitude]}
          icon={getIcon(rep.report_type)}
        >
          <Popup>
            <img src={`http://localhost:8000${rep.photo_url}`} alt="фото" style={{ width: 160, display: 'block', marginBottom: 7 }} />
            <b>Тип: </b>{typeLabel(rep.report_type)}<br />
            <b>Описание: </b>{rep.description}<br />
            <b>Дата: </b>{rep.created_at && new Date(rep.created_at).toLocaleString()}
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}
