# MedCart Interview Preparation Guide

## 1. 60-second introduction

“MedCart is a full-stack pharmacy storefront demonstration that I built using Python Flask, SQLite, HTML, CSS and JavaScript. The customer side supports account registration and login, medicine catalogue search, category filtering, cart management, demo checkout and order history. The admin side supports product creation and editing, stock management, product visibility and order-status updates. I used SQLAlchemy for database operations, Werkzeug for password hashing, pytest for automated tests, Docker for containerization, and Jenkins plus GitHub Actions for CI.”

## 2. Architecture

Browser → Flask routes/controllers → SQLAlchemy ORM → SQLite database

- Browser: renders pages and submits forms.
- Flask: handles routing, validation, sessions and authorization.
- SQLAlchemy: maps Python classes to database tables.
- SQLite: stores users, medicines, orders and order items.
- CI: runs tests when code is pushed.
- Docker: packages the runtime environment.

## 3. Explain each feature

### Registration and login
A user submits name, email and password. The backend validates required fields, checks whether the email is already registered, hashes the password using Werkzeug and stores the user. During login, the submitted password is checked against the stored hash. The session stores the user ID, not the password.

### Customer and admin roles
Every account has a role. Normal registration creates a customer. The demo admin is created by the seed command. Admin routes use a decorator to require both login and the `admin` role.

### Catalogue search
The home route reads optional search and category parameters. It filters active medicines in the database and passes matching records to the Jinja template.

### Cart
The cart is stored in the Flask session as medicine IDs and quantities. Add-to-cart checks that the product exists, is active and has enough stock. The cart page calculates subtotals and total on the server.

### Checkout
Checkout requires login. It re-fetches each medicine from the database and checks stock again. It creates an order and order-item snapshots, deducts stock, commits the database transaction and clears the cart. It is a simulated checkout and does not collect money.

### Order history
The order list is filtered by the signed-in user's ID. Order detail checks that the order belongs to the current customer, unless the current user is an admin.

### Admin inventory
The admin can create and edit medicine records. Hiding a medicine uses an active flag instead of deleting it, preserving old order references. Stock and price are updated in the database.

### Order status
The admin selects one of the allowed statuses. The backend validates the status against a fixed set before saving it.

## 4. Database tables

| Table | What it stores |
|---|---|
| User | Name, email, password hash, role |
| Medicine | Name, category, description, price, stock, active status |
| Order | Customer ID, total, status, created date |
| OrderItem | Order ID, medicine reference, name snapshot, quantity, unit price snapshot |

Relationship summary:
- One user can have many orders.
- One order can have many order items.
- An order item can reference a medicine, while retaining its own name and price snapshot.

## 5. DevOps explanation

### GitHub Actions
The workflow is triggered by a push or pull request to `main`. It checks out the repository, sets up Python, installs dependencies and runs pytest. A failing test makes the workflow fail.

### Jenkins
The Jenkinsfile has stages:
1. Checkout — retrieves source code from SCM.
2. Python setup — creates a virtual environment and installs dependencies.
3. Tests — runs pytest.
4. Build Docker image — packages the application into a versioned image.

Jenkins needs a configured agent with Python and Docker access.

### Docker
The Dockerfile starts from a small Python image, installs requirements, copies the application and exposes port 5000. Docker Compose starts the container and mounts a named volume for SQLite persistence.

## 6. Common interview questions

**Q: Why Flask?**  
A: Flask is lightweight and lets me define routes and application behavior clearly. It was suitable for a focused portfolio application.

**Q: Why SQLite?**  
A: SQLite is easy to run locally and is sufficient for a demonstration. For a multi-user production service, I would move to PostgreSQL.

**Q: Why SQLAlchemy?**  
A: It provides an ORM, so I can work with Python model objects instead of writing every SQL statement manually.

**Q: Why hash passwords?**  
A: Plain-text passwords should never be stored. Hashing means the application can verify a password without storing the original password.

**Q: How do you prevent a customer from opening the admin page?**  
A: The admin decorator checks that a user is logged in and that their database role is `admin`.

**Q: Why check stock again during checkout?**  
A: Stock may change after a customer adds an item to the cart. Checkout rechecks the latest database value before creating the order.

**Q: Why store medicine name and unit price in OrderItem?**  
A: It preserves the details that were purchased even if the catalogue product is edited later.

**Q: What does CI do here?**  
A: It automatically runs tests when code changes are pushed or a pull request is opened, helping catch regressions early.

**Q: What is the difference between Docker and Jenkins?**  
A: Docker packages and runs the application in a consistent environment. Jenkins automates steps such as checkout, testing and image building.

**Q: Is it production-ready?**  
A: No. It is a functional educational demo. Production would need CSRF protection, migrations, PostgreSQL, HTTPS, a production WSGI server, monitoring, backups, secure secret management and a compliant pharmacy workflow.

## 7. Demo sequence for an interviewer

1. Open the home page and show product search and category filter.
2. Register a new customer account.
3. Add two products to the cart and change a quantity.
4. Place a demo order and open its detail page.
5. Open order history.
6. Sign out.
7. Sign in with the demo admin account.
8. Open the admin dashboard, add/edit a product and change an order status.
9. Show the test command and passing pytest output.
10. Show the GitHub Actions workflow and Jenkinsfile.

## 8. Commands to remember

```bash
python -m venv .venv
pip install -r requirements.txt
flask --app app seed
python app.py
pytest -q
docker compose up --build
```

Admin demo login:
- `admin@medcart.local`
- `Admin@12345`

Change the demo password and secret before sharing a public deployment.
