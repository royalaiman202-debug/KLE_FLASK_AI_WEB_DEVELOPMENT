# import os
# import json
# import base64
# import sqlite3
# from datetime import datetime
# from PIL import Image
# from flask import Flask, render_template, request, jsonify
# from werkzeug.utils import secure_filename
# from openai import OpenAI

# app = Flask(__name__)

# # Configuration
# UPLOAD_FOLDER = os.path.join("static", "uploads")
# DB_PATH = "bills.db"
# ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

# os.makedirs(UPLOAD_FOLDER, exist_ok=True)
# app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# # Connect to Local LM Studio Server
# client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")


# # --- DATABASE SETUP ---
# def init_db():
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS bill_records (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             original_filename TEXT NOT NULL,
#             saved_filename TEXT NOT NULL,
#             file_path TEXT NOT NULL,
#             file_size_kb REAL,
#             image_dimensions TEXT,
#             mime_type TEXT,
#             user_instruction TEXT,
#             ner_result TEXT,
#             uploaded_at TEXT NOT NULL
#         )
#     """)
#     conn.commit()
#     conn.close()


# init_db()


# def allowed_file(filename):
#     return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# def encode_image_base64(image_path):
#     with open(image_path, "rb") as f:
#         return base64.b64encode(f.read()).decode("utf-8")


# # --- ROUTES ---
# @app.route("/")
# def index():
#     conn = sqlite3.connect(DB_PATH)
#     conn.row_factory = sqlite3.Row
#     records = conn.execute(
#         "SELECT * FROM bill_records ORDER BY id DESC"
#     ).fetchall()
#     conn.close()
#     return render_template("index.html", records=records)


# @app.route("/process-bill", methods=["POST"])
# def process_bill():
#     if "bill_image" not in request.files:
#         return jsonify({"error": "No image file provided."}), 400

#     file = request.files["bill_image"]
#     user_prompt = request.form.get("user_prompt", "").strip()

#     if file.filename == "" or not allowed_file(file.filename):
#         return jsonify({"error": "Invalid file. Upload PNG, JPG, JPEG, or WEBP."}), 400

#     # 1. Save Image Locally
#     timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#     safe_name = secure_filename(file.filename)
#     saved_filename = f"{timestamp}_{safe_name}"
#     file_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)
#     file.save(file_path)

#     # 2. Extract Image Metadata
#     file_size_kb = round(os.path.getsize(file_path) / 1024, 2)
#     mime_type = file.mimetype or "image/jpeg"
#     with Image.open(file_path) as img:
#         width, height = img.size
#         dimensions = f"{width}x{height}"

#     # 3. Prepare Vision + NER Prompt for LFM Model in LM Studio
#     base64_img = encode_image_base64(file_path)

#     system_instruction = (
#         "You are an expert OCR and Named Entity Recognition (NER) assistant for invoices, "
#         "receipts, and bills. Read all text from the uploaded bill image accurately. "
#         "Extract key entities (Vendor/Merchant Name, Date, Bill/Invoice Number, GST/Tax ID, "
#         "Line Items with Qty & Price, Subtotal, Tax Amount, Total Amount, Payment Method). "
#         "Return a clean, structured response, and also fulfill any extra processing requested by the user."
#     )

#     final_user_text = (
#         f"Extract all NER details from this bill.\n"
#         f"Additional User Request: {user_prompt if user_prompt else 'Standard full NER extraction and summary.'}"
#     )

#     try:
#         response = client.chat.completions.create(
#             model="local-model",
#             messages=[
#                 {"role": "system", "content": system_instruction},
#                 {
#                     "role": "user",
#                     "content": [
#                         {"type": "text", "text": final_user_text},
#                         {
#                             "type": "image_url",
#                             "image_url": {
#                                 "url": f"data:{mime_type};base64,{base64_img}"
#                             },
#                         },
#                     ],
#                 },
#             ],
#             temperature=0.1,
#         )
#         ner_output = response.choices[0].message.content

#     except Exception as e:
#         return jsonify({
#             "error": f"LM Studio connection failed. Ensure Local Server is running on port 1234 with a Vision-capable LFM model loaded. Details: {str(e)}"
#         }), 500

#     # 4. Save Image Path + Metadata + NER Result to SQLite Database
#     uploaded_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     db_web_path = f"uploads/{saved_filename}"

#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("""
#         INSERT INTO bill_records (
#             original_filename, saved_filename, file_path,
#             file_size_kb, image_dimensions, mime_type,
#             user_instruction, ner_result, uploaded_at
#         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
#     """, (
#         file.filename,
#         saved_filename,
#         db_web_path,
#         file_size_kb,
#         dimensions,
#         mime_type,
#         user_prompt,
#         ner_output,
#         uploaded_at
#     ))
#     record_id = cursor.lastrowid
#     conn.commit()
#     conn.close()

#     return jsonify({
#         "id": record_id,
#         "image_url": f"/static/{db_web_path}",
#         "metadata": {
#             "original_filename": file.filename,
#             "file_size_kb": file_size_kb,
#             "dimensions": dimensions,
#             "mime_type": mime_type,
#             "uploaded_at": uploaded_at,
#         },
#         "ner_result": ner_output
#     })


# if __name__ == "__main__":
#     app.run(debug=True, port=5000)




import os
import json
import base64
import sqlite3
from datetime import datetime
from PIL import Image
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from openai import OpenAI

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = os.path.join("static", "uploads")
DB_PATH = "bills.db"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MODEL_NAME = "lfm3-vl-2b"  # Exact LM Studio model identifier

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Connect to Local LM Studio Server
client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")


# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bill_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            saved_filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size_kb REAL,
            image_dimensions TEXT,
            mime_type TEXT,
            user_instruction TEXT,
            ner_result TEXT,
            uploaded_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def encode_image_base64(image_path):
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


# --- ROUTES ---
@app.route("/")
def index():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    records = conn.execute(
        "SELECT * FROM bill_records ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return render_template("index.html", records=records)


@app.route("/process-bill", methods=["POST"])
def process_bill():
    if "bill_image" not in request.files:
        return jsonify({"error": "No image file provided."}), 400

    file = request.files["bill_image"]
    user_prompt = request.form.get("user_prompt", "").strip()

    if file.filename == "" or not allowed_file(file.filename):
        return jsonify({"error": "Invalid file. Upload PNG, JPG, JPEG, or WEBP."}), 400

    # 1. Save Image Locally
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = secure_filename(file.filename)
    saved_filename = f"{timestamp}_{safe_name}"
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)
    file.save(file_path)

    # 2. Extract Image Metadata
    file_size_kb = round(os.path.getsize(file_path) / 1024, 2)
    mime_type = file.mimetype or "image/jpeg"
    with Image.open(file_path) as img:
        width, height = img.size
        dimensions = f"{width}x{height}"

    # 3. Prepare Vision + NER Prompt for lfm3-vl-2b in LM Studio
    base64_img = encode_image_base64(file_path)

    system_instruction = (
        "You are an expert OCR and Named Entity Recognition (NER) assistant for invoices, "
        "receipts, and bills. Read all text from the uploaded bill image accurately. "
        "Extract key entities (Vendor/Merchant Name, Date, Bill/Invoice Number, GST/Tax ID, "
        "Line Items with Qty & Price, Subtotal, Tax Amount, Total Amount, Payment Method). "
        "Return a clean, structured response, and also fulfill any extra processing requested by the user."
    )

    final_user_text = (
        f"Extract all NER details from this bill.\n"
        f"Additional User Request: {user_prompt if user_prompt else 'Standard full NER extraction and summary.'}"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_instruction},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": final_user_text},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_img}"
                            },
                        },
                    ],
                },
            ],
            temperature=0.1,
        )
        ner_output = response.choices[0].message.content

    except Exception as e:
        return jsonify({
            "error": f"LM Studio connection failed. Ensure Local Server is running on port 1234 with '{MODEL_NAME}' loaded. Details: {str(e)}"
        }), 500

    # 4. Save Image Path + Metadata + NER Result to SQLite Database
    uploaded_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db_web_path = f"uploads/{saved_filename}"

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO bill_records (
            original_filename, saved_filename, file_path,
            file_size_kb, image_dimensions, mime_type,
            user_instruction, ner_result, uploaded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        file.filename,
        saved_filename,
        db_web_path,
        file_size_kb,
        dimensions,
        mime_type,
        user_prompt,
        ner_output,
        uploaded_at
    ))
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return jsonify({
        "id": record_id,
        "image_url": f"/static/{db_web_path}",
        "metadata": {
            "original_filename": file.filename,
            "file_size_kb": file_size_kb,
            "dimensions": dimensions,
            "mime_type": mime_type,
            "uploaded_at": uploaded_at,
        },
        "ner_result": ner_output
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)