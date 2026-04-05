# src/ml/train_advanced.py
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, RepeatVector, TimeDistributed
from sklearn.preprocessing import StandardScaler
from pyod.models.iforest import IForest
import joblib
import os
import argparse
import json

def build_lstm_autoencoder(timesteps, features):
    """Builds a deep LSTM autoencoder for sequential anomaly detection."""
    model = Sequential([
        # Encoder
        LSTM(64, activation='relu', input_shape=(timesteps, features), return_sequences=True),
        LSTM(32, activation='relu', return_sequences=False),
        Dropout(0.2),
        
        # Bottleneck
        RepeatVector(timesteps),
        
        # Decoder
        LSTM(32, activation='relu', return_sequences=True),
        LSTM(64, activation='relu', return_sequences=True),
        TimeDistributed(Dense(features))
    ])
    model.compile(optimizer='adam', loss='mse')
    return model

def create_sequences(values, time_steps=10):
    output = []
    for i in range(len(values) - time_steps):
        output.append(values[i : (i + time_steps)])
    return np.array(output)

def main(args):
    print("--- 🚀 GRID-OS ENTERPRISE MODEL TRAINING (LSTM + iForest Hybrid) ---")
    
    # 1. Load Data
    print(f"[*] Loading training data from {args.input}")
    df = pd.read_csv(args.input)
    features = ['voltage', 'current', 'power_kwh', 'pf']
    
    # Check if we have enough data
    if len(df) < args.seq_length * 2:
        print("[\033[93mWARN\033[0m] Insufficient data for sequence training. Generating synthetic sequence...")
        # Synthesize fallback for demonstration
        synthetic = np.random.normal(loc=[230, 12, 2.5, 0.95], scale=[2, 2, 0.5, 0.02], size=(2000, 4))
        df = pd.DataFrame(synthetic, columns=features)

    # 2. Scale Data
    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(df[features])
    
    # 3. Train Baseline: Isolation Forest
    print("[*] Training Isolation Forest Baseline...")
    iforest = IForest(contamination=0.05, n_estimators=150, random_state=42)
    iforest.fit(scaled_data)
    
    # 4. Prepare Sequences for LSTM
    print(f"[*] Formatting chronological sequences (length={args.seq_length})...")
    X_train = create_sequences(scaled_data, args.seq_length)
    
    # 5. Train Deep LSTM Autoencoder
    print("[*] Training Deep LSTM Autoencoder...")
    lstm = build_lstm_autoencoder(timesteps=args.seq_length, features=len(features))
    
    # Setup Early Stopping
    callback = tf.keras.callbacks.EarlyStopping(monitor='loss', patience=3, restore_best_weights=True)
    
    history = lstm.fit(
        X_train, X_train,
        epochs=args.epochs,
        batch_size=64,
        validation_split=0.1,
        callbacks=[callback],
        verbose=1
    )

    # Calculate Reconstruction Error Threshold
    print("[*] Calculating Baseline Reconstruction Error Threshold...")
    X_train_pred = lstm.predict(X_train)
    train_mae_loss = np.mean(np.abs(X_train_pred - X_train), axis=1)
    threshold = np.max(train_mae_loss)
    
    # 6. Save Artifacts
    os.makedirs('artifacts', exist_ok=True)
    
    # Save Pipeline Assets
    joblib.dump(scaler, 'artifacts/scaler.pkl')
    joblib.dump(iforest, 'artifacts/iforest_baseline.pkl')
    lstm.save('artifacts/lstm_autoencoder.h5')
    
    metrics = {
        "lstm_threshold": float(threshold),
        "lstm_final_loss": float(history.history['loss'][-1]),
        "iforest_contamination": 0.05,
        "input_features": features,
        "sequence_length": args.seq_length
    }
    
    with open('artifacts/hybrid_metrics.json', 'w') as f:
        json.dump(metrics, f, indent=4)
        
    print("[\033[92mSUCCESS\033[0m] Enterprise Hybrid Model built and saved to /artifacts.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default="data/smart_meter_data.csv")
    parser.add_argument("--seq-length", type=int, default=10, help="Timesteps for LSTM sequence")
    parser.add_argument("--epochs", type=int, default=10, help="Training epochs for LSTM")
    
    # Disable eager execution warnings for cleaner output
    tf.compat.v1.logging.set_verbosity(tf.compat.v1.logging.ERROR)
    
    main(parser.parse_args())
