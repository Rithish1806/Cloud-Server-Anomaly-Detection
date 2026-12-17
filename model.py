"""Model definition, artifact loading, preprocessing, and inference utilities
for the BiLSTM Autoencoder cloud anomaly detector.
"""

from __future__ import annotations

import json
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn


class Encoder(nn.Module):
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        latent_dim: int,
        num_layers: int,
        dropout: float,
    ) -> None:
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.latent_proj = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, latent_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, (h_n, _) = self.lstm(x)
        # Concatenate final forward and backward hidden states from top layer
        h_fwd = h_n[-2]
        h_bwd = h_n[-1]
        context = torch.cat([h_fwd, h_bwd], dim=-1)
        return self.latent_proj(context)


class Decoder(nn.Module):
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        latent_dim: int,
        num_layers: int,
        sequence_length: int,
        dropout: float,
    ) -> None:
        super().__init__()
        self.position_embedding = nn.Parameter(
            torch.zeros(1, sequence_length, hidden_dim)
        )
        self.latent_up = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
        )
        self.lstm = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.out_proj = nn.Linear(hidden_dim, input_dim)

    def forward(self, z: torch.Tensor, seq_len: int) -> torch.Tensor:
        latent_context = self.latent_up(z).unsqueeze(1)
        dec_input = latent_context + self.position_embedding[:, :seq_len, :]
        dec_out, _ = self.lstm(dec_input)
        return self.out_proj(dec_out)


class BiLSTMAutoencoder(nn.Module):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__()
        input_dim = int(config["input_dim"])
        hidden_dim = int(config["hidden_dim"])
        latent_dim = int(config["latent_dim"])
        num_layers = int(config["num_layers"])
        dropout = float(config.get("dropout", 0.15))
        sequence_length = int(config["sequence_length"])

        self.encoder = Encoder(
            input_dim=input_dim,
            hidden_dim=hidden_dim,
            latent_dim=latent_dim,
            num_layers=num_layers,
            dropout=dropout,
        )
        self.decoder = Decoder(
            input_dim=input_dim,
            hidden_dim=hidden_dim,
            latent_dim=latent_dim,
            num_layers=num_layers,
            sequence_length=sequence_length,
            dropout=dropout,
        )

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        z = self.encoder(x)
        recon = self.decoder(z, seq_len=x.size(1))
        return recon, z


@dataclass
class LoadedArtifacts:
    config: dict[str, Any]
    scaler: Any
    feature_medians: np.ndarray
    model: BiLSTMAutoencoder
    device: torch.device
    checkpoint_path: Path


@dataclass
class InferenceResult:
    window_scores: np.ndarray
    window_end_indices: np.ndarray
    scaled_input: np.ndarray
    reconstructed_scaled: np.ndarray
    pointwise_huber: np.ndarray
    feature_contributions: np.ndarray
    latent_vectors: np.ndarray
    threshold: float
    anomaly_mask: np.ndarray
    incidents: list[dict[str, Any]]


def load_artifacts(base_dir: Path | str) -> LoadedArtifacts:
    base = Path(base_dir)
    config_path = base / "model_config.json"
    scaler_path = base / "scaler.pkl"
    medians_path = base / "feature_medians.npy"
    ckpt_path = base / "best_lstm_autoencoder_improved.pth.zip"

    with config_path.open("r", encoding="utf-8") as f:
        config = json.load(f)

    with scaler_path.open("rb") as f:
        scaler = pickle.load(f)

    feature_medians = np.load(medians_path).astype(np.float32)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = BiLSTMAutoencoder(config)
    state_dict = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict, strict=True)
    model.to(device)
    model.eval()

    return LoadedArtifacts(
        config=config,
        scaler=scaler,
        feature_medians=feature_medians,
        model=model,
        device=device,
        checkpoint_path=ckpt_path,
    )


def preprocess_telemetry(
    raw_data: np.ndarray,
    artifacts: LoadedArtifacts,
) -> np.ndarray:
    """Impute NaNs with training medians, apply RobustScaler(10,90), and clip."""
    data = np.asarray(raw_data, dtype=np.float32).copy()
    if data.ndim != 2 or data.shape[1] != int(artifacts.config["input_dim"]):
        raise ValueError(
            f"Expected shape (T, {artifacts.config['input_dim']}), got {data.shape}."
        )

    medians = artifacts.feature_medians.reshape(1, -1)
    nan_mask = ~np.isfinite(data)
    if nan_mask.any():
        data[nan_mask] = np.broadcast_to(medians, data.shape)[nan_mask]

    scaled = artifacts.scaler.transform(data).astype(np.float32)
    clip_val = float(artifacts.config.get("clip_value", 10.0))
    return np.clip(scaled, -clip_val, clip_val)


