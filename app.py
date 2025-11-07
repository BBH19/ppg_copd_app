from flask import Flask, render_template, request, jsonify
import numpy as np
import os
from keras.models import load_model
from scipy.io import loadmat
from werkzeug.utils import secure_filename
import pandas as pd
import glob

# -----------------------
# INITIALISATION FLASK
# -----------------------
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# -----------------------
# CHARGEMENT DU MODÈLE
# -----------------------
MODEL_PATH = "model/cnn_lstm_fold_5.h5"
model = load_model(MODEL_PATH)
print("✅ Modèle chargé :", MODEL_PATH)


# -----------------------
# PRÉTRAITEMENT MULTIFORMAT
# -----------------------
def preprocess_signal(file_path):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".mat":
        data = loadmat(file_path)
        keys = [k for k in data.keys() if not k.startswith('__')]
        signal = data[keys[0]].flatten().astype(np.float32)

    elif ext == ".csv":
        # Lecture robuste : essaie ',' puis ';'
        try:
            df = pd.read_csv(file_path, sep=',')
        except Exception:
            df = pd.read_csv(file_path, sep=';')

        # Extraction de la première ligne
        row_raw = df.iloc[0].values
        row = []

        for val in row_raw:
            if isinstance(val, str):
                sep = ';' if ';' in val else ','
                parts = [x.strip() for x in val.split(sep) if x.strip()]
                row.extend([float(x) for x in parts])
            else:
                row.append(float(val))

        signal = np.array(row, dtype=np.float32)

    else:
        raise ValueError(f"Format non supporté : {ext}")

    # --- Normalisation et interpolation ---
    if signal.max() - signal.min() < 1e-6:
        signal += np.random.normal(0, 1e-6, size=signal.shape)

    signal = (signal - signal.min()) / max(signal.max() - signal.min(), 1e-6)
    signal = np.interp(np.linspace(0, len(signal) - 1, 256), np.arange(len(signal)), signal)

    return signal.reshape(1, 256, 1)


# -----------------------
# PAGE D'ACCUEIL
# -----------------------
@app.route('/')
def home():
    return render_template('index.html')


# -----------------------
# ROUTE DE PRÉDICTION
# -----------------------
@app.route('/predict', methods=['POST'])
def analyze():
    if 'ppg_file' not in request.files or request.files['ppg_file'].filename == '':
        return jsonify({'error': 'Please upload a valid file (.mat or .csv)'})

    file = request.files['ppg_file']
    filename = secure_filename(file.filename)
    patient_folder = os.path.join(app.config['UPLOAD_FOLDER'], os.path.splitext(filename)[0])
    os.makedirs(patient_folder, exist_ok=True)

    file_path = os.path.join(patient_folder, filename)
    file.save(file_path)

    try:
        segment_files = glob.glob(os.path.join(patient_folder, '*.csv'))
        if not segment_files:
            segment_files = [file_path]

        probs = []
        for seg in segment_files:
            signal = preprocess_signal(seg)
            prob = float(model.predict(signal, verbose=0)[0][0])
            probs.append(prob)

        avg_prob = np.mean(probs)
        threshold = 0.5
        result = "COPD Detected 🫁" if avg_prob >= threshold else "No COPD Detected ✅"

        return jsonify({
            'prediction': result,
            'probability': f"{avg_prob:.2f}",
            'probs_segments': [f"{p:.2f}" for p in probs]
        })

    except Exception as e:
        return jsonify({'error': str(e)})


# -----------------------
# LANCEMENT DU SERVEUR
# -----------------------
if __name__ == '__main__':
    app.run(debug=True)
