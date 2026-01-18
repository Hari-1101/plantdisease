from flask import Flask, render_template, request, redirect, url_for, flash, session, make_response, jsonify, send_file
import mysql.connector
from mysql.connector import Error
import os
from werkzeug.utils import secure_filename
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
from io import BytesIO
from xhtml2pdf import pisa
from datetime import datetime
import uuid
import cv2  # ✅ for leaf validation
import re
import random

# Local chatbot responder (your rule-based responder)
from chatbot import get_response

# Your recommender helper function
from utils.recommender import get_treatment

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# ======== MODEL SETUP ========
MODEL_PATH = os.path.join(os.getcwd(), 'plant_disease_model.h5')
# load_model may raise if file missing; let the exception bubble up in that case
model = load_model(MODEL_PATH)

CLASS_NAMES = [
    'Apple___Apple_scab', 'Apple___Black_rot', 'Apple___Cedar_apple_rust', 'Apple___healthy',
    'Corn___Cercospora_leaf_spot Gray_leaf_spot', 'Corn___Common_rust', 'Corn___Northern_Leaf_Blight', 'Corn___healthy',
    'Grape___Black_rot', 'Grape___Esca_(Black_Measles)', 'Grape___Leaf_blight_(Isariopsis_Leaf_Spot)', 'Grape___healthy',
    'Potato___Early_blight', 'Potato___Late_blight', 'Potato___healthy',
    'Tomato___Bacterial_spot', 'Tomato___Early_blight', 'Tomato___Late_blight',
    'Tomato___Leaf_Mold', 'Tomato___Septoria_leaf_spot', 'Tomato___Spider_mites Two-spotted_spider_mite',
    'Tomato___Target_Spot', 'Tomato___Tomato_Yellow_Leaf_Curl_Virus', 'Tomato___Tomato_mosaic_virus', 'Tomato___healthy'
]

# A readable list of diseases for matching user text
READABLE_DISEASES = [c.replace("___", " - ").replace("_", " ") for c in CLASS_NAMES]

def predict_disease(img_path):
    """Run model prediction on image at img_path and return readable class + confidence."""
    img = image.load_img(img_path, target_size=(128, 128))
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0) / 255.0
    prediction = model.predict(img_array)[0]
    max_index = np.argmax(prediction)
    predicted_class = CLASS_NAMES[max_index]
    confidence = float(prediction[max_index]) * 100
    readable_class = predicted_class.replace("___", " - ").replace("_", " ")
    return readable_class, round(confidence, 2)

# ✅ Leaf check helper
def is_leaf_like(image_path):
    """Quick HSV green ratio check to see whether uploaded image looks like a leaf."""
    img = cv2.imread(image_path)
    if img is None:
        return False
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_green = np.array([25, 40, 40])
    upper_green = np.array([90, 255, 255])
    mask = cv2.inRange(hsv, lower_green, upper_green)
    green_pixels = cv2.countNonZero(mask)
    total_pixels = img.shape[0] * img.shape[1]
    # Avoid division by zero
    if total_pixels == 0:
        return False
    green_ratio = green_pixels / total_pixels
    return green_ratio > 0.10

# ======== DATABASE FUNCTIONS ========
def create_connection():
    """Create and return a MySQL connection (or None on error)."""
    try:
        return mysql.connector.connect(
            host='localhost',
            database='plant_disease_db',
            user='root',
            password=''
        )
    except Error as e:
        print(f"❌ Database connection error: {e}")
        return None

def email_exists(email):
    """Return True if email exists in users table, False otherwise."""
    connection = None
    cursor = None
    try:
        connection = create_connection()
        if not connection:
            # If we can't connect, return True to prevent duplicate registration attempts (safer choice).
            return True
        cursor = connection.cursor()
        cursor.execute("SELECT 1 FROM users WHERE email = %s LIMIT 1", (email,))
        result = cursor.fetchone()
        return result is not None
    except Error as e:
        print(f"❌ Error checking email: {e}")
        # When in doubt, return True to prevent registration with uncertain DB state.
        return True
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

