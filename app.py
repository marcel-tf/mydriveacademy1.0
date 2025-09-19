import os
from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-change-me')

# --- DATABASE URL ---
db_url = os.environ.get("DATABASE_URL", "sqlite:///instance/mydrive.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Login
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# -------------------- Estructura del curso --------------------
LEVELS = [
    {"id": 1, "title": "Level 1: Driving Responsibilities", "lessons": [
        {"id": 1, "title": "Lesson 1: Introduction", "activity_count": 5},
        {"id": 2, "title": "Lesson 2: Safety Video", "activity_count": 5},
    ]},
    {"id": 2, "title": "Level 2: Vehicle Components and Systems", "lessons": [
        {"id": 1, "title": "Lesson 1: Systems Overview", "activity_count": 5},
        {"id": 2, "title": "Lesson 2: Systems Video", "activity_count": 5},
    ]},
    {"id": 3, "title": "Level 3: Urban and Rural Driving", "lessons": [
        {"id": 1, "title": "Lesson 1: City Basics", "activity_count": 5},
        {"id": 2, "title": "Lesson 2: Rural Roads Video", "activity_count": 5},
    ]},
]
TOTAL_LESSONS = sum(len(l["lessons"]) for l in LEVELS)

def lesson_activity_count(lid, sid):
    L = next(l for l in LEVELS if l['id'] == lid)
    S = next(s for s in L['lessons'] if s['id'] == sid)
    return S['activity_count']

# -------- Contenido por lección (incluye “slugs” para páginas de contenido) --------
def content_for(lid, sid):
    L = next(l for l in LEVELS if l["id"]==lid)
    S = next(s for s in L["lessons"] if s["id"]==sid)
    base_title = f'{L["title"]} — {S["title"]}'

    # Bannners y videos (puedes personalizarlos)
    banners = ["assets/banner1.jpg", "assets/banner2.jpg"]
    videos  = ["yJWzn4ynpBY", "yJWzn4ynpBY"]

    # Slugs para incluir páginas de contenido propias por lección
    slug_map = {
        (1,2): "l1s2",
        (2,1): "l2s1",
        (2,2): "l2s2",
        (3,1): "l3s1",
        (3,2): "l3s2",
    }
    slug = slug_map.get((lid, sid))  # None si es L1-S1

    return {
        "page_title": base_title,
        "banners": banners,
        "videos": videos,
        "slug": slug,  # si existe se usarán páginas de contenido propias
        # fallback para L1-S1 (o si no quieres usar includes)
        "texts": [
            f"{base_title}: core ideas, safe decision making and awareness.",
            f"{base_title}: practice tips, observation skills and managing risk."
        ]
    }

# -------------------- Modelos --------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, pw): self.password_hash = generate_password_hash(pw)
    def check_password(self, pw): return check_password_hash(self.password_hash, pw)

class ActivityProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True, nullable=False)
    level_id = db.Column(db.Integer, nullable=False)
    lesson_id = db.Column(db.Integer, nullable=False)
    activity_id = db.Column(db.Integer, nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint(
        'user_id','level_id','lesson_id','activity_id', name='uq_user_activity'
    ),)

class UserPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True, nullable=False)
    tts_on = db.Column(db.Boolean, default=False)
    tts_rate = db.Column(db.Float, default=1.0)
    high_contrast = db.Column(db.Boolean, default=False)

@login_manager.user_loader
def load_user(user_id): return User.query.get(int(user_id))

@app.context_processor
def inject_globals(): return {"LEVELS": LEVELS, "TOTAL_LESSONS": TOTAL_LESSONS}

