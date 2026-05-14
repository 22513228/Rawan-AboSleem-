from flask import Flask, render_template, request, redirect, url_for, session
import pickle
import numpy as np

app = Flask(__name__)
app.secret_key = "fraud_detection_secret_key_2024"

# ── Credentials ─────────────────────────────────────────────
USERNAME = "admin2"
PASSWORD = "admin1234"
# ────────────────────────────────────────────────────────────


with open("model.pkl", "rb") as f:
    data = pickle.load(f)
    model = data["model"]
    feature_names = data["features"]

TRANSLATIONS = {
    "en": {
        "app_title": "Credit Card Fraud Detection",
        "logout": "Logout",
        "predict": "Predict",
        "enter": "Enter",
        "login_title": "Login",
        "username_placeholder": "Enter Username",
        "password_placeholder": "Enter Password",
        "login_button": "Login",
        "login_error": "Incorrect username or password,Please try again.",
        "result_suspicious": "Warning: This transaction is suspicious⚠️",
        "result_safe": "The transaction is normal and safe✅",
        "font_smaller": "A-",
        "font_bigger": "A+",
        "font_reset": "Reset",
        "language_label": "Language",
    },
    "ar": {
        "app_title": "كشف الاحتيال في بطاقات الائتمان",
        "logout": "تسجيل الخروج",
        "predict": "تنبؤ",
        "enter": "أدخل",
        "login_title": "تسجيل الدخول",
        "username_placeholder": "أدخل اسم المستخدم",
        "password_placeholder": "أدخل كلمة المرور",
        "login_button": "دخول",
        "login_error": "اسم المستخدم أو كلمة المرور غير صحيحة، حاول مرة أخرى.",
        "result_suspicious": "تحذير: هذه المعاملة مشبوهة ⚠️",
        "result_safe": "المعاملة طبيعية وآمنة ✅",
        "font_smaller": "تصغير",
        "font_bigger": "تكبير",
        "font_reset": "إعادة",
        "language_label": "اللغة",
    },
}


def get_lang() -> str:
    lang = session.get("lang", "en")
    return lang if lang in TRANSLATIONS else "en"


def get_t(lang: str) -> dict:
    return TRANSLATIONS.get(lang, TRANSLATIONS["en"])


@app.route("/set_language", methods=["POST"])
def set_language():
    lang = request.form.get("lang", "en").lower()
    if lang not in TRANSLATIONS:
        lang = "en"
    session["lang"] = lang
    next_url = request.form.get("next") or url_for("home")
    return redirect(next_url)


@app.route("/")
def home():
    if "user" not in session:
        return redirect(url_for("login"))
    lang = get_lang()
    return render_template(
        "index.html",
        feature_names=feature_names,
        lang=lang,
        t=get_t(lang),
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    lang = get_lang()
    error = None
    if request.method == "POST":
        uname = request.form.get("username", "").strip()
        pwd   = request.form.get("password", "").strip()
        if uname == USERNAME and pwd == PASSWORD:
            session["user"] = uname
            return redirect(url_for("home"))
        else:
            error = get_t(lang)["login_error"]
    return render_template("login.html", error=error, lang=lang, t=get_t(lang))


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


@app.route("/predict", methods=["POST"])
def predict():
    if "user" not in session:
        return redirect(url_for("login"))
    lang = get_lang()
    t = get_t(lang)
    try:
        values = [float(request.form[feat]) for feat in feature_names]
        features = np.array(values).reshape(1, -1)
        prediction = model.predict(features)[0]
        if prediction == 1:
            result = t["result_suspicious"]

        else:
            result = t["result_safe"]
        return render_template(
            "index.html",
            feature_names=feature_names,
            prediction_text=result,
            lang=lang,
            t=t,
        )
    except Exception as e:
        return render_template(
            "index.html",
            feature_names=feature_names,
            prediction_text=f"Error: {str(e)}",
            lang=lang,
            t=t,
        )


if __name__ == "__main__":
    app.run(debug=True)
