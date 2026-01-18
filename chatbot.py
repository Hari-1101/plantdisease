# chatbot.py
# Phase-1 rule-based responder with robust matching

from difflib import SequenceMatcher
import re

FALLBACK = (
    "I'm not sure about that yet. Try asking:\n"
    "• How does your system work?\n"
    "• What plants are supported?\n"
    "• How do I scan a leaf?\n"
    "• Treatment for leaf spot\n"
)

def _normalize(text: str) -> str:
    text = (text or "").lower().strip()
    # remove punctuation and extra spaces
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text

# --- Knowledge base (triggers -> response) ---
# Add as many paraphrases as you like; matching is fuzzy
KB = {
    # greetings
    ("hi", "hello", "hey", "hai", "good morning", "good evening", "good afternoon"):
        "Hello! 👋 I’m your AI Plant Doctor. Ask me about scanning leaves, supported crops, accuracy, or treatments.",

    # how system works
    ("how does your system work", "how your system works", "how it works", "explain your process",
     "how do you work", "how does this work", "how the app works", "workflow", "explain system"):
        ("Our system uses a convolutional neural network (CNN). "
         "You upload a clear photo of a leaf → the model classifies the disease → "
         "we show confidence, treatment tips, and you can download a PDF report."),

    # supported plants
    ("what plants are supported", "supported crops", "which plants you support",
     "what crops can i scan", "supported species", "which crops are available", "list of crops"):
        "Currently supported crops: Apple, Corn, Grape, Potato, and Tomato. 🍎🌽🍇🥔🍅",

    # accuracy / model
    ("how accurate is the model", "model accuracy", "accuracy", "how good is your accuracy", 
     "is the system reliable", "is your detection precise"):
        "Our model typically achieves 90–99% accuracy on test data. Real-world results vary by photo quality and lighting.",

    ("what ai model is used", "what model do you use", "which algorithm", "cnn model", "what deep learning model"):
        "We use a CNN trained on the PlantVillage dataset variants and fine-tuned for your classes.",

    ("what is cnn", "explain cnn", "what is a convolutional neural network", "cnn meaning", "cnn definition"):
        "A CNN is a deep-learning model that learns visual patterns (edges, textures, shapes) to classify images like leaves.",

    # how to scan
    ("how do i scan a leaf", "how to scan", "how to use", "how do i use the app", "how to check plant disease", "scan instruction"):
        ("Go to Scan Leaf → upload a clear, well-lit photo of a single leaf on a plain background. "
         "Avoid blur and strong shadows for best results."),

    ("can i use mobile to scan", "can i use phone", "mobile camera", "can i use smartphone", "does mobile work"):
        "Yes! A clear mobile photo works great. Just ensure good lighting and focus on a single leaf.",

    # privacy
    ("is my data stored", "do you store my data", "privacy", "data privacy", "is my scan saved", "what happens to my data"):
        "We store your diagnosis history (image path, disease, confidence, timestamp) so you can review it later.",

    # treatments (examples)
    ("treatment leaf spot", "how to treat leaf spot", "leaf spot treatment", "leaf spot cure"):
        ("General leaf spot tips: remove infected leaves, avoid overhead watering, improve airflow, "
         "and consider a labeled fungicide if allowed in your region."),

    ("treatment powdery mildew", "how to treat powdery mildew", "powdery mildew cure", "powdery mildew solution"):
        ("Powdery mildew: prune crowded areas, increase airflow, avoid wetting foliage late in the day, "
         "and consider sulfur or potassium bicarbonate where permitted."),

    # --- New FAQs ---
    # account / login
    ("how do i register", "how to sign up", "create account", "make new account"):
        "Click on Register, fill in your details, and create a username/password to access the system.",

    ("how to login", "how do i sign in", "login help", "cannot login"):
        "Go to the Login page, enter your username and password. If you forgot it, reset your password.",

    ("forgot password", "reset password", "recover password"):
        "Currently password reset is manual. Please contact support if you lose your password.",

    # diagnosis results
    ("what does confidence mean", "confidence score meaning", "accuracy percentage meaning"):
        "The confidence score shows how sure the model is. High (80–100%) is reliable. Medium (50–79%) means check again. Low (<50%) means the photo may be unclear.",

    ("can the system misclassify", "wrong diagnosis", "false result", "is it always right"):
        "Like any AI, it may misclassify, especially with blurry or shadowed images. Always double-check with expert advice.",

    ("can i download report", "download diagnosis", "pdf report", "how to get report"):
        "Yes! After scanning, you can download a PDF report of your result including disease name, confidence, and treatment.",

    ("can i share results", "share diagnosis", "send report"):
        "You can share the downloaded PDF report with farmers, agronomists, or friends easily.",

    # performance
    ("how fast is the scan", "how long does it take", "scan time", "speed of diagnosis"):
        "Most scans take only 2–5 seconds depending on your internet connection.",

    ("do i need internet", "offline mode", "can i use without internet"):
        "Yes, internet is required since the model runs on the server.",

    # troubleshooting
    ("scan not working", "upload error", "cannot upload photo", "error during scan"):
        "Make sure your photo is less than 5MB, in JPG/PNG format, and well-lit. If issues persist, restart and try again.",

    ("photo requirements", "image quality", "best photo tips", "how should photo look"):
        "Tips: single leaf, clear background, good lighting, avoid blur, avoid multiple leaves overlapping.",

    # expansion
    ("will you add more crops", "future updates", "new plants supported"):
        "Yes, more crops will be added in future versions. Common requests include rice, wheat, and soybean.",

    ("who can use this system", "target users", "who benefits"):
        "This system is useful for farmers, agronomists, students, and researchers interested in plant health.",

    ("is it free", "pricing", "do i have to pay", "cost of using"):
        "Currently, the system is free to use for registered users. Future premium features may include advanced analytics.",

    ("language support", "available languages", "multi-language"):
        "At the moment, English is supported. Future updates will include multiple language options for farmers worldwide.",

    ("contact support", "help", "need assistance", "customer service"):
        "You can reach out via the Contact page or email support@plantdoctor.ai for help.",
}

# Build a flat index for quick exact lookups
INDEX = {}
for triggers, reply in KB.items():
    for t in triggers:
        INDEX[_normalize(t)] = reply

def _best_fuzzy_match(user_norm: str, min_ratio: float = 0.72):
    best_ratio = 0.0
    best_reply = None
    for trigger_norm, reply in INDEX.items():
        r = SequenceMatcher(None, user_norm, trigger_norm).ratio()
        if r > best_ratio:
            best_ratio, best_reply = r, reply
    return best_reply if best_ratio >= min_ratio else None

def get_response(message: str) -> str:
    user_norm = _normalize(message)
    if not user_norm:
        return "Please type a question (e.g., “How does your system work?”)."

    # 1) Exact match
    if user_norm in INDEX:
        return INDEX[user_norm]

    # 2) Substring match (user contains a whole trigger or vice-versa)
    for trigger_norm, reply in INDEX.items():
        if trigger_norm in user_norm or user_norm in trigger_norm:
            return reply

    # 3) Fuzzy match
    fuzzy = _best_fuzzy_match(user_norm)
    if fuzzy:
        return fuzzy

    return FALLBACK
