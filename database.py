import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash


DATABASE = "securevote.db"


# =====================================================
# DATABASE CONNECTION
# =====================================================

def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# =====================================================
# CREATE TABLES
# =====================================================

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # Voters table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS voters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            voter_id TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # Votes table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            voter_id TEXT UNIQUE NOT NULL,
            candidate TEXT NOT NULL,
            FOREIGN KEY (voter_id) REFERENCES voters(voter_id)
        )
    """)

    conn.commit()
    conn.close()


# =====================================================
# REGISTER VOTER
# =====================================================

def register_voter(voter_id, username, password):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # Password ni secure hash ga convert chestunnam
        hashed_password = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO voters
            (voter_id, username, password)
            VALUES (?, ?, ?)
        """, (
            voter_id,
            username,
            hashed_password
        ))

        conn.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    except Exception as e:

        print("Registration error:", e)
        return False

    finally:

        conn.close()


# =====================================================
# LOGIN VOTER
# =====================================================

def login_voter(voter_id, username, password):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # First Voter ID + Username check
        cursor.execute("""
            SELECT voter_id, username, password
            FROM voters
            WHERE voter_id = ?
            AND username = ?
        """, (
            voter_id,
            username
        ))

        voter = cursor.fetchone()

        # User dorakakapothe
        if voter is None:

            return None

        # Database lo stored hashed password
        stored_password = voter["password"]

        # Enter chesina password ni verify chestunnam
        if check_password_hash(
            stored_password,
            password
        ):

            return voter

        return None

    except Exception as e:

        print("Login error:", e)
        return None

    finally:

        conn.close()


# =====================================================
# SAVE VOTE
# =====================================================

def save_vote(voter_id, candidate):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # Same voter already voted?
        cursor.execute("""
            SELECT id
            FROM votes
            WHERE voter_id = ?
        """, (voter_id,))

        existing_vote = cursor.fetchone()

        if existing_vote:

            return False

        cursor.execute("""
            INSERT INTO votes
            (voter_id, candidate)
            VALUES (?, ?)
        """, (
            voter_id,
            candidate
        ))

        conn.commit()

        return True

    except Exception as e:

        print("Vote save error:", e)
        return False

    finally:

        conn.close()


# =====================================================
# CHECK WHETHER VOTER ALREADY VOTED
# =====================================================

def has_voted(voter_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            SELECT id
            FROM votes
            WHERE voter_id = ?
        """, (voter_id,))

        result = cursor.fetchone()

        return result is not None

    except Exception as e:

        print("Has voted error:", e)
        return False

    finally:

        conn.close()


# =====================================================
# TOTAL VOTERS
# =====================================================

def get_total_voters():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            SELECT COUNT(*)
            FROM voters
        """)

        result = cursor.fetchone()

        return result[0]

    except Exception as e:

        print("Total voters error:", e)
        return 0

    finally:

        conn.close()


# =====================================================
# TOTAL VOTES
# =====================================================

def get_total_votes():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            SELECT COUNT(*)
            FROM votes
        """)

        result = cursor.fetchone()

        return result[0]

    except Exception as e:

        print("Total votes error:", e)
        return 0

    finally:

        conn.close()


# =====================================================
# VOTE RESULTS
# =====================================================

def get_vote_results():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            SELECT candidate, COUNT(*) as count
            FROM votes
            GROUP BY candidate
            ORDER BY count DESC
        """)

        results = cursor.fetchall()

        return [
            {
                "candidate": row["candidate"],
                "count": row["count"]
            }
            for row in results
        ]

    except Exception as e:

        print("Vote results error:", e)
        return []

    finally:

        conn.close()