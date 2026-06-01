from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import re
from typing import Any

import torch
from torch import Tensor, nn


PAD = "<pad>"
UNK = "<unk>"
EMPTY = "<empty>"

ACTION_LABELS = [
    "WAIT",
    "BACKCHANNEL",
    "SPEAK",
    "STOP_SPEAKING",
    "ASK_CLARIFICATION",
    "CALL_TOOL",
    "REQUEST_APPROVAL",
    "RESUME_WITH_RESULT",
]

FEATURE_FIELDS = [
    "user_audio_state",
    "model_audio_state",
    "visual_event",
    "background_event",
    "policy_event",
]

NUMERIC_FEATURES = ["t_ms", "dt_ms"]
TOKEN_RE = re.compile(r"[A-Za-z0-9_']+|[^\s]")


@dataclass(frozen=True)
class ModelConfig:
    field_embedding_dim: int = 12
    text_embedding_dim: int = 16
    hidden_size: int = 48
    dropout: float = 0.05
    architecture: str = "gru"
    attention_heads: int = 4
    transformer_layers: int = 2
    max_positions: int = 256


def _get(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(key, default)
    return getattr(value, key, default)


def extract_timesteps(example: Any) -> list[Any]:
    for key in ("timesteps", "turns", "steps", "events", "trace"):
        value = _get(example, key)
        if isinstance(value, list):
            return [
                step
                for step in value
                if isinstance(step, dict) or hasattr(step, "target_action")
            ]
    return []


def example_target_action(example: Any) -> str:
    direct = _get(example, "target_action")
    if isinstance(direct, str) and direct:
        return direct

    for step in reversed(extract_timesteps(example)):
        action = _get(step, "target_action")
        if isinstance(action, str) and action and action.lower() != "none":
            return action

    raise ValueError("example is missing target_action")


def tokenize_text_delta(value: Any) -> list[str]:
    if not isinstance(value, str) or not value:
        return [EMPTY]
    tokens = [token.lower() for token in TOKEN_RE.findall(value)]
    return tokens or [EMPTY]


def _vocab_from_counter(counter: Counter[str], min_freq: int) -> dict[str, int]:
    vocab = {PAD: 0, UNK: 1}
    for token, count in sorted(counter.items()):
        if count >= min_freq and token not in vocab:
            vocab[token] = len(vocab)
    return vocab


def build_vocab(
    examples: list[Any],
    *,
    min_freq: int = 1,
) -> dict[str, Any]:
    field_counts = {field: Counter() for field in FEATURE_FIELDS}
    text_counts: Counter[str] = Counter()
    labels = list(ACTION_LABELS)

    for example in examples:
        target = example_target_action(example)
        if target not in labels:
            labels.append(target)

        for step in extract_timesteps(example):
            for field in FEATURE_FIELDS:
                value = _get(step, field, EMPTY)
                field_counts[field][str(value) if value != "" else EMPTY] += 1
            text_counts.update(tokenize_text_delta(_get(step, "user_text_delta", "")))

    return {
        "fields": {
            field: _vocab_from_counter(counter, min_freq)
            for field, counter in field_counts.items()
        },
        "text": _vocab_from_counter(text_counts, min_freq),
        "labels": {label: index for index, label in enumerate(labels)},
        "feature_fields": list(FEATURE_FIELDS),
        "numeric_features": list(NUMERIC_FEATURES),
        "pad_token": PAD,
        "unk_token": UNK,
        "empty_token": EMPTY,
    }


def encode_example(
    example: Any,
    vocab: dict[str, Any],
    *,
    max_seq_len: int | None = None,
) -> dict[str, Any]:
    timesteps = extract_timesteps(example)
    if not timesteps:
        timesteps = [{"user_text_delta": _get(example, "flattened_transcript", "")}]

    if max_seq_len is not None:
        timesteps = timesteps[:max_seq_len]

    field_rows: list[list[int]] = []
    text_ids: list[int] = []
    numeric_rows: list[list[float]] = []

    field_vocabs: dict[str, dict[str, int]] = vocab["fields"]
    text_vocab: dict[str, int] = vocab["text"]

    for step in timesteps:
        field_rows.append(
            [
                field_vocabs[field].get(
                    str(_get(step, field, EMPTY) or EMPTY),
                    field_vocabs[field][UNK],
                )
                for field in FEATURE_FIELDS
            ]
        )
        tokens = tokenize_text_delta(_get(step, "user_text_delta", ""))
        text_ids.append(text_vocab.get(tokens[0], text_vocab[UNK]))
        t_ms = float(_get(step, "t_ms", 0) or 0)
        dt_ms = float(_get(step, "dt_ms", 0) or 0)
        numeric_rows.append([t_ms / 10_000.0, dt_ms / 1_000.0])

    label = vocab["labels"][example_target_action(example)]
    step_labels = [
        vocab["labels"][_get(step, "target_action", example_target_action(example))]
        for step in timesteps
    ]

    return {
        "field_ids": torch.tensor(field_rows, dtype=torch.long),
        "text_ids": torch.tensor(text_ids, dtype=torch.long),
        "numeric": torch.tensor(numeric_rows, dtype=torch.float32),
        "length": len(timesteps),
        "label": label,
        "step_labels": torch.tensor(step_labels, dtype=torch.long),
    }


class MicroTurnTiny(nn.Module):
    def __init__(
        self,
        *,
        field_vocab_sizes: list[int],
        text_vocab_size: int,
        label_count: int,
        config: ModelConfig,
    ) -> None:
        super().__init__()
        self.config = config
        self.field_embeddings = nn.ModuleList(
            [
                nn.Embedding(size, config.field_embedding_dim, padding_idx=0)
                for size in field_vocab_sizes
            ]
        )
        self.text_embedding = nn.Embedding(
            text_vocab_size,
            config.text_embedding_dim,
            padding_idx=0,
        )

        input_size = (
            len(field_vocab_sizes) * config.field_embedding_dim
            + config.text_embedding_dim
            + len(NUMERIC_FEATURES)
        )
        self.input_proj = nn.Sequential(
            nn.Linear(input_size, config.hidden_size),
            nn.GELU(),
            nn.Dropout(config.dropout),
        )
        self.gru = nn.GRU(
            input_size=config.hidden_size,
            hidden_size=config.hidden_size,
            batch_first=True,
        )
        self.classifier = nn.Sequential(
            nn.LayerNorm(config.hidden_size),
            nn.Dropout(config.dropout),
            nn.Linear(config.hidden_size, label_count),
        )

    def _sequence_states(
        self,
        field_ids: Tensor,
        text_ids: Tensor,
        numeric: Tensor,
    ) -> Tensor:
        field_embeds = [
            embedding(field_ids[:, :, index])
            for index, embedding in enumerate(self.field_embeddings)
        ]
        x = torch.cat(
            [
                *field_embeds,
                self.text_embedding(text_ids),
                numeric,
            ],
            dim=-1,
        )
        x = self.input_proj(x)
        outputs, _ = self.gru(x)
        return outputs

    def sequence_logits(
        self,
        field_ids: Tensor,
        text_ids: Tensor,
        numeric: Tensor,
    ) -> Tensor:
        return self.classifier(self._sequence_states(field_ids, text_ids, numeric))

    def forward(
        self,
        field_ids: Tensor,
        text_ids: Tensor,
        numeric: Tensor,
        lengths: Tensor,
    ) -> Tensor:
        logits = self.sequence_logits(field_ids, text_ids, numeric)
        last_indices = torch.clamp(lengths, min=1) - 1
        batch_indices = torch.arange(logits.size(0), device=logits.device)
        return logits[batch_indices, last_indices]


class MicroTurnTransformer(nn.Module):
    def __init__(
        self,
        *,
        field_vocab_sizes: list[int],
        text_vocab_size: int,
        label_count: int,
        config: ModelConfig,
    ) -> None:
        super().__init__()
        self.config = config
        self.field_embeddings = nn.ModuleList(
            [
                nn.Embedding(size, config.field_embedding_dim, padding_idx=0)
                for size in field_vocab_sizes
            ]
        )
        self.text_embedding = nn.Embedding(text_vocab_size, config.text_embedding_dim, padding_idx=0)
        if config.hidden_size % config.attention_heads != 0:
            raise ValueError(
                f"hidden_size={config.hidden_size} must be divisible by attention_heads={config.attention_heads}"
            )
        input_size = (
            len(field_vocab_sizes) * config.field_embedding_dim
            + config.text_embedding_dim
            + len(NUMERIC_FEATURES)
        )
        self.input_proj = nn.Sequential(
            nn.Linear(input_size, config.hidden_size),
            nn.GELU(),
            nn.Dropout(config.dropout),
        )
        self.position_embedding = nn.Embedding(config.max_positions, config.hidden_size)
        layer = nn.TransformerEncoderLayer(
            d_model=config.hidden_size,
            nhead=config.attention_heads,
            dim_feedforward=config.hidden_size * 4,
            dropout=config.dropout,
            batch_first=True,
            activation="gelu",
        )
        self.encoder = nn.TransformerEncoder(layer, num_layers=config.transformer_layers)
        self.classifier = nn.Sequential(
            nn.LayerNorm(config.hidden_size),
            nn.Dropout(config.dropout),
            nn.Linear(config.hidden_size, label_count),
        )

    def _inputs(self, field_ids: Tensor, text_ids: Tensor, numeric: Tensor) -> Tensor:
        field_embeds = [
            embedding(field_ids[:, :, index])
            for index, embedding in enumerate(self.field_embeddings)
        ]
        x = torch.cat([*field_embeds, self.text_embedding(text_ids), numeric], dim=-1)
        x = self.input_proj(x)
        positions = torch.arange(x.size(1), device=x.device).clamp(max=self.config.max_positions - 1)
        return x + self.position_embedding(positions).unsqueeze(0)

    def sequence_logits(self, field_ids: Tensor, text_ids: Tensor, numeric: Tensor) -> Tensor:
        x = self._inputs(field_ids, text_ids, numeric)
        causal_mask = torch.triu(
            torch.ones(x.size(1), x.size(1), device=x.device, dtype=torch.bool),
            diagonal=1,
        )
        return self.classifier(self.encoder(x, mask=causal_mask))

    def forward(self, field_ids: Tensor, text_ids: Tensor, numeric: Tensor, lengths: Tensor) -> Tensor:
        logits = self.sequence_logits(field_ids, text_ids, numeric)
        last_indices = torch.clamp(lengths, min=1) - 1
        batch_indices = torch.arange(logits.size(0), device=logits.device)
        return logits[batch_indices, last_indices]


def make_model_from_vocab(
    vocab: dict[str, Any],
    *,
    field_embedding_dim: int = 12,
    text_embedding_dim: int = 16,
    hidden_size: int = 48,
    dropout: float = 0.05,
    architecture: str = "gru",
    attention_heads: int = 4,
    transformer_layers: int = 2,
    max_positions: int = 256,
) -> MicroTurnTiny | MicroTurnTransformer:
    config = ModelConfig(
        field_embedding_dim=field_embedding_dim,
        text_embedding_dim=text_embedding_dim,
        hidden_size=hidden_size,
        dropout=dropout,
        architecture=architecture,
        attention_heads=attention_heads,
        transformer_layers=transformer_layers,
        max_positions=max_positions,
    )
    field_vocab_sizes = [len(vocab["fields"][field]) for field in FEATURE_FIELDS]
    model_cls = MicroTurnTransformer if architecture == "transformer" else MicroTurnTiny
    if architecture not in {"gru", "transformer"}:
        raise ValueError(f"unknown architecture: {architecture}")
    return model_cls(
        field_vocab_sizes=field_vocab_sizes,
        text_vocab_size=len(vocab["text"]),
        label_count=len(vocab["labels"]),
        config=config,
    )
