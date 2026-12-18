# PracPilot

**Your Academic Practical Companion**

PracPilot is a web application designed to help students organize their academic subjects, manage practical activities, and prepare for viva examinations in one place.

## Features

- **User Authentication:** Register, log in, and log out securely.
- **Dashboard:** View subject and practical statistics, including completed and pending practicals.
- **Subject Management:** Add, view, edit, and delete subjects.
- **Practical Management:** Create and manage practical activities, update their status, and view practical details.
- **Viva Preparation:** Add, edit, view, and delete viva questions.
- **User Data Protection:** Users can access and manage only their own records.
- **CSRF Protection:** Validate form submissions using CSRF tokens.

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- pytest

## Project Structure

```text
PracPilot/
│
├── app.py
├── config.py
├── helpers.py
├── schema.sql
├── requirements.txt
├── README.md
│
├── instance/
│   └── pracpilot.db
│
├── templates/
│
├── static/
│   ├── css/
│   └── js/
│
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_subjects.py
    ├── test_practicals.py
    └── test_viva.py
```

## Installation and Setup

1. Clone or download the project.
2. Open the project directory.
3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Set the Flask secret key:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

5. Run the application:

```bash
python app.py
```

6. Open the local address displayed in the terminal in your browser.

## Running Tests

Run the automated test suite using:

```bash
python -m pytest -v
```

The project currently includes 21 automated tests covering authentication, subjects, practicals, and viva functionality.

## Database

PracPilot uses SQLite to store user accounts, subjects, practical activities, and viva questions.

The database schema is defined in `schema.sql`.

## Design Goals

The main goal of PracPilot is to provide students with a simple and organized academic workspace. The application focuses on practical academic management rather than unnecessary complexity.

## AI Assistance

ChatGPT was used as a learning and debugging aid during development. The project code, design decisions, testing, and implementation were reviewed and worked through during development.
