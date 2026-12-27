"""Optional PyTorch decoder-only language model for local inference."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math

import torch
from torch import nn


@dataclass(frozen=True, slots=True)
class TinyCausalLMConfig:
    vocab_size: int
    d_model: int
    n_heads: int
    n_layers: int
    max_seq_len: int
    pad_token_id: int
    dropout: float = 0.1

    def validate(self) -> None:
        integer_fields = {
            "vocab_size": self.vocab_size,
            "d_model": self.d_model,
            "n_heads": self.n_heads,
            "n_layers": self.n_layers,
            "max_seq_len": self.max_seq_len,
            "pad_token_id": self.pad_token_id,
        }
        for name, value in integer_fields.items():
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} tam ədəd olmalıdır")
        if self.vocab_size <= 4 or self.d_model <= 0 or self.n_heads <= 0:
            raise ValueError("vocab_size, d_model və n_heads müsbət və uyğun olmalıdır")
        if self.d_model % self.n_heads:
            raise ValueError("d_model n_heads-ə tam bölünməlidir")
        if self.n_layers <= 0 or self.max_seq_len <= 1:
            raise ValueError("n_layers müsbət, max_seq_len isə ən azı 2 olmalıdır")
        if not 0 <= self.pad_token_id < self.vocab_size:
            raise ValueError("pad_token_id vocab_size daxilində olmalıdır")
        if isinstance(self.dropout, bool) or not isinstance(self.dropout, (int, float)):
            raise ValueError("dropout rəqəm olmalıdır")
        if not math.isfinite(self.dropout) or not 0 <= self.dropout < 1:
            raise ValueError("dropout 0 daxil olmaqla 1-dən kiçik olmalıdır")


class CausalBlock(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float) -> None:
        super().__init__()
        self.attention = nn.MultiheadAttention(
            d_model, n_heads, dropout=dropout, batch_first=True
        )
        self.attention_norm = nn.LayerNorm(d_model)
        self.feed_forward_norm = nn.LayerNorm(d_model)
        self.feed_forward = nn.Sequential(
            nn.Linear(d_model, 4 * d_model),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model),
            nn.Dropout(dropout),
        )
        self.residual_dropout = nn.Dropout(dropout)

    def forward(self, hidden: torch.Tensor, causal_mask: torch.Tensor) -> torch.Tensor:
        attended, _ = self.attention(
            hidden, hidden, hidden, attn_mask=causal_mask, need_weights=False
        )
        hidden = self.attention_norm(hidden + self.residual_dropout(attended))
        return self.feed_forward_norm(hidden + self.feed_forward(hidden))


class TinyCausalLM(nn.Module):
    """Configurable decoder-only transformer with greedy autoregressive decoding."""

    def __init__(self, config: TinyCausalLMConfig) -> None:
        super().__init__()
        config.validate()
        self.config = config
        self.token_embedding = nn.Embedding(
            config.vocab_size, config.d_model, padding_idx=config.pad_token_id
        )
        self.position_embedding = nn.Embedding(config.max_seq_len, config.d_model)
        self.blocks = nn.ModuleList(
            CausalBlock(config.d_model, config.n_heads, config.dropout)
            for _ in range(config.n_layers)
        )
        self.final_norm = nn.LayerNorm(config.d_model)
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight
        self.apply(self._initialize_weights)
        with torch.no_grad():
            self.token_embedding.weight[config.pad_token_id].zero_()

    @staticmethod
    def _initialize_weights(module: nn.Module) -> None:
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if isinstance(module, nn.Linear) and module.bias is not None:
                nn.init.zeros_(module.bias)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        if input_ids.ndim != 2:
            raise ValueError("input_ids [batch, sequence] ölçülü tensor olmalıdır")
        sequence_length = input_ids.shape[1]
        if sequence_length <= 0 or sequence_length > self.config.max_seq_len:
            raise ValueError("sequence length model context limitini aşır")
        positions = torch.arange(sequence_length, device=input_ids.device).unsqueeze(0)
        hidden = self.token_embedding(input_ids) + self.position_embedding(positions)
        causal_mask = torch.triu(
            torch.ones(
                sequence_length, sequence_length,
                dtype=torch.bool, device=input_ids.device,
            ),
            diagonal=1,
        )
        for block in self.blocks:
            hidden = block(hidden, causal_mask)
        return self.lm_head(self.final_norm(hidden))

    @torch.no_grad()
    def generate(
        self,
        input_ids: torch.Tensor,
        *,
        max_new_tokens: int,
        eos_token_id: int,
    ) -> torch.Tensor:
        if input_ids.ndim != 2 or input_ids.shape[0] < 1 or input_ids.shape[1] < 1:
            raise ValueError("input_ids boş olmayan [batch, sequence] tensor olmalıdır")
        if isinstance(max_new_tokens, bool) or not isinstance(max_new_tokens, int) or max_new_tokens <= 0:
            raise ValueError("max_new_tokens müsbət tam ədəd olmalıdır")
        if isinstance(eos_token_id, bool) or not isinstance(eos_token_id, int):
            raise ValueError("eos_token_id tam ədəd olmalıdır")
        if not 0 <= eos_token_id < self.config.vocab_size:
            raise ValueError("eos_token_id tokenizer vocab daxilində olmalıdır")

        was_training = self.training
        self.eval()
        generated = input_ids
        finished = torch.zeros(input_ids.shape[0], dtype=torch.bool, device=input_ids.device)
        try:
            for _ in range(max_new_tokens):
                context = generated[:, -self.config.max_seq_len :]
                logits = self(context)[:, -1, :]
                next_token = logits.argmax(dim=-1, keepdim=True)
                next_token = torch.where(
                    finished.unsqueeze(1),
                    torch.full_like(next_token, eos_token_id),
                    next_token,
                )
                generated = torch.cat((generated, next_token), dim=1)
                finished = finished | next_token.squeeze(1).eq(eos_token_id)
                if bool(finished.all()):
                    break
        finally:
            self.train(was_training)
        return generated

    def parameter_count(self) -> int:
        return sum(parameter.numel() for parameter in self.parameters())

    def config_dict(self) -> dict[str, int | float]:
        return asdict(self.config)
