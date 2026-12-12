
import pytest

from app import create_app
from models import db, User, Medicine
from werkzeug.security import generate_password_hash


# ---------------- TEST APPLICATION FIXTURE ----------------

@pytest.fixture()
def app():

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
    })

    with app.app_context():

        db.create_all()

        db.session.add_all([
            User(
                name="Test Customer",
                email="customer@test.local",
                password_hash=generate_password_hash("password123")
            ),

            User(
                name="Admin",
                email="admin@test.local",
                password_hash=generate_password_hash("password123"),
                role="admin"
            ),

            Medicine(
                name="Demo Tablet",
                category="Test",
                description="Sample",
                price=10,
                stock=5
            )
        ])

        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


# ---------------- TEST CLIENT FIXTURE ----------------

@pytest.fixture()
def client(app):

    return app.test_client()


# ---------------- LOGIN HELPER ----------------

def login(client, email):

    return client.post(
        "/login",
        data={
            "email": email,
            "password": "password123"
        },
        follow_redirects=True
    )


# ---------------- HOME PAGE TEST ----------------

def test_home_page(client):

    response = client.get("/")

    assert response.status_code == 200
    assert b"Demo Tablet" in response.data


# ---------------- REGISTRATION AND LOGIN TEST ----------------

def test_register_and_login(client, app):

    response = client.post(
        "/register",
        data={
            "name": "New User",
            "email": "new@test.local",
            "password": "password123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    # Verify that the customer was saved in the database.
    with app.app_context():

        user = User.query.filter_by(
            email="new@test.local"
        ).first()

        assert user is not None
        assert user.name == "New User"
        assert user.role == "customer"

    # Verify that the customer was logged in.
    with client.session_transaction() as session:

        assert "user_id" in session


# ---------------- CART AND CHECKOUT TEST ----------------

def test_add_to_cart_and_checkout(client, app):

    login(client, "customer@test.local")

    with app.app_context():

        medicine_id = Medicine.query.first().id

    # Add medicine to cart.
    client.post(f"/cart/add/{medicine_id}")

    # Place order.
    response = client.post(
        "/checkout",
        follow_redirects=True
    )

    assert response.status_code == 200

    # Verify that stock decreased.
    with app.app_context():

        medicine = db.session.get(
            Medicine,
            medicine_id
        )

        assert medicine.stock == 4


# ---------------- ADMIN ACCESS PROTECTION TEST ----------------

def test_admin_route_is_protected(client):

    response = client.get("/admin")

    assert response.status_code == 302


# ---------------- ADMIN DASHBOARD TEST ----------------

def test_admin_can_open_dashboard(client):

    login(client, "admin@test.local")

    response = client.get("/admin")

    assert response.status_code == 200


# ---------------- HEALTH ENDPOINT TEST ----------------

def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"
    assert response.json["service"] == "MedCart"
