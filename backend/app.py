"""
Flask backend for Product Review Analyzer
Run: py -3 backend/app.py
"""

import sys, os, logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from flask_cors import CORS
import bcrypt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.bert_model      import BERTSentimentAnalyzer
from utils.scraper         import ReviewScraper
from utils.preprocessing   import TextPreprocessor
from utils.aggregator      import SentimentAggregator
from database.db           import DatabaseManager

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "reviewai-secret-key-2024-change-in-production"
CORS(app)

# ── lazy-loaded singletons ──────────────────────────────────────────────
_bert = _scraper = _prep = _agg = _db = None

def _init():
    global _bert, _scraper, _prep, _agg, _db
    if _bert is None:
        logger.info("Initialising components …")
        _bert    = BERTSentimentAnalyzer()
        _scraper = ReviewScraper()
        _prep    = TextPreprocessor()
        _agg     = SentimentAggregator()
        _db      = DatabaseManager()
        logger.info("All components ready.")

def _get_users_col():
    """Return the MongoDB users collection (or None if unavailable)."""
    _init()
    if _db.collection is not None:
        return _db.collection.database["users"]
    return None

def _is_logged_in():
    return session.get("user_email") is not None

# ── Auth helpers ────────────────────────────────────────────────────────

def _hash_pw(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

def _check_pw(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False

# ── Page routes ─────────────────────────────────────────────────────────

@app.route("/")
def index():
    if not _is_logged_in():
        return redirect(url_for("login_page"))
    return render_template("index.html",
                           user_name=session.get("user_name", "User"),
                           user_email=session.get("user_email", ""))

@app.route("/login")
def login_page():
    if _is_logged_in():
        return redirect(url_for("index"))
    return render_template("login.html")

@app.route("/register")
def register_page():
    if _is_logged_in():
        return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))

# ── Auth API ─────────────────────────────────────────────────────────────

@app.route("/api/auth/register", methods=["POST"])
def api_register():
    _init()
    data     = request.get_json(force=True) or {}
    name     = data.get("name", "").strip()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"success": False, "error": "All fields are required"}), 400
    if len(password) < 6:
        return jsonify({"success": False, "error": "Password must be at least 6 characters"}), 400

    users = _get_users_col()

    if users is not None:
        # MongoDB path
        if users.find_one({"email": email}):
            return jsonify({"success": False, "error": "Email already registered"}), 409
        users.insert_one({
            "name":       name,
            "email":      email,
            "password":   _hash_pw(password),
            "created_at": datetime.now(),
        })
    else:
        # File-based fallback
        import json, os
        os.makedirs("cache", exist_ok=True)
        users_file = "cache/users.json"
        db_users   = {}
        if os.path.exists(users_file):
            with open(users_file) as f:
                db_users = json.load(f)
        if email in db_users:
            return jsonify({"success": False, "error": "Email already registered"}), 409
        db_users[email] = {"name": name, "email": email,
                           "password": _hash_pw(password)}
        with open(users_file, "w") as f:
            json.dump(db_users, f, indent=2)

    logger.info(f"New user registered: {email}")
    return jsonify({"success": True, "message": "Account created successfully"})


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    _init()
    data     = request.get_json(force=True) or {}
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"success": False, "error": "Email and password required"}), 400

    user = None
    users = _get_users_col()

    if users is not None:
        user = users.find_one({"email": email})
    else:
        import json, os
        users_file = "cache/users.json"
        if os.path.exists(users_file):
            with open(users_file) as f:
                db_users = json.load(f)
            user = db_users.get(email)

    if not user or not _check_pw(password, user["password"]):
        return jsonify({"success": False, "error": "Invalid email or password"}), 401

    session["user_email"] = email
    session["user_name"]  = user.get("name", email.split("@")[0].title())
    logger.info(f"User logged in: {email}")
    return jsonify({"success": True, "name": session["user_name"]})


@app.route("/profile")
def profile_page():
    if not _is_logged_in():
        return redirect(url_for("login_page"))
    return render_template("profile.html",
                           user_name=session.get("user_name", "User"),
                           user_email=session.get("user_email", ""))


@app.route("/api/auth/update-profile", methods=["POST"])
def api_update_profile():
    if not _is_logged_in():
        return jsonify({"success": False, "error": "Login required"}), 401
    _init()
    data  = request.get_json(force=True) or {}
    name  = data.get("name", "").strip()
    email = session["user_email"]

    if not name:
        return jsonify({"success": False, "error": "Name is required"}), 400

    users = _get_users_col()
    if users is not None:
        users.update_one({"email": email}, {"$set": {"name": name}})
    else:
        import json as _json
        users_file = "cache/users.json"
        if os.path.exists(users_file):
            with open(users_file) as f:
                db_users = _json.load(f)
            if email in db_users:
                db_users[email]["name"] = name
                with open(users_file, "w") as f:
                    _json.dump(db_users, f, indent=2)

    session["user_name"] = name
    return jsonify({"success": True})