def add_user(name, age, email, password):
    """Add a new user to users table. Return True on success, False on error."""
    connection = None
    cursor = None
    try:
        connection = create_connection()
        if connection is None:
            return False
        cursor = connection.cursor()
        query = "INSERT INTO users (name, age, email, password) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (name, age, email, password))
        connection.commit()
        return True
    except Error as e:
        print(f"❌ Error inserting user: {e}")
        return False
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

# ======== ROUTES ========

@app.route('/')
def home():
    # your home page: expected to extend base.html
    return render_template('home.html', lang=session.get('lang', 'en'))

@app.route('/set_language/<lang>')
def set_language(lang):
    if lang in ['en', 'my']:
        session['lang'] = lang
    return redirect(url_for('home'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        age = (request.form.get('age') or '').strip()
        email = (request.form.get('email') or '').strip()
        password = request.form.get('password') or ''

        if not all([name, age, email, password]):
            flash("⚠️ Please fill all fields.", "warning")
            return redirect(url_for('register'))

        if email_exists(email):
            flash("⚠️ Email already registered. Please use another.", "danger")
            return redirect(url_for('register'))

        if add_user(name, age, email, password):
            flash("🎉 Registration successful!", "success")
            return redirect(url_for('login'))
        else:
            flash("❌ Registration failed. Please try again.", "danger")

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip()
        password = request.form.get('password') or ''

        connection = None
        cursor = None
        try:
            connection = create_connection()
            if not connection:
                flash("❌ Cannot connect to database.", "danger")
                return redirect(url_for('login'))

            cursor = connection.cursor()
            cursor.execute("SELECT id, name, age, email, password FROM users WHERE email = %s", (email,))
            row = cursor.fetchone()

            # row layout depends on your DB; earlier code used user[3] as email etc.
            # we will handle both possibilities safely:
            if row:
                # If password stored plainly, compare directly (existing code used plain text).
                # If you later implement hashing, change this logic accordingly.
                stored_password = None
                user_email = None
                user_name = None
                user_age = None
                user_id = None

                # try tuple/list layout
                try:
                    # If query selected id,name,age,email,password -> index mapping:
                    # id=0,name=1,age=2,email=3,password=4
                    user_id = row[0]
                    user_name = row[1]
                    user_age = row[2]
                    user_email = row[3]
                    stored_password = row[4]
                except Exception:
                    # If cursor returns a dict-like (depending on connector), try dictionary access
                    try:
                        user_id = row.get('id')
                        user_name = row.get('name') or row.get('username')
                        user_age = row.get('age')
                        user_email = row.get('email')
                        stored_password = row.get('password')
                    except Exception:
                        pass

                # Compare passwords (note: current DB seems to store plain text password)
                if stored_password is not None and stored_password == password:
                    # login success
                    session['email'] = user_email
                    session['name'] = user_name
                    session['username'] = user_name  # dashboard templates expect this
                    session['age'] = user_age
                    session['user_id'] = user_id
                    flash("✅ Login successful!", "success")
                    return redirect(url_for('dashboard'))
                else:
                    flash("❌ Invalid credentials. Try again.", "danger")
            else:
                flash("❌ Invalid credentials. Try again.", "danger")
        except Error as e:
            print(f"❌ Error during login: {e}")
            flash("❌ Login error. Try again later.", "danger")
        finally:
            try:
                if cursor:
                    cursor.close()
                if connection and connection.is_connected():
                    connection.close()
            except:
                pass

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'email' not in session:
        return redirect(url_for('login'))

    # Build the history structure expected by your dashboard template
    connection = None
    cursor = None
    history = []
    try:
        connection = create_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT image_path, disease, confidence, date_time
                FROM diagnosis_history
                WHERE email = %s
                ORDER BY date_time DESC
            """, (session['email'],))
            rows = cursor.fetchall()

            for row in rows:
                image_path = row.get('image_path') or ''
                # Extract just the filename for template
                image_filename = os.path.basename(image_path) if image_path else ''
                history.append({
                    "image_filename": image_filename,
                    "disease": row.get('disease'),
                    "confidence": row.get('confidence'),
                    "timestamp": row.get('date_time')  # used as record.timestamp in template
                })
    except Error as e:
        print(f"❌ Error loading dashboard history: {e}")
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

    return render_template('dashboard.html', history=history)

@app.route('/scan_leaf', methods=['GET', 'POST'])
def scan_leaf():
    if 'email' not in session:
        return redirect(url_for('login'))

    prediction = None
    filename = None
    confidence = None

    if request.method == 'POST':
        file = request.files.get('leaf_image')
        if file and file.filename:
            filename = secure_filename(file.filename)
            upload_folder = os.path.join('static', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            filepath = os.path.join(upload_folder, filename)
            file.save(filepath)

            # ✅ Leaf check
            if not is_leaf_like(filepath):
                flash("❌ The uploaded image does not appear to be a plant leaf. Please upload a valid leaf image.", "danger")
                return redirect(request.url)

            prediction, confidence = predict_disease(filepath)
            session['prediction'] = prediction
            session['confidence'] = confidence

            connection = None
            cursor = None
            try:
                connection = create_connection()
                if connection:
                    cursor = connection.cursor()
                    cursor.execute("""
                        INSERT INTO diagnosis_history (email, image_path, disease, confidence, date_time)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (session['email'], filepath, prediction, confidence, datetime.now()))
                    connection.commit()
            except Error as e:
                print(f"❌ Error saving history: {e}")
            finally:
                try:
                    if cursor:
                        cursor.close()
                    if connection and connection.is_connected():
                        connection.close()
                except:
                    pass

    return render_template(
        'scan_leaf.html',
        prediction=prediction,
        confidence=confidence,
        filename=filename,
        diagnosis_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )

@app.route('/treatment')
def treatment():
    if 'prediction' not in session:
        flash("⚠️ No disease detected.", "warning")
        return redirect(url_for('scan_leaf'))

    disease = session['prediction']
    treatment_info = get_treatment(disease)
    return render_template('treatment.html', disease=disease, treatment=treatment_info)

@app.route('/resources')
def resources():
    """
    Route used by dashboard.html:  url_for('resources')
    Ensure you have templates/resources.html available.
    """
    return render_template('resources.html')

@app.route('/download_pdf')
def download_pdf():
    if 'prediction' not in session:
        flash("⚠️ No prediction found.", "warning")
        return redirect(url_for('scan_leaf'))

    disease = session['prediction']
    confidence = session.get('confidence')
    treatment_info = get_treatment(disease)

    html = render_template('pdf_template.html', disease=disease, treatment=treatment_info, confidence=confidence)

    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)

    if not pdf.err:
        response = make_response(result.getvalue())
        response.headers["Content-Type"] = "application/pdf"
        response.headers["Content-Disposition"] = f"attachment; filename={disease}_report.pdf"
        return response
    else:
        flash("❌ Error generating PDF.", "danger")
        return redirect(url_for('treatment'))

