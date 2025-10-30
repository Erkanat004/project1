from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from ..database import SessionLocal
from ..models import Report as ReportModel, User
from ..schemas import Report as ReportSchema, ReportCreate
from typing import List
import os
from uuid import uuid4

router = APIRouter(
    prefix="/api/reports",
    tags=["reports"]
)

# Точные границы ВКО
VK_LAT_MIN, VK_LAT_MAX = 47.0, 51.5
VK_LON_MIN, VK_LON_MAX = 79.0, 87.0
MEDIA_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), '../media/'))

# Dependency

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/", response_model=ReportSchema, status_code=201)
def create_report(item: ReportCreate, db: Session = Depends(get_db)):
    allow_out = os.getenv("ALLOW_OUT_OF_VKO", "0") == "1"
    if not allow_out and not (VK_LAT_MIN <= item.latitude <= VK_LAT_MAX and VK_LON_MIN <= item.longitude <= VK_LON_MAX):
        raise HTTPException(status_code=400, detail="Ошибка: координаты вне территории Восточного Казахстана.")
    # обеспечить наличие пользователя (если база пустая после очистки)
    user = db.query(User).first()
    if not user:
        user = User(telegram_id="from_bot_default", role="client")
        db.add(user)
        db.commit()
        db.refresh(user)
    new_item = ReportModel(
        user_id=user.id,
        photo_url=item.photo_url,
        latitude=item.latitude,
        longitude=item.longitude,
        description=item.description,
        report_type=item.report_type,
        status="pending"
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item

@router.post("/upload_photo")
def upload_photo(file: UploadFile = File(...)):
    ext = file.filename.split(".")[-1]
    filename = f"photo_{uuid4().hex[:8]}.{ext}"
    file_path = os.path.join(MEDIA_FOLDER, filename)
    with open(file_path, "wb") as f:
        f.write(file.file.read())
    rel_path = f"/media/{filename}"
    return JSONResponse(content={"photo_url": rel_path})

@router.get("/confirmed", response_model=List[ReportSchema])
def get_confirmed_reports(db: Session = Depends(get_db)):
    return db.query(ReportModel).filter_by(status="confirmed").all()

@router.patch("/{report_id}/approve", response_model=ReportSchema)
def approve_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(ReportModel).filter_by(id=report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    report.status = "confirmed"
    from datetime import datetime
    report.confirmed_at = datetime.utcnow()
    db.commit()
    db.refresh(report)
    return report

@router.patch("/{report_id}/reject", response_model=ReportSchema)
def reject_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(ReportModel).filter_by(id=report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    report.status = "rejected"
    db.commit()
    db.refresh(report)
    return report
