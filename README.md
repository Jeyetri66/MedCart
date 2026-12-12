
# MedCart

A responsive e-commerce style pharmacy storefront built with **Python, Flask, SQLite, HTML, CSS and JavaScript**. This is an educational portfolio project. It is not a licensed pharmacy or production medicine-dispensing system.

## Features

### Customer
- Register, sign in and sign out.
- Browse an active product catalogue.
- Search by product name and filter by category.
- Add products to a session-based shopping cart.
- Update quantities and remove items.
- Place a demo order after a stock re-check.
- View order history and order details.

### Admin
- Role-based admin access.
- Dashboard with order metrics, sales overview, inventory snapshot and recent orders.
- Customer management and store reports pages.
- Add and edit products, update price and stock.
- Hide or reactivate products without deleting order history.
- Update order status (Placed, Processing, Shipped, Delivered, Cancelled).

### Engineering / DevOps
- SQLAlchemy data models and SQLite persistence.
- Password hashing with Werkzeug.
- Server-side validation and stock checks.
- Pytest automated tests.
- Dockerfile and Docker Compose.
- Jenkins pipeline and GitHub Actions CI workflow.
- Health endpoint at `/health`.

## Technology stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Flask |
| Frontend | HTML, CSS, JavaScript, Jinja templates |
| Database | SQLite + Flask-SQLAlchemy |
| Authentication | Flask session + Werkzeug password hashing |
| Testing | pytest |
| Containerization | Docker, Docker Compose |
| CI | Jenkins, GitHub Actions |

## Run locally (Windows PowerShell)

1. Install Python 3.10+.
2. Extract the ZIP and open a terminal in the `MedCart` folder.
3. Create and activate a virtual environment:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

4. Install packages:

```powershell
pip install -r requirements.txt
```

5. Create database tables and seed demo data:

```powershell
flask --app app shell
```

At the Python prompt, run:

```python
from app import app
from models import db
with app.app_context():
    db.create_all()
```

Exit the shell, then seed:

```powershell
flask --app app seed
```

6. Start the website:

```powershell
python app.py
```

7. Open `http://127.0.0.1:5000`.

### Demo admin account

- Email: `admin@medcart.local`
- Password: `Admin@12345`

Change this password and the Flask secret before any shared or public deployment. Seed data creates this account only if it does not already exist.

## Run tests

```powershell
pytest -q
```

## Run with Docker

```bash
docker compose up --build
```

Open `http://localhost:5000`. The Compose example stores the SQLite database in a named Docker volume.

## Jenkins CI pipeline

1. Install Jenkins and ensure the Jenkins agent has Python 3, pip, pytest dependencies and Docker CLI/daemon access.
2. Push this repository to GitHub.
3. In Jenkins, create a Pipeline job and select **Pipeline script from SCM**.
4. Select Git, enter your repository URL and branch `main`.
5. Set Script Path to `Jenkinsfile`.
6. Save and choose **Build Now**.

The pipeline checks out code, installs Python dependencies, runs pytest, then builds a Docker image. The Jenkins agent must have permission to run Docker for the final stage to pass.

## GitHub Actions CI

The workflow at `.github/workflows/ci.yml` runs automatically on pushes and pull requests to `main`. It installs dependencies and runs tests.

## Database design

- `User`: account profile, unique email, password hash and role.
- `Medicine`: product name, category, description, price, stock and active flag.
- `Order`: customer, total, status and timestamp.
- `OrderItem`: order line snapshot (medicine name, quantity and unit price).

Order item name and price are copied into the order so historical order details remain readable if a product is later edited or hidden.

## Main routes

| Route | Purpose |
|---|---|
| `/` | Product catalogue, search and category filter |
| `/register`, `/login`, `/logout` | Account management |
| `/cart` | View and update cart |
| `/checkout` | Place demo order |
| `/orders` | Customer order history |
| `/orders/<id>` | Order details |
| `/admin` | Admin dashboard and overview |
| `/admin/customers` | Customer management |
| `/admin/reports` | Store reports |
| `/admin/medicines/new` | Add product |
| `/admin/medicines/<id>/edit` | Edit product |
| `/health` | Health check JSON |

## Interview explanation

**Project summary:** “MedCart is a full-stack pharmacy storefront demo. I used Flask to build server-side routes, SQLite with SQLAlchemy to persist users, products and orders, and HTML/CSS/JavaScript for the interface. Customers can browse products, manage a cart and place demo orders. Admin users can manage inventory and update order statuses. I added automated tests and CI pipelines, and containerized the app with Docker.”

**Explain the checkout flow:**
1. Product IDs and quantities are stored in the user's session cart.
2. The checkout route requires the user to be signed in.
3. The server reloads each product and checks stock again.
4. An order and its order items are created in the database.
5. Stock is reduced and the transaction is committed.
6. The cart is cleared and the order detail page is shown.

**Explain security:**
- Passwords are stored as hashes, not plain text.
- Admin routes check the signed-in user's role.
- Checkout checks ownership and stock on the server.
- Never commit `.env`, production secrets or real customer data.

**Explain DevOps:**
- GitHub Actions runs tests on push and pull request.
- Jenkins performs checkout, dependency setup, tests and Docker image build.
- Docker packages the app and dependencies into a repeatable runtime image.

## Known demo limitations — be honest in interviews

- Checkout is simulated; there is no payment gateway.
- There is no prescription upload or pharmacist approval workflow.
- Sample products are not medical recommendations.
- SQLite is suitable for a local portfolio demo; a production deployment should use managed PostgreSQL, migrations, CSRF protection, rate limiting, secure cookie settings, monitoring, backups and a production WSGI server.
- The demo seed admin password must be changed before deployment.
- This project is not a production-ready online pharmacy.

## Suggested next improvements

1. Add Flask-WTF/CSRF protection and database migrations.
2. Add PostgreSQL for deployment.
3. Add a real payment provider only in a compliant test environment.
4. Add prescription review by authorized pharmacy staff if building a regulated pharmacy workflow.
5. Deploy behind HTTPS using a production WSGI server.