@app.route('/history')
def history():
    if 'email' not in session:
        return redirect(url_for('login'))

    connection = None
    cursor = None
    records = []
    try:
        connection = create_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM diagnosis_history WHERE email = %s ORDER BY date_time DESC", (session['email'],))
            records = cursor.fetchall()
    except Error as e:
        print(f"❌ Error fetching history: {e}")
        records = []
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

    return render_template('history.html', records=records)

@app.route('/profile')
def profile():
    if 'email' not in session:
        return redirect(url_for('login'))

    connection = None
    cursor = None
    profile_pic = 'default-avatar.png'
    try:
        connection = create_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE email = %s", (session['email'],))
            user = cursor.fetchone()
            profile_pic = user['profile_pic'] if user and user.get('profile_pic') else 'default-avatar.png'
    except Exception as e:
        print(f"⚠️ profile() fallback: {e}")
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

    return render_template(
        'view_profile.html',
        name=session.get('name'),
        email=session.get('email'),
        age=session.get('age'),
        profile_pic=profile_pic
    )

@app.route('/upload_profile_pic', methods=['POST'])
def upload_profile_pic():
    if 'email' not in session:
        return redirect(url_for('login'))

    file = request.files.get('profile_image')
    if file and file.filename:
        ext = file.filename.rsplit('.', 1)[-1].lower()
        unique_filename = f"{uuid.uuid4().hex}_{int(datetime.now().timestamp())}.{ext}"

        upload_folder = os.path.join('static', 'profile_pics')
        os.makedirs(upload_folder, exist_ok=True)
        filepath = os.path.join(upload_folder, unique_filename)
        file.save(filepath)

        connection = None
        cursor = None
        try:
            connection = create_connection()
            if connection:
                cursor = connection.cursor()
                cursor.execute("UPDATE users SET profile_pic = %s WHERE email = %s", (unique_filename, session['email']))
                connection.commit()
        except Error as e:
            print(f"❌ Error saving profile pic: {e}")
        finally:
            try:
                if cursor:
                    cursor.close()
                if connection and connection.is_connected():
                    connection.close()
            except:
                pass

        session['profile_pic'] = unique_filename

    return redirect(url_for('profile'))

