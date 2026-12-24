from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Employee(db.Model):
    __tablename__ = "employees"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    department = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SupportAgent(db.Model):
    __tablename__ = "support_agents"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    experience_years = db.Column(db.Float, default=0)
    status = db.Column(db.String(30), default="Available")  # Available, Busy, Unavailable
    max_workload = db.Column(db.Integer, default=5)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    skills = db.relationship("AgentSkill", backref="agent", cascade="all, delete-orphan")

class AgentSkill(db.Model):
    __tablename__ = "agent_skills"
    id = db.Column(db.Integer, primary_key=True)
    agent_id = db.Column(db.Integer, db.ForeignKey("support_agents.id"), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)
    proficiency = db.Column(db.Integer, default=3)  # 1-5

class IssueCategory(db.Model):
    __tablename__ = "issue_categories"
    id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), unique=True, nullable=False)
    required_skill = db.Column(db.String(100), nullable=False)

class SupportCase(db.Model):
    __tablename__ = "support_cases"
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("issue_categories.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), default="Medium")
    status = db.Column(db.String(30), default="Open")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    employee = db.relationship("Employee")
    category = db.relationship("IssueCategory")
    assignment = db.relationship("AgentAssignment", backref="case", uselist=False, cascade="all, delete-orphan")

class AgentAssignment(db.Model):
    __tablename__ = "agent_assignments"
    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey("support_cases.id"), unique=True, nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("support_agents.id"), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    agent = db.relationship("SupportAgent")

class ResolutionHistory(db.Model):
    __tablename__ = "resolution_history"
    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey("support_cases.id"), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("support_agents.id"), nullable=False)
    status = db.Column(db.String(30), nullable=False)
    solution = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    agent = db.relationship("SupportAgent")
    case = db.relationship("SupportCase")
