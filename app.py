
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user
)
from flask_bcrypt import Bcrypt


# ==========================================
# 1. APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["SECRET_KEY"] = "burn_in_screening_secret_key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///burnin.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"


# ==========================================
# 2. USER DATABASE MODEL
# ==========================================

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="Tester"
    )


# ==========================================
# 3. COMPONENT DATABASE MODEL
# ==========================================

class Component(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    component_name = db.Column(
        db.String(150),
        nullable=False
    )

    part_number = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    manufacturer = db.Column(
        db.String(150),
        nullable=False
    )

    category = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(db.Text)


# ==========================================
# 4. BURN-IN TEST CONFIGURATION MODEL
# ==========================================

class TestConfiguration(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    test_name = db.Column(
        db.String(150),
        nullable=False
    )

    component_id = db.Column(
        db.Integer,
        db.ForeignKey("component.id"),
        nullable=False
    )

    temperature = db.Column(
        db.Float,
        nullable=False
    )

    duration = db.Column(
        db.Float,
        nullable=False
    )

    voltage = db.Column(
        db.Float,
        nullable=False
    )

    description = db.Column(db.Text)

    component = db.relationship(
        "Component",
        backref="test_configurations"
    )


# ==========================================
# 5. USER LOGIN MANAGEMENT
# ==========================================

@login_manager.user_loader
def load_user(user_id):

    return db.session.get(User, int(user_id))


# ==========================================
# 6. ADMIN ACCESS PROTECTION
# ==========================================

def admin_required(function):

    @wraps(function)
    @login_required
    def decorated_function(*args, **kwargs):

        if current_user.role != "Admin":
            abort(403)

        return function(*args, **kwargs)

    return decorated_function


# ==========================================
# 7. HOME PAGE
# ==========================================

@app.route("/")
def home():

    return redirect(url_for("login"))


# ==========================================
# 8. USER REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]

        existing_user = User.query.filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_user:

            flash("Username or email already exists!")

            return redirect(url_for("register"))

        hashed_password = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            role="Tester"
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please login.")

        return redirect(url_for("login"))

    return render_template("register.html")


# ==========================================
# 9. USER LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        user = User.query.filter_by(
            username=username
        ).first()

        if user and bcrypt.check_password_hash(
            user.password,
            password
        ):

            login_user(user)

            flash("Login successful!")

            return redirect(url_for("dashboard"))

        flash("Invalid username or password!")

    return render_template("login.html")


# ==========================================
# 10. USER DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        username=current_user.username,
        role=current_user.role
    )


# ==========================================
# 11. ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
@admin_required
def admin_dashboard():

    return render_template(
        "admin.html",
        username=current_user.username,
        role=current_user.role
    )


# ==========================================
# 12. VIEW COMPONENTS
# ==========================================

@app.route("/components")
@admin_required
def components():

    all_components = Component.query.order_by(
        Component.id.desc()
    ).all()

    return render_template(
        "components.html",
        components=all_components
    )


# ==========================================
# 13. ADD COMPONENT
# ==========================================

@app.route("/components/add", methods=["GET", "POST"])
@admin_required
def add_component():

    if request.method == "POST":

        part_number = request.form["part_number"].strip()

        existing = Component.query.filter_by(
            part_number=part_number
        ).first()

        if existing:

            flash("Part number already exists!")

            return redirect(url_for("add_component"))

        new_component = Component(
            component_name=request.form["component_name"].strip(),
            part_number=part_number,
            manufacturer=request.form["manufacturer"].strip(),
            category=request.form["category"].strip(),
            description=request.form["description"].strip()
        )

        db.session.add(new_component)
        db.session.commit()

        flash("Component added successfully!")

        return redirect(url_for("components"))

    return render_template(
        "component_form.html",
        component=None
    )


# ==========================================
# 14. EDIT COMPONENT
# ==========================================

@app.route("/components/edit/<int:component_id>", methods=["GET", "POST"])
@admin_required
def edit_component(component_id):

    component = db.get_or_404(Component, component_id)

    if request.method == "POST":

        part_number = request.form["part_number"].strip()

        existing = Component.query.filter(
            Component.part_number == part_number,
            Component.id != component_id
        ).first()

        if existing:

            flash("Part number already exists!")

            return redirect(
                url_for(
                    "edit_component",
                    component_id=component_id
                )
            )

        component.component_name = request.form["component_name"].strip()
        component.part_number = part_number
        component.manufacturer = request.form["manufacturer"].strip()
        component.category = request.form["category"].strip()
        component.description = request.form["description"].strip()

        db.session.commit()

        flash("Component updated successfully!")

        return redirect(url_for("components"))

    return render_template(
        "component_form.html",
        component=component
    )


