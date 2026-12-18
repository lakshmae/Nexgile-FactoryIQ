import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies.auth import get_password_hash
from app.dependencies.permissions import ALL_ROLES
from app.main import app
from app.models import Customer, Facility, ProductionLine, Role, User


@pytest.fixture(scope="module")
def test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture(scope="module")
def db_session_factory(test_engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="module")
def seeded_test_data(db_session_factory):
    db = db_session_factory()
    roles = {}
    for rname in ALL_ROLES:
        r = Role(name=rname, description=rname, permissions=rname)
        db.add(r)
        db.flush()
        roles[rname] = r

    fac = Facility(code="FAC-TST", name="Austin Test Plant", city="Austin", country="USA", capacity_units_per_day=2000)
    db.add(fac)
    db.flush()

    cust_a = Customer(code="CUST-A", name="Alpha Motors", country="USA")
    cust_b = Customer(code="CUST-B", name="Beta Robotics", country="Germany")
    db.add_all([cust_a, cust_b])
    db.flush()

    line = ProductionLine(line_code="LINE-TST-1", name="Test Line 1", facility_id=fac.id, hourly_capacity=100, daily_capacity=1600)
    db.add(line)
    db.flush()

    pw = get_password_hash("TestPass@123")
    test_users = [
        ("test_admin", "admin@test.local", "Super Admin", None),
        ("test_pm", "pm@test.local", "Project Manager", None),
        ("test_eng", "eng@test.local", "Engineering Manager", None),
        ("test_prod", "prod@test.local", "Production Manager", None),
        ("test_op", "op@test.local", "Production Operator", None),
        ("test_qa", "qa@test.local", "Quality Manager", None),
        ("test_scm", "scm@test.local", "Supply Chain Manager", None),
        ("test_log", "log@test.local", "Logistics Manager", None),
        ("test_svc", "svc@test.local", "Service Manager", None),
        ("cust_a_user", "custa@test.local", "Customer", cust_a.id),
        ("cust_b_user", "custb@test.local", "Customer", cust_b.id),
    ]
    for uname, email, rname, cid in test_users:
        db.add(
            User(
                username=uname,
                email=email,
                full_name=uname.replace("_", " ").title(),
                hashed_password=pw,
                role_id=roles[rname].id,
                customer_id=cid,
                facility_id=fac.id,
                is_active=True,
            )
        )
    db.commit()
    ids = {"facility_id": fac.id, "line_id": line.id, "cust_a_id": cust_a.id, "cust_b_id": cust_b.id, "roles": {k: v.id for k, v in roles.items()}}
    db.close()
    return ids


@pytest.fixture(scope="module")
def client(db_session_factory, seeded_test_data):
    def override_get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def auth_headers(client: TestClient, username: str) -> dict:
    res = client.post("/api/auth/login", json={"username": username, "password": "TestPass@123"})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
