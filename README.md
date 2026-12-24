# IT Support Agent Recommendation System

A Flask + MySQL web application for submitting IT support cases and recommending agents by technical skill, experience, workload/availability, and previous resolved cases.

## Features
- Admin login and dashboard
- Employee registration/login
- Agent registration and skill/proficiency management
- Issue categories and employee ticket submission
- Ranked agent recommendations with score breakdown
- Availability and maximum workload checks
- Case assignment and resolution updates
- Agent performance charts and resolution history

## Requirements
- Python 3.10+
- MySQL 8+
- VS Code (recommended)

## Windows setup

1. Create a MySQL database:
   ```sql
   CREATE DATABASE it_support_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Open this project folder in VS Code and create a virtual environment:
   ```powershell
   py -m venv venv
   .\venv\Scripts\activate
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env`. Update `DATABASE_URL` with your MySQL username/password. Example:
   `mysql+pymysql://root:yourpassword@localhost/it_support_db`
5. Initialize database tables and default issue categories:
   ```powershell
   flask --app app init-db
   ```
6. Run:
   ```powershell
   flask --app app run --debug
   ```
7. Open `http://127.0.0.1:5000`.

## Default administrator
- Email: `admin@itsupport.local`
- Password: `Admin@123`

Change these before deployment by setting `ADMIN_EMAIL` and `ADMIN_PASSWORD` environment variables. For a local classroom demo, the defaults are convenient; do not deploy with default credentials.

## Add a support agent
Login as admin → Agents → Add Agent. Enter skills as comma-separated values. Skill names should match the category's required skill, e.g. `Microsoft 365, Outlook`.

## Recommendation scoring
- Skill proficiency match: 50%
- Experience (capped at 10 years): 20%
- Available workload capacity: 20%
- Previous resolved cases in the same category: 10%

Agents marked Busy/Unavailable and agents at their active-case limit are excluded. The score is a transparent heuristic, not a machine-learning model.

## Important notes
- The administrator performs case assignment.
- This starter project uses a single administrator credential from environment variables.
- Employee passwords are stored as hashes.
- For production, add CSRF protection, password reset, audit logging, rate limiting, stronger role management, HTTPS, and a separate agent login/portal.
