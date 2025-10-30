export async function fetchConfirmedReports() {
  const res = await fetch('http://localhost:8000/api/reports/confirmed');
  if (!res.ok) throw new Error('Не удалось получить данные с сервера');
  return res.json();
}
