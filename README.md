# CareerCanvas

A Flask web app where job seekers register with email verification, build a professional resume, get AI help rewriting their summary and experience, view or print the resume, and download it as a PDF.

## Features

- **Registration with email OTP:** a 6-digit code is emailed before the account is created. The code expires after 3 minutes and allows 5 attempts.
- **Login and logout:** passwords are stored as salted hashes.
- **Password reset:** a time-limited link (30 minutes) is emailed. Each link works only until the password changes.
- **Change password:** logged-in users can update their password.
- **Resume builder:** enter personal details, a summary, education, skills, and experience.
- **AI text improvement:** rewrites your summary and experience using only the facts you entered (optional, uses Groq).
- **Resume view and PDF download:** preview the resume in the browser, print it, or download it as a PDF.

## Tech stack

- Python 3.11+
- Flask (web framework)
- SQLite (database, built into Python)
- ReportLab (PDF generation)
- Groq API (optional AI features)
- smtplib (sending email, built into Python)

## Project structure

```
resume_builder/
├── app.py                 # Routes and app setup
├── config.py              # Settings and email text templates
├── utils.py               # Login check, email, OTP, reset tokens, AI helper
├── pdf_export.py          # PDF generation with ReportLab
├── database/
│   └── __init__.py        # SQLite schema and queries
├── static/
│   └── style.css
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── auth.html
│   ├── verify_otp.html
│   ├── dashboard.html
│   ├── forgot_password.html
│   ├── reset_password.html
│   ├── password.html
│   ├── form.html
│   └── resume.html
├── test_email.py          # Checks the Gmail login
├── requirements.txt
├── .env                   # Secrets (not committed)
└── .gitignore
```

## Setup

### 1. Clone or download the project

Open a terminal in the `resume_builder` folder.

### 2. Create and activate a virtual environment (recommended)

```powershell
python -m venv venv
venv\Scripts\activate
```

On macOS or Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install the dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt` contains `flask`, `python-dotenv`, `groq`, and `reportlab`.

### 4. Create the `.env` file

Create a file named `.env` in the project root:

```
SECRET_KEY=paste-a-long-random-string
GROQ_API_KEY=your-groq-key
DB_NAME=resume
FROM_EMAIL=yourgmail@gmail.com
EMAIL_APP_PASSWORD=your16characterapppassword
EMAIL_DEV_MODE=0
```

Generate a secret key with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

- **`GROQ_API_KEY`**: free key from https://console.groq.com. Optional. Without it, the AI buttons show a message and the rest of the app works.
- **`FROM_EMAIL` and `EMAIL_APP_PASSWORD`**: the Gmail account that sends emails and its App Password. See the next section.
- **`EMAIL_DEV_MODE`**: set to `1` to print OTP codes and reset links in the terminal instead of emailing them. Useful while testing. Set to `0` for real emails.

### 5. Set up Gmail for sending email

1. Turn on 2-Step Verification for your Google account.
2. Create an App Password at https://myaccount.google.com/apppasswords. Name it `CareerCanvas`.
3. Copy the 16-character password into `EMAIL_APP_PASSWORD` with no spaces.

Do not use your normal Gmail password.

To check the login before running the app:

```bash
python test_email.py
```

It should print `LOGIN OK`.

### 6. Run the app

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## How to use

1. **Register** with your name, email, and a password of at least 6 characters.
2. **Enter the 6-digit code** sent to your email. The account is created after the code is verified.
3. **Log in**, then open **Edit Resume** and fill in your details.
4. Use **Improve with AI** on the summary or experience if you want help with wording. Check the result before saving.
5. Click **Save resume**, then open **View Resume** to preview it.
6. Click **Download PDF** to save the resume, or **Print** to print it.

If you forget your password, use **Forgot password** on the login page. The reset link is valid for 30 minutes.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ImportError: cannot import name 'RESUME_FIELDS'` | Make sure `database/__init__.py` contains the full code and that you run `python app.py` from the `resume_builder` folder. |
| `TemplateNotFound` | Check that the file is in `templates/` with the exact name shown in the structure above. |
| `SMTPServerDisconnected` or `SMTPAuthenticationError` | Recreate the App Password and check that `FROM_EMAIL` is the same Gmail account. Run `test_email.py`. Antivirus HTTPS or mail scanning can also block the connection. |
| Email codes appear in the terminal | `EMAIL_DEV_MODE` is set to `1`. Change it to `0` and restart the app. |
| AI buttons say "AI features are off" | Add `GROQ_API_KEY` to `.env` and restart the app. |
| Styles look wrong after a change | Press Ctrl+F5 in the browser to clear the cached CSS. |

## Notes on the database

The database is a SQLite file, `resume.db` by default, created automatically on first run. To change its name, set `DB_NAME` in `.env`.

If you change the table structure during development, delete the `.db` file so the tables are recreated. This removes all data.

## Security notes

- Passwords are hashed with Werkzeug. Plain passwords and OTP codes are never stored.
- Reset links are signed and expire after 30 minutes. They stop working once the password changes.
- Pending registrations are held in the session as hashes until the OTP is verified.
- Users can only view and edit their own resume.
- Before deploying: set a strong `SECRET_KEY`, turn off `debug=True` in `app.py`, use HTTPS, and host the app behind a production server such as Gunicorn.
