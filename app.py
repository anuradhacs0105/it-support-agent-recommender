
import os
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)

from config import Config
from models import (
    db, Employee, SupportAgent, AgentSkill,
    IssueCategory, SupportCase, AgentAssignment,
    ResolutionHistory
)
from recommendation import recommend_agents


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)


AVAILABLE_SKILLS = [
    "Microsoft 365",
    "Networking",
    "Windows Troubleshooting",
    "Printer Support",
    "Hardware Support",
    "Software Support",
    "Identity and Access Management"
]


# --------------------------------------------------
# LOGIN PROTECTION
# --------------------------------------------------

def login_required(role=None):

    def decorator(fn):

        @wraps(fn)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for("index"))

            if role and session.get("role") != role:
                flash(
                    "You do not have permission to access this page.",
                    "danger"
                )
                return redirect(url_for("index"))

            return fn(*args, **kwargs)

        return wrapper

    return decorator


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def index():

    if "user_id" not in session:
        return render_template("home.html")

    if session.get("role") == "admin":
        return redirect(url_for("dashboard"))

    return redirect(url_for("my_cases"))


# --------------------------------------------------
# ADMIN AND EMPLOYEE LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    selected_role = request.args.get("role", "")

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        selected_role = request.form.get("role", selected_role)

        admin_email = os.getenv(
            "ADMIN_EMAIL",
            "admin@itsupport.local"
        )

        admin_password = os.getenv(
            "ADMIN_PASSWORD",
            "Admin@123"
        )

        # ADMIN LOGIN
        if selected_role in ["", "admin"]:

            if email == admin_email and password == admin_password:

                session.clear()

                session.update(
                    user_id=0,
                    name="Administrator",
                    role="admin"
                )

                flash("Welcome, Administrator!", "success")

                return redirect(url_for("dashboard"))

        # EMPLOYEE LOGIN
        if selected_role in ["", "employee"]:

            employee = Employee.query.filter_by(
                email=email
            ).first()

            if employee and check_password_hash(
                employee.password_hash, password
            ):

                session.clear()

                session.update(
                    user_id=employee.id,
                    name=employee.name,
                    role="employee"
                )

                flash("Employee login successful.", "success")

                return redirect(url_for("my_cases"))

        flash("Invalid email or password.", "danger")

    return render_template(
        "login.html",
        selected_role=selected_role
    )


# --------------------------------------------------
# EMPLOYEE REGISTRATION
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("register"))

        if Employee.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))

        employee = Employee(
            name=name,
            email=email,
            password_hash=generate_password_hash(password)
        )

        db.session.add(employee)
        db.session.commit()

        flash(
            "Registration successful. Please log in.",
            "success"
        )

        return redirect(
            url_for("login", role="employee")
        )

    return render_template("register.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out successfully.", "success")

    return redirect(url_for("index"))


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@login_required(role="admin")
def dashboard():

    stats = {
        "agents": SupportAgent.query.count(),
        "employees": Employee.query.count(),

        "open": SupportCase.query.filter(
            SupportCase.status.in_(["Open", "In Progress"])
        ).count(),

        "resolved": SupportCase.query.filter_by(
            status="Resolved"
        ).count()
    }

    recent_cases = SupportCase.query.order_by(
        SupportCase.created_at.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        stats=stats,
        cases=recent_cases
    )


# --------------------------------------------------
# AGENT MANAGEMENT
# --------------------------------------------------

@app.route("/agents")
@login_required(role="admin")
def agents():

    all_agents = SupportAgent.query.order_by(
        SupportAgent.id.desc()
    ).all()

    return render_template(
        "agents.html",
        agents=all_agents
    )


# --------------------------------------------------
# ADD AGENT WITH SKILLS
# --------------------------------------------------

