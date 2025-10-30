# AntiDrugMap VKO

Система для сбора и визуализации сообщений о наркоправонарушениях в Восточно-Казахстанской области.

---

## Структура репозитория
```
project_root/
│
├── backend/      # FastAPI + SQLite + SQLAlchemy (REST API, загрузка фото)
├── bot/          # Telegram-бот (Aiogram, реализуется позже)
└── frontend/     # React + Leaflet, визуализация ApexCharts
```

---

## Backend (FastAPI, SQLite)
- Все зависимости: `backend/requirements.txt`
- Запуск (из корня проекта):
  1. Перейдите в папку backend и установите зависимости:
     ```
     cd backend
     pip install -r requirements.txt
     cd ..
     ```
  2. Запустите сервер из КОРНЯ проекта (важно):
     ```
     uvicorn backend.main:app --reload
     ```
- Доступные эндпойнты:
  - POST   `/api/reports/` — добавить заявку (проверка координат)
  - POST   `/api/reports/upload_photo` — загрузить фото
  - GET    `/api/reports/confirmed` — получить подтвержденные заявки
  - PATCH  `/api/reports/{id}/approve` — подтвердить
  - PATCH  `/api/reports/{id}/reject` — отклонить
- Фото и медиа: хранятся в `backend/media/`, доступны по `/media/{filename}`
- При первом запуске база автоматически наполняется тестовыми пользователями и 50 заявками разных типов/статусов.

---

## Frontend (React, Leaflet, ApexCharts)
- Все зависимости: `frontend/package.json`
- Запуск:
  1. Перейдите в папку frontend:
     ```
     cd frontend
     ```
  2. Установите зависимости:
     ```
     npm install
     ```
  3. Запустите dev-сервер:
     ```
     npm run dev
     ```
- Доступно две страницы:
  - "Карта" (интерактивная, точки только из ВКО, popups c фото)
  - "Визуализация" (график по числу нарушений каждого типа)
- Все данные берутся из backend (`http://localhost:8000` по умолчанию, можно поменять в api.js)

---

## Бот
- Файл-основа создан (`bot/bot.py`). Логика и интеграция с Telegram добавляются отдельно, см. ТЗ.

---

## Кредиты
- Leaflet/React-Leaflet (карта)
- ApexCharts/react-apexcharts (графики)
- FastAPI, SQLAlchemy
- Aiogram (для telegram-бота)

---

**Контакты для поддержки — vkubi**

---

> Для прод-режима измените настройки CORS, убедитесь, что медиапапка защищена, и используйте полноценную авторизацию для операторов (JWT).