# -------------------- Auth --------------------
@app.route('/')
def root(): return redirect(url_for('login'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        pw = request.form['password']
        if User.query.filter_by(email=email).first():
            return render_template('register.html', error='Email already in use')
        u = User(email=email); u.set_password(pw)
        db.session.add(u); db.session.commit(); login_user(u)
        return redirect(url_for('home'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        pw = request.form['password']
        u = User.query.filter_by(email=email).first()
        if not u or not u.check_password(pw):
            return render_template('login.html', error='Invalid credentials')
        login_user(u); return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# -------------------- Páginas --------------------
@app.route('/home')
@login_required
def home(): return render_template('index.html')

@app.route('/course')
@login_required
def course():
    open_level = int(request.args.get('level', 1))
    return render_template('course.html', open_level=open_level)

@app.route('/level/<int:level_id>')
@login_required
def open_level(level_id):
    return redirect(url_for('course', level=level_id))

# Resources (dropdown)
@app.route('/resources/flashcards')
@login_required
def resources_flashcards():
    return render_template('resources_flashcards.html')

@app.route('/resources/practice-test')
@login_required
def resources_practice_test():
    return render_template('resources_practice_test.html')

@app.route('/resources/glossary')
@login_required
def resources_glossary():
    return render_template('resources_glossary.html')

# Actividades
@app.route('/level/<int:level_id>/lesson/<int:lesson_id>/activity/<int:activity_id>')
@login_required
def activity(level_id, lesson_id, activity_id):
    C = content_for(level_id, lesson_id)

    # Texto (1,3) usan includes si hay slug; sino usan textos por defecto
    if activity_id in (1,3):
        idx = 0 if activity_id == 1 else 1
        return render_template(
            'activity_text.html',
            level_id=level_id, lesson_id=lesson_id, activity_id=activity_id,
            page_title=C["page_title"],
            content_slug=C["slug"],  # si existe se incluye content/<slug>_a1.html o _a3.html
            banner=C["banners"][idx],
            text_blocks=[C["texts"][idx]] if not C["slug"] else None
        )

    # Video (2,4) — video distinto si quieres (aquí mismo)
    if activity_id in (2,4):
        idx = 0 if activity_id == 2 else 1
        return render_template('activity_video.html',
                               level_id=level_id, lesson_id=lesson_id, activity_id=activity_id,
                               page_title=C["page_title"], video_id=C["videos"][idx])

    # Quiz (5)
    if activity_id == 5:
        return render_template('activity_quiz.html',
                               level_id=level_id, lesson_id=lesson_id, activity_id=activity_id,
                               page_title=C["page_title"])

    # Fallback
    return render_template('activity_text.html',
                           level_id=level_id, lesson_id=lesson_id, activity_id=activity_id,
                           page_title=C["page_title"], content_slug=None,
                           banner="assets/banner1.jpg",
                           text_blocks=C["texts"])

# -------------------- API Progreso --------------------
def acts_to_map(rows):
    return { f"{r.level_id}-{r.lesson_id}-{r.activity_id}": True for r in rows }

def compute_percent(rows):
    from collections import defaultdict
    done_by_lesson = defaultdict(int)
    for r in rows:
        done_by_lesson[(r.level_id, r.lesson_id)] += 1
    completed = 0
    for (lid, sid), n in done_by_lesson.items():
        if n >= lesson_activity_count(lid, sid):
            completed += 1
    return round(100 * completed / TOTAL_LESSONS) if TOTAL_LESSONS else 0

@app.route('/api/progress', methods=['GET'])
@login_required
def api_progress():
    rows = ActivityProgress.query.filter_by(user_id=current_user.id).all()
    return jsonify({"acts": acts_to_map(rows), "percent": compute_percent(rows)})

@app.route('/api/progress/complete', methods=['POST'])
@login_required
def api_progress_complete():
    data = request.get_json(force=True)
    lid, sid, aid = int(data['level_id']), int(data['lesson_id']), int(data['activity_id'])
    row = ActivityProgress.query.filter_by(
        user_id=current_user.id, level_id=lid, lesson_id=sid, activity_id=aid
    ).first()
    if not row:
        db.session.add(ActivityProgress(
            user_id=current_user.id, level_id=lid, lesson_id=sid, activity_id=aid
        ))
        db.session.commit()
    rows = ActivityProgress.query.filter_by(user_id=current_user.id).all()
    return jsonify({"ok": True, "acts": acts_to_map(rows), "percent": compute_percent(rows)})

@app.route('/api/progress/reset', methods=['POST'])
@login_required
def api_progress_reset():
    ActivityProgress.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return jsonify({"ok": True, "acts": {}, "percent": 0})

# -------------------- Run --------------------
@login_required
def _noop(): pass

@login_manager.user_loader
def _load(uid): return User.query.get(int(uid))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

@app.route("/healthz")
def healthz():
    return "ok", 200