@app.route("/api/auth/change-password", methods=["POST"])
def api_change_password():
    if not _is_logged_in():
        return jsonify({"success": False, "error": "Login required"}), 401
    _init()
    data         = request.get_json(force=True) or {}
    current_pwd  = data.get("current_password", "")
    new_pwd      = data.get("new_password", "")
    email        = session["user_email"]

    if not current_pwd or not new_pwd:
        return jsonify({"success": False, "error": "Both passwords required"}), 400
    if len(new_pwd) < 6:
        return jsonify({"success": False, "error": "Password must be at least 6 characters"}), 400

    users = _get_users_col()
    user  = None

    if users is not None:
        user = users.find_one({"email": email})
    else:
        import json as _json
        users_file = "cache/users.json"
        if os.path.exists(users_file):
            with open(users_file) as f:
                db_users = _json.load(f)
            user = db_users.get(email)

    if not user or not _check_pw(current_pwd, user["password"]):
        return jsonify({"success": False, "error": "Current password is incorrect"}), 401

    new_hash = _hash_pw(new_pwd)
    if users is not None:
        users.update_one({"email": email}, {"$set": {"password": new_hash}})
    else:
        import json as _json
        users_file = "cache/users.json"
        with open(users_file) as f:
            db_users = _json.load(f)
        db_users[email]["password"] = new_hash
        with open(users_file, "w") as f:
            _json.dump(db_users, f, indent=2)

    return jsonify({"success": True})
    if not _is_logged_in():
        return jsonify({"logged_in": False}), 401
    return jsonify({
        "logged_in": True,
        "email": session["user_email"],
        "name":  session["user_name"],
    })

# ── App API ──────────────────────────────────────────────────────────────

@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    if not _is_logged_in():
        return jsonify({"success": False, "error": "Login required"}), 401

    _init()
    body          = request.get_json(force=True) or {}
    product_input = body.get("product_input", "").strip()
    max_reviews   = int(body.get("max_reviews", 50))
    use_cache     = bool(body.get("use_cache", True))

    if not product_input:
        return jsonify({"success": False, "error": "product_input is required"}), 400

    try:
        if use_cache:
            cached = _db.get_cached_result(product_input)
            if cached:
                return jsonify({"success": True, "cached": True, "data": cached})

        display_name  = product_input
        product_image = None

        if _scraper._is_url(product_input):
            display_name = _scraper._extract_product_name_from_url(product_input)
            logger.info(f"URL slug name: '{display_name}'")

        reviews = _scraper.scrape_reviews(product_input, max_reviews)
        if not reviews:
            return jsonify({
                "success": False,
                "error": f"No reviews found for '{display_name}'. Try a shorter product name."
            }), 404

        for r in reviews:
            if r.get("product_image") and not product_image:
                product_image = r["product_image"]
            if r.get("real_product_title") and display_name == _scraper._extract_product_name_from_url(product_input):
                display_name = r["real_product_title"]
                logger.info(f"Using real product title: '{display_name[:60]}'")
                break

        processed = []
        for r in reviews:
            processed.append({
                "original_text":  r["text"],
                "processed_text": _prep.preprocess_text(r["text"]),
                "rating":         r.get("rating"),
                "source":         r.get("source", ""),
            })

        results = []
        for r in processed:
            s = _bert.predict_sentiment(r["processed_text"])
            results.append({**r, "sentiment": s["label"], "confidence": s["confidence"]})

        analysis = _agg.aggregate_sentiments(results, display_name)

        if product_image:
            analysis["product_image"] = product_image

        if use_cache:
            _db.cache_result(product_input, analysis)

        return jsonify({"success": True, "cached": False, "data": analysis})

    except Exception as e:
        logger.exception("Analysis failed")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/cache/stats")
def cache_stats():
    _init()
    return jsonify({"success": True, "data": _db.get_cache_stats()})


@app.route("/api/cache/clear", methods=["POST"])
def cache_clear():
    _init()
    body    = request.get_json(force=True) or {}
    product = body.get("product_input")
    ok      = _db.clear_cache(product)
    return jsonify({"success": ok})


@app.route("/api/model/info")
def model_info():
    _init()
    return jsonify({"success": True, "data": _bert.get_model_info()})


if __name__ == "__main__":
    _init()
    app.run(host="0.0.0.0", port=5000, debug=False)
