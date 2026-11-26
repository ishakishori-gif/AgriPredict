
from flask import (
    Flask, render_template, request, send_file
)
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet


app = Flask(__name__)
app.secret_key = "agripredict-local-secret-key"

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "crop_model.pkl"

# --------------------------------------------------
# LOAD TRAINED ML MODEL
# --------------------------------------------------

try:
    model = joblib.load(MODEL_PATH)
    print("AgriPredict model loaded successfully!")
except Exception as e:
    model = None
    print("Error loading crop model:", e)


# --------------------------------------------------
# MODEL INPUT FEATURES
# --------------------------------------------------

FEATURES = [
    "N", "P", "K", "temperature",
    "humidity", "ph", "rainfall"
]


# --------------------------------------------------
# SOIL ANALYSIS HELPER
# --------------------------------------------------

def analyze_soil(nitrogen, phosphorus, potassium, ph):

    if ph < 6.5:
        ph_status = "Acidic"
        ph_advice = (
            "The soil is acidic. Consider a laboratory test "
            "before applying lime or other amendments."
        )

    elif ph <= 7.5:
        ph_status = "Near Neutral"
        ph_advice = (
            "The soil pH is near neutral, a range suitable "
            "for many crops."
        )

    else:
        ph_status = "Alkaline"
        ph_advice = (
            "The soil is alkaline. Check soil test results "
            "before choosing any pH correction treatment."
        )

    return {
        "nitrogen": nitrogen,
        "phosphorus": phosphorus,
        "potassium": potassium,
        "ph": ph,
        "ph_status": ph_status,
        "ph_advice": ph_advice,

        "nutrient_note": (
            "NPK levels cannot be classified as low, medium "
            "or high because the measurement units and "
            "laboratory method are unknown."
        ),

        "recommendations": [
            "Get a laboratory soil test to confirm NPK levels.",
            "Use fertilizer according to the soil test report.",
            "Add compost or well-decomposed organic matter "
            "where appropriate.",
            "Avoid applying lime or sulphur without checking "
            "the soil test recommendation."
        ]
    }


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("overview.html")


# --------------------------------------------------
# SOIL INTELLIGENCE PAGE
# --------------------------------------------------

@app.route("/soil", methods=["GET", "POST"])
def soil():

    soil_result = None
    error = None

    if request.method == "POST":

        try:
            nitrogen = float(request.form["nitrogen"])
            phosphorus = float(request.form["phosphorus"])
            potassium = float(request.form["potassium"])
            ph = float(request.form["ph"])

            values = [nitrogen, phosphorus, potassium, ph]

            if not all(np.isfinite(v) for v in values):
                raise ValueError("Please enter valid numbers.")

            if min(nitrogen, phosphorus, potassium) < 0:
                raise ValueError(
                    "Nutrient values cannot be negative."
                )

            if not 0 <= ph <= 14:
                raise ValueError(
                    "Soil pH must be between 0 and 14."
                )

            soil_result = analyze_soil(
                nitrogen, phosphorus, potassium, ph
            )

        except (ValueError, KeyError) as e:
            error = str(e) or "Please enter valid soil values."

    return render_template(
        "soil.html",
        soil_result=soil_result,
        error=error
    )


# --------------------------------------------------
# DOWNLOAD SOIL ANALYSIS PDF
# --------------------------------------------------