def _extract_incidents(
    window_end_indices: np.ndarray,
    window_scores: np.ndarray,
    anomaly_mask: np.ndarray,
    pointwise_huber: np.ndarray,
    feature_names: list[str],
) -> list[dict[str, Any]]:
    incidents: list[dict[str, Any]] = []
    n = len(anomaly_mask)
    i = 0
    while i < n:
        if not anomaly_mask[i]:
            i += 1
            continue
        start_idx = i
        while i + 1 < n and anomaly_mask[i + 1]:
            i += 1
        end_idx = i

        slice_scores = window_scores[start_idx : end_idx + 1]
        peak_rel = int(np.argmax(slice_scores))
        peak_win = start_idx + peak_rel

        start_step = int(window_end_indices[start_idx])
        end_step = int(window_end_indices[end_idx])
        peak_step = int(window_end_indices[peak_win])

        # Feature attribution averaged over the incident's end-step errors
        step_slice = pointwise_huber[start_step : end_step + 1]
        feat_mean = step_slice.mean(axis=0)
        top_feats = np.argsort(feat_mean)[::-1][:3]
        top_labels = ", ".join(feature_names[idx] for idx in top_feats)

        incidents.append(
            {
                "incident_id": f"INC-{len(incidents) + 1:03d}",
                "start_step": start_step,
                "end_step": end_step,
                "duration_steps": end_step - start_step + 1,
                "windows": end_idx - start_idx + 1,
                "peak_step": peak_step,
                "peak_score": float(slice_scores[peak_rel]),
                "mean_score": float(slice_scores.mean()),
                "top_features": top_labels,
                "peak_window_idx": peak_win,
            }
        )
        i += 1
    return incidents


def run_inference(
    raw_data: np.ndarray,
    artifacts: LoadedArtifacts,
    threshold_override: float | None = None,
    stride_override: int | None = None,
    feature_names: list[str] | None = None,
    batch_size: int = 128,
) -> InferenceResult:
    seq_len = int(artifacts.config["sequence_length"])
    stride = int(stride_override or artifacts.config.get("stride", 1))
    threshold = float(
        threshold_override
        if threshold_override is not None
        else artifacts.config["threshold"]
    )

    scaled = preprocess_telemetry(raw_data, artifacts)
    total_steps, num_features = scaled.shape
    if total_steps < seq_len:
        raise ValueError(
            f"Telemetry needs at least {seq_len} time steps (got {total_steps})."
        )

    if feature_names is None:
        feature_names = [f"metric_{i:02d}" for i in range(num_features)]

    starts = np.arange(0, total_steps - seq_len + 1, stride, dtype=np.int64)
    windows = np.stack([scaled[s : s + seq_len] for s in starts], axis=0)
    window_end_indices = starts + seq_len - 1

    huber = nn.HuberLoss(reduction="none")
    scores_list: list[np.ndarray] = []
    latent_list: list[np.ndarray] = []

    recon_accum = np.zeros_like(scaled, dtype=np.float32)
    recon_counts = np.zeros((total_steps, 1), dtype=np.float32)

    with torch.no_grad():
        for b_start in range(0, len(windows), batch_size):
            batch_np = windows[b_start : b_start + batch_size]
            batch_t = torch.from_numpy(batch_np).to(artifacts.device)
            recon_t, z_t = artifacts.model(batch_t)
            loss_t = huber(recon_t, batch_t)  # (B, L, F)
            win_scores = loss_t.mean(dim=(1, 2)).cpu().numpy()
            scores_list.append(win_scores)
            latent_list.append(z_t.cpu().numpy())

            recon_np = recon_t.cpu().numpy()
            for idx_in_batch, w_start in enumerate(starts[b_start : b_start + batch_size]):
                recon_accum[w_start : w_start + seq_len] += recon_np[idx_in_batch]
                recon_counts[w_start : w_start + seq_len] += 1.0

    window_scores = np.concatenate(scores_list, axis=0)
    latent_vectors = np.concatenate(latent_list, axis=0)

    valid_mask = recon_counts[:, 0] > 0
    reconstructed_scaled = scaled.copy()
    reconstructed_scaled[valid_mask] = (
        recon_accum[valid_mask] / recon_counts[valid_mask]
    )

    diff = reconstructed_scaled - scaled
    abs_diff = np.abs(diff)
    pointwise_huber = np.where(
        abs_diff <= 1.0, 0.5 * (diff ** 2), abs_diff - 0.5
    ).astype(np.float32)

    anomaly_mask = window_scores > threshold
    incidents = _extract_incidents(
        window_end_indices=window_end_indices,
        window_scores=window_scores,
        anomaly_mask=anomaly_mask,
        pointwise_huber=pointwise_huber,
        feature_names=feature_names,
    )

    return InferenceResult(
        window_scores=window_scores,
        window_end_indices=window_end_indices,
        scaled_input=scaled,
        reconstructed_scaled=reconstructed_scaled,
        pointwise_huber=pointwise_huber,
        feature_contributions=pointwise_huber.mean(axis=0),
        latent_vectors=latent_vectors,
        threshold=threshold,
        anomaly_mask=anomaly_mask,
        incidents=incidents,
    )
