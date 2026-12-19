import os
import secrets

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from dotenv import load_dotenv

from database import (
    create_tables,
    register_voter,
    login_voter,
    save_vote,
    has_voted,
    get_total_voters,
    get_total_votes,
    get_vote_results
)

from ai_assistant import ask_ai


# =====================================================
# APP CONFIGURATION
# =====================================================

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv(
    "SECRET_KEY",
    secrets.token_hex(32)
)

create_tables()


# =====================================================
# HOME
# =====================================================

@app.route("/")
def home():

    return render_template("home.html")


# =====================================================
# REGISTER
# =====================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        voter_id = request.form.get(
            "voter_id",
            ""
        ).strip()

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        # Check fields
        if (
            not voter_id
            or not username
            or not password
            or not confirm_password
        ):

            flash(
                "Please fill all fields.",
                "warning"
            )

            return redirect(
                url_for("register")
            )

        # Check password
        if password != confirm_password:

            flash(
                "Passwords do not match.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        try:

            result = register_voter(
                voter_id,
                username,
                password
            )

            if result:

                flash(
                    "Registration successful! "
                    "Please login.",
                    "success"
                )

                return redirect(
                    url_for("login")
                )

            else:

                flash(
                    "Voter ID or username already exists.",
                    "error"
                )

        except Exception as e:

            flash(
                f"Registration error: {e}",
                "error"
            )

    return render_template(
        "register.html"
    )


# =====================================================
# LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        voter_id = request.form.get(
            "voter_id",
            ""
        ).strip()

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        # Check fields
        if (
            not voter_id
            or not username
            or not password
        ):

            flash(
                "Please enter Voter ID, "
                "username and password.",
                "warning"
            )

            return redirect(
                url_for("login")
            )

        try:

            result = login_voter(
                voter_id,
                username,
                password
            )

            if result:

                session["logged_in"] = True

                session["voter_id"] = voter_id

                session["username"] = username

                flash(
                    "Login successful!",
                    "success"
                )

                return redirect(
                    url_for("dashboard")
                )

            else:

                flash(
                    "Invalid Voter ID, "
                    "username or password.",
                    "error"
                )

        except Exception as e:

            flash(
                f"Login error: {e}",
                "error"
            )

    return render_template(
        "login.html"
    )


# =====================================================
# VOTER DASHBOARD
# =====================================================

@app.route("/dashboard")
def dashboard():

    if not session.get("logged_in"):

        flash(
            "Please login first.",
            "warning"
        )

        return redirect(
            url_for("login")
        )

    voter_id = session["voter_id"]

    username = session["username"]

    try:

        already_voted = has_voted(
            voter_id
        )

    except Exception as e:

        flash(
            f"Database error: {e}",
            "error"
        )

        already_voted = False

    return render_template(
        "dashboard.html",
        username=username,
        voter_id=voter_id,
        already_voted=already_voted
    )


# =====================================================
# CAST VOTE
# =====================================================

@app.route("/vote", methods=["POST"])
def vote():

    if not session.get("logged_in"):

        flash(
            "Please login first.",
            "warning"
        )

        return redirect(
            url_for("login")
        )

    voter_id = session["voter_id"]

    candidate = request.form.get(
        "candidate",
        ""
    ).strip()

    # Check candidate
    if not candidate:

        flash(
            "Please select a candidate.",
            "warning"
        )

        return redirect(
            url_for("dashboard")
        )

    # Check duplicate vote
    try:

        if has_voted(voter_id):

            flash(
                "You have already voted. "
                "Multiple voting is not allowed.",
                "error"
            )

            return redirect(
                url_for("dashboard")
            )

    except Exception as e:

        flash(
            f"Database error: {e}",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    # Save vote
    try:

        result = save_vote(
            voter_id,
            candidate
        )

        if result:

            flash(
                f"Your vote for {candidate} "
                "has been successfully recorded!",
                "success"
            )

        else:

            flash(
                "Unable to save vote.",
                "error"
            )

    except Exception as e:

        flash(
            f"Vote error: {e}",
            "error"
        )

    return redirect(
        url_for("dashboard")
    )


# =====================================================
# ADMIN DASHBOARD
# =====================================================

@app.route(
    "/admin",
    methods=["GET", "POST"]
)
def admin():

    if request.method == "POST":

        admin_user = request.form.get(
            "admin_username",
            ""
        ).strip()

        admin_pass = request.form.get(
            "admin_password",
            ""
        )

        # Demo admin credentials
        if (
            admin_user == "admin"
            and admin_pass == "admin123"
        ):

            session["admin_logged_in"] = True

            flash(
                "Admin login successful!",
                "success"
            )

        else:

            flash(
                "Invalid admin credentials.",
                "error"
            )

        return redirect(
            url_for("admin")
        )

    stats = None

    if session.get("admin_logged_in"):

        try:

            total_voters = get_total_voters()

            total_votes = get_total_votes()

            results = get_vote_results()

            stats = {
                "total_voters": total_voters,
                "total_votes": total_votes,
                "results": results
            }

        except Exception as e:

            flash(
                f"Admin database error: {e}",
                "error"
            )

    return render_template(
        "admin.html",
        stats=stats,
        admin_logged_in=session.get(
            "admin_logged_in",
            False
        )
    )


# =====================================================
# AI VOTING ASSISTANT
# =====================================================

@app.route(
    "/assistant",
    methods=["GET", "POST"]
)
def assistant():

    answer = None

    question = ""

    if request.method == "POST":

        question = request.form.get(
            "question",
            ""
        ).strip()

        if not question:

            flash(
                "Please enter a question.",
                "warning"
            )

        else:

            try:

                answer = ask_ai(
                    question
                )

            except Exception as e:

                flash(
                    f"AI Error: {e}",
                    "error"
                )

    return render_template(
        "assistant.html",
        answer=answer,
        question=question
    )


# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.pop(
        "logged_in",
        None
    )

    session.pop(
        "username",
        None
    )

    session.pop(
        "voter_id",
        None
    )

    flash(
        "You have been logged out.",
        "info"
    )

    return redirect(
        url_for("home")
    )


# =====================================================
# ADMIN LOGOUT
# =====================================================

@app.route("/admin/logout")
def admin_logout():

    session.pop(
        "admin_logged_in",
        None
    )

    flash(
        "Admin logged out.",
        "info"
    )

    return redirect(
        url_for("admin")
    )


# =====================================================
# RUN FLASK
# =====================================================

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000
    )