@app.route("/agents/add", methods=["GET", "POST"])
@login_required(role="admin")
def add_agent():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()

        if not name or not email:
            flash("Name and email are required.", "danger")
            return redirect(url_for("add_agent"))

        if SupportAgent.query.filter_by(email=email).first():
            flash("Agent email already exists.", "danger")
            return redirect(url_for("add_agent"))

        try:
            experience = float(
                request.form.get("experience_years") or 0
            )

            max_workload = int(
                request.form.get("max_workload") or 5
            )

        except ValueError:
            flash("Enter valid experience and workload.", "danger")
            return redirect(url_for("add_agent"))

        if experience < 0 or experience > 50 or max_workload < 1:
            flash("Enter valid experience and workload values.", "danger")
            return redirect(url_for("add_agent"))

        status = request.form.get("status", "Available")

        if status not in ["Available", "Busy", "Unavailable"]:
            flash("Invalid availability status.", "danger")
            return redirect(url_for("add_agent"))

        agent = SupportAgent(
            name=name,
            email=email,
            experience_years=experience,
            max_workload=max_workload,
            status=status
        )

        db.session.add(agent)
        db.session.flush()

        selected_skills = request.form.getlist("skills")

        for skill in selected_skills:

            if skill in AVAILABLE_SKILLS:

                db.session.add(
                    AgentSkill(
                        agent_id=agent.id,
                        skill_name=skill,
                        proficiency=3
                    )
                )

        db.session.commit()

        flash("Support agent added successfully.", "success")

        return redirect(url_for("agents"))

    return render_template(
        "add_agent.html",
        skills=AVAILABLE_SKILLS
    )


# --------------------------------------------------
# UPDATE AGENT AVAILABILITY
# --------------------------------------------------

@app.route(
    "/agents/<int:agent_id>/availability",
    methods=["POST"]
)
@login_required(role="admin")
def update_availability(agent_id):

    agent = db.session.get(SupportAgent, agent_id)

    if not agent:
        flash("Agent not found.", "danger")
        return redirect(url_for("agents"))

    availability = request.form.get("availability")

    if availability not in ["Available", "Busy", "Unavailable"]:
        flash("Invalid availability status.", "danger")
        return redirect(url_for("agents"))

    agent.status = availability
    db.session.commit()

    flash("Agent availability updated.", "success")

    return redirect(url_for("agents"))


# --------------------------------------------------
# ALL SUPPORT CASES (ADMIN)
# --------------------------------------------------

@app.route("/cases")
@login_required(role="admin")
def cases():

    all_cases = SupportCase.query.order_by(
        SupportCase.created_at.desc()
    ).all()

    return render_template(
        "cases.html",
        cases=all_cases
    )


# --------------------------------------------------
# EMPLOYEE MY CASES
# --------------------------------------------------

@app.route("/my-cases")
@login_required(role="employee")
def my_cases():

    employee_cases = SupportCase.query.filter_by(
        employee_id=session["user_id"]
    ).order_by(
        SupportCase.created_at.desc()
    ).all()

    return render_template(
        "my_cases.html",
        cases=employee_cases
    )


# --------------------------------------------------
# CREATE SUPPORT CASE
# --------------------------------------------------

@app.route("/cases/new", methods=["GET", "POST"])
@login_required(role="employee")
def new_case():

    categories = IssueCategory.query.order_by(
        IssueCategory.category_name
    ).all()

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        description = request.form.get(
            "description", ""
        ).strip()

        category_id = request.form.get("category_id")
        priority = request.form.get("priority", "Medium")

        category = None

        if category_id and category_id.isdigit():
            category = db.session.get(
                IssueCategory,
                int(category_id)
            )

        if not title or not description or not category:
            flash("Please complete all case details.", "danger")
            return redirect(url_for("new_case"))

        if priority not in ["Low", "Medium", "High", "Critical"]:
            priority = "Medium"

        case = SupportCase(
            title=title,
            description=description,
            category_id=category.id,
            employee_id=session["user_id"],
            priority=priority,
            status="Open"
        )

        db.session.add(case)
        db.session.commit()

        flash("Support case submitted successfully.", "success")

        return redirect(url_for("my_cases"))

    return render_template(
        "new_case.html",
        categories=categories
    )


# --------------------------------------------------
# AGENT RECOMMENDATION
# --------------------------------------------------

@app.route("/cases/<int:case_id>/recommend")
@login_required(role="admin")
def recommend(case_id):

    case = db.session.get(SupportCase, case_id)

    if not case:
        flash("Case not found.", "danger")
        return redirect(url_for("cases"))

    recommendations = recommend_agents(case)

    return render_template(
        "recommend.html",
        case=case,
        recommendations=recommendations
    )