# ==========================================
# 15. DELETE COMPONENT
# ==========================================

@app.route("/components/delete/<int:component_id>", methods=["POST"])
@admin_required
def delete_component(component_id):

    component = db.get_or_404(Component, component_id)

    db.session.delete(component)
    db.session.commit()

    flash("Component deleted successfully!")

    return redirect(url_for("components"))


# ==========================================
# 16. VIEW TEST CONFIGURATIONS
# ==========================================

@app.route("/test-configurations")
@admin_required
def test_configurations():

    tests = TestConfiguration.query.order_by(
        TestConfiguration.id.desc()
    ).all()

    return render_template(
        "test_configurations.html",
        tests=tests
    )


# ==========================================
# 17. ADD TEST CONFIGURATION
# ==========================================

@app.route("/test-configurations/add", methods=["GET", "POST"])
@admin_required
def add_test_configuration():

    components_list = Component.query.all()

    if not components_list:

        flash("Please add a component first!")

        return redirect(url_for("components"))

    if request.method == "POST":

        try:

            component_id = int(request.form["component_id"])
            component = db.session.get(Component, component_id)

            temperature = float(request.form["temperature"])
            duration = float(request.form["duration"])
            voltage = float(request.form["voltage"])

            test_name = request.form["test_name"].strip()

            if not component or not test_name:
                flash("Please enter valid test details!")
                return redirect(url_for("add_test_configuration"))

            if min(temperature, duration, voltage) <= 0:
                flash("Test values must be positive!")
                return redirect(url_for("add_test_configuration"))

            new_test = TestConfiguration(
                test_name=test_name,
                component_id=component_id,
                temperature=temperature,
                duration=duration,
                voltage=voltage,
                description=request.form["description"].strip()
            )

            db.session.add(new_test)
            db.session.commit()

            flash("Test configuration added successfully!")

            return redirect(url_for("test_configurations"))

        except ValueError:

            flash("Please enter valid numerical values!")

    return render_template(
        "test_configuration_form.html",
        components=components_list
    )


# ==========================================
# 18. EDIT TEST CONFIGURATION
# ==========================================

@app.route(
    "/test-configurations/edit/<int:test_id>",
    methods=["GET", "POST"]
)
@admin_required
def edit_test_configuration(test_id):

    test = db.get_or_404(TestConfiguration, test_id)

    components_list = Component.query.all()

    if request.method == "POST":

        try:

            test_name = request.form["test_name"].strip()
            component_id = int(request.form["component_id"])

            temperature = float(request.form["temperature"])
            duration = float(request.form["duration"])
            voltage = float(request.form["voltage"])

            component = db.session.get(Component, component_id)

            if not component or not test_name:
                flash("Please enter valid test details!")
                return redirect(url_for(
                    "edit_test_configuration",
                    test_id=test_id
                ))

            if min(temperature, duration, voltage) <= 0:
                flash("Test values must be positive!")
                return redirect(url_for(
                    "edit_test_configuration",
                    test_id=test_id
                ))

            test.test_name = test_name
            test.component_id = component_id
            test.temperature = temperature
            test.duration = duration
            test.voltage = voltage
            test.description = request.form["description"].strip()

            db.session.commit()

            flash("Test configuration updated successfully!")

            return redirect(url_for("test_configurations"))

        except ValueError:

            flash("Please enter valid numerical values!")

    return render_template(
        "test_configuration_edit.html",
        test=test,
        components=components_list
    )


# ==========================================
# 19. DELETE TEST CONFIGURATION
# ==========================================

@app.route(
    "/test-configurations/delete/<int:test_id>",
    methods=["POST"]
)
@admin_required
def delete_test_configuration(test_id):

    test = db.get_or_404(TestConfiguration, test_id)

    db.session.delete(test)
    db.session.commit()

    flash("Test configuration deleted successfully!")

    return redirect(url_for("test_configurations"))


# ==========================================
# 20. USER LOGOUT
# ==========================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("Logged out successfully!")

    return redirect(url_for("login"))


# ==========================================
# 21. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    with app.app_context():

        db.create_all()

    app.run(debug=True)