@app.route('/logout')
def logout():
    session.clear()
    flash("👋 Logged out successfully.", "success")
    return redirect(url_for('login'))

# ======== ADMIN FUNCTIONS ========

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username') or ''
        password = request.form.get('password') or ''

        if username == 'admin' and password == 'admin123':
            session['admin'] = username
            return redirect(url_for('admin_dashboard'))
        else:
            flash("❌ Invalid admin credentials", "danger")
            return redirect(url_for('admin_login'))

    return render_template('admin_login.html')

@app.route('/admin_logout')
def admin_logout():
    session.pop('admin', None)
    flash("👋 Admin logged out.", "success")
    return redirect(url_for('admin_login'))

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    connection = None
    cursor = None
    try:
        connection = create_connection()
        if not connection:
            raise Error("No DB connection")

        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) as total FROM users")
        total_users = cursor.fetchone()['total']

        cursor.execute("SELECT COUNT(*) as total FROM diagnosis_history")
        total_scans = cursor.fetchone()['total']

        cursor.execute("SELECT disease, COUNT(*) as count FROM diagnosis_history GROUP BY disease ORDER BY count DESC LIMIT 5")
        top_diseases = cursor.fetchall()

        cursor.execute("SELECT DATE_FORMAT(date_time, '%Y-%m') as month, COUNT(*) as scans FROM diagnosis_history GROUP BY month ORDER BY month")
        scans_per_month = cursor.fetchall()

        # If users table has created_at; otherwise, fall back with zeros.
        try:
            cursor.execute("SELECT DATE_FORMAT(created_at, '%Y-%m') as month, COUNT(*) as new_users FROM users GROUP BY month ORDER BY month")
            users_per_month = cursor.fetchall()
        except:
            users_per_month = []

        cursor.execute("SELECT email, COUNT(*) as scans FROM diagnosis_history GROUP BY email ORDER BY scans DESC LIMIT 5")
        active_users = cursor.fetchall()

        # Optional aggregations
        try:
            cursor.execute("""
                SELECT
                  CASE
                    WHEN disease LIKE 'Apple%%' THEN 'Apple'
                    WHEN disease LIKE 'Tomato%%' THEN 'Tomato'
                    WHEN disease LIKE 'Potato%%' THEN 'Potato'
                    WHEN disease LIKE 'Grape%%' THEN 'Grape'
                    WHEN disease LIKE 'Corn%%' THEN 'Corn'
                    ELSE 'Other'
                  END as category,
                  COUNT(*) as count
                FROM diagnosis_history
                GROUP BY category
            """)
            disease_categories = cursor.fetchall()
        except:
            disease_categories = []

        try:
            cursor.execute("""
                SELECT
                  DATE_FORMAT(date_time, '%Y-%m') as month,
                  ROUND(AVG(confidence),2) as accuracy
                FROM diagnosis_history
                GROUP BY month
                ORDER BY month
            """)
            accuracy_per_month = cursor.fetchall()
        except:
            accuracy_per_month = []

        try:
            cursor.execute("""
                SELECT
                  SUBSTRING_INDEX(disease, ' - ', 1) as species,
                  COUNT(*) as count
                FROM diagnosis_history
                GROUP BY species
                ORDER BY count DESC
                LIMIT 5
            """)
            top_species = cursor.fetchall()
        except:
            top_species = []

        scan_locations = []

    except Error as e:
        print(f"❌ Admin dashboard error: {e}")
        total_users = total_scans = 0
        top_diseases = scans_per_month = users_per_month = active_users = []
        disease_categories = accuracy_per_month = top_species = []
        scan_locations = []
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

    return render_template(
        'admin_dashboard.html',
        total_users=total_users,
        total_scans=total_scans,
        top_diseases=top_diseases,
        scans_per_month=scans_per_month,
        users_per_month=users_per_month,
        active_users=active_users,
        disease_categories=disease_categories,
        accuracy_per_month=accuracy_per_month,
        top_species=top_species,
        scan_locations=scan_locations
    )

