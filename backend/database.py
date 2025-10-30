from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base, User, Report
import random, datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///./antidrug_vko.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

def seed_test_data():
    session = SessionLocal()
    if session.query(User).count() == 0:
        # Создать 3 пользователя
        users = [
            User(telegram_id="1001", role="operator"),
            User(telegram_id="1002", role="client"),
            User(telegram_id="1003", role="client"),
        ]
        session.add_all(users)
        session.commit()
    users = session.query(User).all()
    if session.query(Report).count() < 50:
        types = ["drug_stash", "graffiti", "den"]
        statuses = ["pending", "confirmed", "rejected"]
        base_lat = random.uniform(47.01, 51.49)
        base_lon = random.uniform(79.02, 86.98)
        for i in range(50):
            report = Report(
                user_id=random.choice(users).id,
                photo_url=f"/media/photo_{i+1}.jpg",
                latitude=round(random.uniform(47.1, 51.4), 6),
                longitude=round(random.uniform(79.2, 86.8), 6),
                description=f"Fake report #{i+1}",
                report_type=random.choice(types),
                status=random.choices(statuses, weights=[2, 6, 2])[0],
                created_at=(datetime.datetime.utcnow() - datetime.timedelta(days=random.randint(0, 20))),
                confirmed_at=None
            )
            if report.status == "confirmed":
                report.confirmed_at = report.created_at + datetime.timedelta(hours=1)
            session.add(report)
        session.commit()
    session.close()