# --------------------------------------------------
# ASSIGN AGENT TO CASE
# --------------------------------------------------

@app.route(
    "/cases/<int:case_id>/assign/<int:agent_id>",
    methods=["POST"]
)
@login_required(role="admin")
def assign_agent(case_id, agent_id):

    case = db.session.get(SupportCase, case_id)
    agent = db.session.get(SupportAgent, agent_id)

    if not case or not agent:
        flash("Case or agent not found.", "danger")
        return redirect(url_for("cases"))

    if case.status == "Resolved":
        flash("A resolved case cannot be assigned.", "warning")
        return redirect(url_for("cases"))

    if case.assignment:
        flash("This case already has an assigned agent.", "warning")
        return redirect(url_for("cases"))

    if agent.status != "Available":
        flash("This agent is not available.", "warning")
        return redirect(url_for("cases"))

    active_count = SupportCase.query.join(
        AgentAssignment,
        AgentAssignment.case_id == SupportCase.id
    ).filter(
        AgentAssignment.agent_id == agent.id,
        SupportCase.status.in_(["Open", "In Progress"])
    ).count()

    if active_count >= (agent.max_workload or 1):
        flash("Agent has reached maximum workload.", "warning")
        return redirect(url_for("cases"))

    assignment = AgentAssignment(
        case_id=case.id,
        agent_id=agent.id
    )

    db.session.add(assignment)
    db.session.commit()

    flash("Agent assigned successfully.", "success")

    return redirect(url_for("cases"))


# --------------------------------------------------
# UPDATE CASE STATUS
# --------------------------------------------------

@app.route(
    "/cases/<int:case_id>/update",
    methods=["POST"]
)
@login_required(role="admin")
def update_case(case_id):

    case = db.session.get(SupportCase, case_id)

    if not case:
        flash("Case not found.", "danger")
        return redirect(url_for("cases"))

    status = request.form.get("status")

    allowed_statuses = [
        "Open",
        "In Progress",
        "Resolved",
        "Closed"
    ]

    if status not in allowed_statuses:
        flash("Invalid case status.", "danger")
        return redirect(url_for("cases"))

    case.status = status

    if status == "Resolved" and case.assignment:

        history = ResolutionHistory(
            case_id=case.id,
            agent_id=case.assignment.agent_id,
            status="Resolved",
            solution=request.form.get("solution", "").strip()
        )

        db.session.add(history)

    db.session.commit()

    flash("Case updated successfully.", "success")

    return redirect(url_for("cases"))


# --------------------------------------------------
# REPORTS
# --------------------------------------------------

@app.route("/reports")
@login_required(role="admin")
def reports():

    total_cases = SupportCase.query.count()
    total_agents = SupportAgent.query.count()
    total_employees = Employee.query.count()

    open_cases = SupportCase.query.filter_by(
        status="Open"
    ).count()

    in_progress_cases = SupportCase.query.filter_by(
        status="In Progress"
    ).count()

    resolved_cases = SupportCase.query.filter_by(
        status="Resolved"
    ).count()

    return render_template(
        "reports.html",
        total_cases=total_cases,
        total_agents=total_agents,
        total_employees=total_employees,
        open_cases=open_cases,
        in_progress_cases=in_progress_cases,
        resolved_cases=resolved_cases
    )


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

@app.cli.command("init-db")
def init_db():

    db.create_all()

    defaults = [
        ("Email / Outlook", "Microsoft 365"),
        ("Network / Wi-Fi", "Networking"),
        ("Windows / Laptop", "Windows Troubleshooting"),
        ("Printer", "Printer Support"),
        ("Hardware", "Hardware Support"),
        ("Software Installation", "Software Support"),
        ("Account / Password", "Identity and Access Management")
    ]

    for name, skill in defaults:

        existing = IssueCategory.query.filter_by(
            category_name=name
        ).first()

        if not existing:

            db.session.add(
                IssueCategory(
                    category_name=name,
                    required_skill=skill
                )
            )

    db.session.commit()

    print("Database tables and default issue categories created.")


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