@app.route('/admin_scans')
def admin_scans():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    connection = None
    cursor = None
    scans = []
    try:
        connection = create_connection()
        if connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM diagnosis_history ORDER BY date_time DESC")
            scans = cursor.fetchall()
    except Error as e:
        print(f"❌ Admin scans error: {e}")
        scans = []
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

    return render_template('admin_scans.html', scans=scans)

# =========================
#    CHATBOT (Phase 1)
# =========================

# (Optional) persist chat messages
def save_chat_message(email, role, message):
    connection = None
    cursor = None
    try:
        connection = create_connection()
        if not connection:
            return
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(255),
                role ENUM('user','bot') NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute(
            "INSERT INTO chat_messages (email, role, message) VALUES (%s, %s, %s)",
            (email, role, message)
        )
        connection.commit()
    except Error as e:
        print(f"❌ save_chat_message error: {e}")
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

def latest_scan_for(email):
    connection = None
    cursor = None
    try:
        connection = create_connection()
        if not connection:
            return None
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT disease, confidence, date_time, image_path
            FROM diagnosis_history
            WHERE email = %s
            ORDER BY date_time DESC
            LIMIT 1
        """, (email,))
        row = cursor.fetchone()
        return row
    except Error as e:
        print(f"❌ latest_scan_for error: {e}")
        return None
    finally:
        try:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()
        except:
            pass

def normalize_text(s: str) -> str:
    return re.sub(r'[^a-z0-9\s\-]', ' ', s.lower()).strip()

def find_disease_in_text(text: str):
    norm = normalize_text(text)
    # try exact-ish contains over readable disease list
    for rd in READABLE_DISEASES:
        if normalize_text(rd) in norm:
            return rd
    # try loose match: look for crop names + common tokens
    crops = ['apple','tomato','potato','grape','corn','maize']
    tokens = ['blight','rust','mold','spot','mite','virus','scab','curl']
    if any(c in norm for c in crops) and any(t in norm for t in tokens):
        # attempt the best approximate by substring
        candidates = [rd for rd in READABLE_DISEASES if any(w in normalize_text(rd) for w in tokens)]
        for c in candidates:
            if any(w in norm for w in normalize_text(c).split()):
                return c
    return None

HELP_TEXT = (
    "I can help with:\n"
    "• Show your last scan → type: last scan\n"
    "• Treatments → e.g., treatment for Tomato Late blight\n"
    "• Download report → download report\n"
    "• Open your scan history → history\n"
    "• What to do next after a scan\n"
)

GREETINGS = ["hi", "hello", "hey", "good morning", "good evening", "good afternoon"]

def generate_reply(user_text: str, email: str):
    text = normalize_text(user_text)

    # Greeting
    if any(text.startswith(g) or g in text.split() for g in GREETINGS):
        name = session.get('name', '')
        return f"Hello {name}! 🌱 How can I help? (Try: 'last scan', 'treatment for tomato leaf blight', or 'download report')"

    # Help / how to
    if re.search(r'\b(help|how to|what can you do|usage|guide)\b', text):
        return HELP_TEXT

    # Last scan
    if re.search(r'\b(last scan|recent scan|last result|my last|previous scan)\b', text):
        row = latest_scan_for(email)
        if not row:
            return "I couldn't find any scans yet. Try uploading a leaf photo in **Scan Leaf**."
        dt = row['date_time'].strftime('%Y-%m-%d %H:%M')
        return f"Your last scan ({dt}):\n• Disease: {row['disease']}\n• Confidence: {row['confidence']}%\nWant treatment? Type: treatment for {row['disease']}"

    # Download report
    if "download report" in text or "pdf" in text:
        if 'prediction' in session:
            return "Sure! Click **Download PDF** on the results page, or open /treatment and use the 'Download Report' button."
        else:
            return "No active report yet. Do a scan first in the **Scan Leaf** page."

    # History
    if re.search(r'\b(history|my scans|previous results)\b', text):
        return "Opening your history… Click **History** in the menu, or go to `/history`."

    # Treatment intent
    if "treatment" in text or "cure" in text or "fix" in text or "remedy" in text:
        disease_mention = find_disease_in_text(user_text)
        if not disease_mention:
            # If they already have a prediction in session, offer that
            if 'prediction' in session:
                disease_mention = session['prediction']
        if disease_mention:
            info = get_treatment(disease_mention)  # your existing recommender
            if isinstance(info, dict):
                lines = []
                if info.get('cause'):      lines.append(f"Cause: {info['cause']}")
                if info.get('treatment'):  lines.append(f"Treatment: {info['treatment']}")
                if info.get('fertilizer'): lines.append(f"Fertilizer: {info['fertilizer']}")
                if info.get('medicine'):   lines.append(f"Medicine: {info['medicine']}")
                if not lines:              lines = ["No detailed info available yet."]
                return f"**{disease_mention}**\n" + "\n".join(f"• {l}" for l in lines)
            else:
                return f"Here’s what I found for **{disease_mention}**:\n{info}"
        else:
            return "Which disease should I check? Try: *treatment for Tomato Late blight*."

    # Prevention quick intent
    if "prevent" in text or "prevention" in text:
        disease_mention = find_disease_in_text(user_text)
        if disease_mention:
            return f"General prevention tips for **{disease_mention}**:\n• Remove infected leaves early\n• Use resistant varieties if available\n• Improve airflow (proper spacing)\n• Avoid overhead watering\n• Rotate crops yearly"
        return "For prevention advice, tell me the crop/disease, e.g., *prevent tomato leaf mold*."

    # Fallback
    examples = [
        "last scan",
        "treatment for Tomato Late blight",
        "how to use",
        "download report",
        "history"
    ]
    return "Hmm, I didn’t get that. Try: " + ", ".join(examples)

@app.route('/chatbot', methods=['POST'])
def chatbot():
    if 'email' not in session:
        return jsonify({"reply": "Please log in to use the assistant."})

    data = request.get_json(silent=True) or {}
    user_message = (data.get('message') or "").strip()
    if not user_message:
        return jsonify({"reply": "Please type a message."})

    email = session['email']
    save_chat_message(email, 'user', user_message)

    bot_reply = generate_reply(user_message, email)
    save_chat_message(email, 'bot', bot_reply)

    # Optional quick suggestions
    suggestions = [
        "last scan",
        "treatment for Tomato Late blight",
        "download report",
        "history",
        "help"
    ]
    return jsonify({"reply": bot_reply, "suggestions": suggestions})

@app.route('/chatbot/respond', methods=['POST'])
def chatbot_respond():
    # Accept JSON or form-encoded input
    msg = ""
    if request.is_json:
        msg = (request.json.get('message') or "").strip()
    else:
        msg = (request.form.get('message') or "").strip()

    reply = get_response(msg)
    return jsonify({"reply": reply})

if __name__ == '__main__':
    # Ensure upload folders exist so file saving won't fail
    try:
        os.makedirs(os.path.join('static', 'uploads'), exist_ok=True)
        os.makedirs(os.path.join('static', 'profile_pics'), exist_ok=True)
        os.makedirs(os.path.join('static', 'reports'), exist_ok=True)
    except Exception as e:
        print(f"⚠️ Could not create upload folders: {e}")

    app.run(debug=True)