@app.route("/soil/report", methods=["GET"])
def soil_report():

    try:
        nitrogen = float(request.args.get("nitrogen", ""))
        phosphorus = float(request.args.get("phosphorus", ""))
        potassium = float(request.args.get("potassium", ""))
        ph = float(request.args.get("ph", ""))

        values = [nitrogen, phosphorus, potassium, ph]

        if not all(np.isfinite(v) for v in values):
            raise ValueError("Invalid values.")

        if min(nitrogen, phosphorus, potassium) < 0:
            raise ValueError("NPK values cannot be negative.")

        if not 0 <= ph <= 14:
            raise ValueError("Invalid pH value.")

        result = analyze_soil(
            nitrogen, phosphorus, potassium, ph
        )

        buffer = BytesIO()

        pdf = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            title="AgriPredict Soil Analysis Report"
        )

        styles = getSampleStyleSheet()
        content = []

        content.append(Paragraph(
            "AgriPredict - Soil Analysis Report",
            styles["Title"]
        ))

        content.append(Spacer(1, 20))

        content.append(Paragraph(
            "Submitted Soil Values",
            styles["Heading2"]
        ))

        for label, value in [
            ("Nitrogen", nitrogen),
            ("Phosphorus", phosphorus),
            ("Potassium", potassium),
            ("Soil pH", ph)
        ]:
            unit = "" if label == "Soil pH" else " (unit not specified)"
            content.append(Paragraph(
                f"{label}: {value}{unit}",
                styles["BodyText"]
            ))
            content.append(Spacer(1, 6))

        content.append(Spacer(1, 15))

        content.append(Paragraph(
            "Soil pH Assessment",
            styles["Heading2"]
        ))

        content.append(Paragraph(
            f"Status: {result['ph_status']}",
            styles["BodyText"]
        ))

        content.append(Paragraph(
            result["ph_advice"],
            styles["BodyText"]
        ))

        content.append(Spacer(1, 15))

        content.append(Paragraph(
            "Nutrient Assessment",
            styles["Heading2"]
        ))

        content.append(Paragraph(
            result["nutrient_note"],
            styles["BodyText"]
        ))

        content.append(Spacer(1, 15))

        content.append(Paragraph(
            "Recommendations",
            styles["Heading2"]
        ))

        for item in result["recommendations"]:
            content.append(Paragraph(
                "- " + item,
                styles["BodyText"]
            ))
            content.append(Spacer(1, 7))

        content.append(Spacer(1, 15))

        content.append(Paragraph(
            "Note: This is a preliminary assessment, not a "
            "substitute for laboratory soil testing.",
            styles["Italic"]
        ))

        pdf.build(content)
        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name="AgriPredict_Soil_Report.pdf",
            mimetype="application/pdf"
        )

    except (ValueError, TypeError):
        return (
            "Invalid soil values. Please submit the soil form again.",
            400
        )


# --------------------------------------------------
# CROP RECOMMENDATION PAGE
# --------------------------------------------------

@app.route("/recommend")
def recommend():
    return render_template("recommend.html")


# --------------------------------------------------
# CROP PREDICTION
# --------------------------------------------------

@app.route("/predict", methods=["POST"])
def predict():

    if model is None:
        return render_template(
            "recommend.html",
            error="The trained model could not be loaded. Check crop_model.pkl."
        )

    try:

        input_values = {
            "N": float(request.form["N"]),
            "P": float(request.form["P"]),
            "K": float(request.form["K"]),
            "temperature": float(request.form["temperature"]),
            "humidity": float(request.form["humidity"]),
            "ph": float(request.form["ph"]),
            "rainfall": float(request.form["rainfall"])
        }

        if not all(
            np.isfinite(value)
            for value in input_values.values()
        ):
            raise ValueError(
                "Please enter valid numerical values."
            )

        if any(
            input_values[key] < 0
            for key in ["N", "P", "K", "rainfall"]
        ):
            raise ValueError(
                "Nutrients and rainfall cannot be negative."
            )

        if not 0 <= input_values["ph"] <= 14:
            raise ValueError(
                "Soil pH must be between 0 and 14."
            )

        if not 0 <= input_values["humidity"] <= 100:
            raise ValueError(
                "Humidity must be between 0 and 100."
            )

        input_df = pd.DataFrame(
            [[input_values[feature] for feature in FEATURES]],
            columns=FEATURES
        )

        prediction = model.predict(input_df)[0]

        confidence = None

        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(input_df)[0]
            confidence = round(
                float(np.max(probabilities)) * 100, 2
            )

        return render_template(
            "recommend.html",
            prediction=str(prediction),
            confidence=confidence
        )

    except (ValueError, KeyError) as e:

        return render_template(
            "recommend.html",
            error=str(e)
        )

    except Exception as e:

        print("Prediction error:", e)

        return render_template(
            "recommend.html",
            error=(
                "Prediction failed. Check that the model "
                "and input features match."
            )
        )


# --------------------------------------------------
# OTHER DASHBOARD PAGES
# --------------------------------------------------

@app.route("/weather")
def weather():
    return render_template("weather.html")


@app.route("/fertilizer")
def fertilizer():
    return render_template("fertilizer.html")


@app.route("/library")
def library():
    return render_template("library.html")


@app.route("/analytics")
def analytics():
    return render_template("analytics.html")


@app.route("/farm")
def farm():
    return render_template("farm.html")


@app.route("/history")
def history():
    return render_template("history.html")


@app.route("/settings")
def settings():
    return render_template("settings.html")

@app.route("/about")
def about():
    return render_template("about.html")

# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
