"""Bucketed Static KV-Cache + CUDA Graph decode loop for DeepseekV2 / LlamaAttention."""

from __future__ import annotations

import threading
from typing import Any, Callable

import torch
import torch.nn.functional as F
from transformers.models.llama.modeling_llama import apply_rotary_pos_emb


class CudaGraphDecoder:
    """Captures bucketed decode steps (2K..32K) in CUDA Graphs sharing one KV cache."""

    def __init__(self, model: Any, max_seq_len: int = 32768) -> None:
        self.model = model
        self.lm = model.model
        self.layers = self.lm.layers
        self.n_layers = len(self.layers)
        attn0 = self.layers[0].self_attn
        self.n_heads = attn0.num_heads
        self.n_kv_heads = attn0.num_key_value_heads
        self.head_dim = attn0.head_dim
        self.max_seq_len = max_seq_len
        self.dtype = next(model.parameters()).dtype
        self.device = next(model.parameters()).device

        # Precompute RoPE cos/sin for all positions up to max_seq_len
        dummy = torch.empty(1, 1, max_seq_len, self.head_dim, device=self.device, dtype=self.dtype)
        all_pos = torch.arange(max_seq_len, device=self.device, dtype=torch.long).unsqueeze(0)
        self.cos_full, self.sin_full = attn0.rotary_emb(dummy, all_pos)

        # Single shared static KV cache + decode buffers
        self.k_caches = [
            torch.zeros(1, self.n_kv_heads, max_seq_len, self.head_dim, device=self.device, dtype=self.dtype)
            for _ in range(self.n_layers)
        ]
        self.v_caches = [
            torch.zeros(1, self.n_kv_heads, max_seq_len, self.head_dim, device=self.device, dtype=self.dtype)
            for _ in range(self.n_layers)
        ]
        self.static_tok = torch.zeros(1, 1, device=self.device, dtype=torch.long)
        self.static_cpos = torch.zeros(1, device=self.device, dtype=torch.long)
        self.static_mask = torch.full(
            (1, 1, 1, max_seq_len), -65504.0, device=self.device, dtype=self.dtype
        )

        # Bucketed CUDA graphs so early tokens only attend over 1K/2K/4K/8K instead of full 32K
        self.buckets = [b for b in (1024, 2048, 4096, 8192, 16384, 32768) if b <= max_seq_len]
        if not self.buckets or self.buckets[-1] != max_seq_len:
            self.buckets.append(max_seq_len)

        self._sync_batch = 8
        self._ring_buf = torch.zeros(self._sync_batch, device=self.device, dtype=torch.long)

        self.graphs: dict[int, tuple[torch.cuda.CUDAGraph, torch.Tensor, torch.Tensor]] = {}
        self._capture_all_buckets()

    def _decode_step(self, kv_len: int) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.lm.embed_tokens(self.static_tok)
        cos = self.cos_full[:, self.static_cpos, :]
        sin = self.sin_full[:, self.static_cpos, :]
        mask_slice = self.static_mask[:, :, :, :kv_len]

        for i, layer in enumerate(self.layers):
            residual = h
            h = layer.input_layernorm(h)
            attn = layer.self_attn
            q = attn.q_proj(h).view(1, 1, self.n_heads, self.head_dim).transpose(1, 2)
            k = attn.k_proj(h).view(1, 1, self.n_kv_heads, self.head_dim).transpose(1, 2)
            v = attn.v_proj(h).view(1, 1, self.n_kv_heads, self.head_dim).transpose(1, 2)
            q, k = apply_rotary_pos_emb(q, k, cos, sin)
            self.k_caches[i].index_copy_(2, self.static_cpos, k)
            self.v_caches[i].index_copy_(2, self.static_cpos, v)
            out = F.scaled_dot_product_attention(
                q,
                self.k_caches[i][:, :, :kv_len, :],
                self.v_caches[i][:, :, :kv_len, :],
                attn_mask=mask_slice,
            )
            out = out.transpose(1, 2).reshape(1, 1, self.n_heads * self.head_dim)
            h = residual + attn.o_proj(out)

            residual = h
            h = layer.post_attention_layernorm(h)
            h = residual + layer.mlp(h)

        h = self.lm.norm(h)
        logits = self.model.lm_head(h[:, -1, :])  # [1, vocab]
        argmax_tok = logits.argmax(dim=-1, keepdim=True)  # [1, 1]
        return logits, argmax_tok

    def _capture_all_buckets(self) -> None:
        with torch.inference_mode():
            for bucket in self.buckets:
                for _ in range(2):
                    _ = self._decode_step(bucket)
                torch.cuda.synchronize()
                g = torch.cuda.CUDAGraph()
                with torch.cuda.graph(g):
                    logits_out, argmax_out = self._decode_step(bucket)
                torch.cuda.synchronize()
                self.graphs[bucket] = (g, logits_out, argmax_out)

    def _pick_bucket(self, pos: int) -> int:
        for b in self.buckets:
            if pos < b:
                return b
        return self.buckets[-1]

    @staticmethod
    def _sample_token(logits: torch.Tensor, temperature: float) -> int:
        if temperature <= 0.0:
            return int(logits.argmax(dim=-1).item())
        probs = F.softmax(logits.float() / temperature, dim=-1)
        return int(torch.multinomial(probs, num_samples=1).item())

    def generate(
        self,
        input_ids: torch.Tensor,
        *,
        images: Any = None,
        images_seq_mask: Any = None,
        images_spatial_crop: Any = None,
        eos_token_id: int | None = 1,
        max_new_tokens: int = 30000,
        temperature: float = 0.0,
        cancel_event: threading.Event | None = None,
        on_token: Callable[[int], None] | None = None,
        **_: Any,
    ) -> torch.Tensor:
        """Run prefill once, then replay the smallest fitting CUDA Graph per token."""
        with torch.inference_mode():
            prefill_out = self.model(
                input_ids=input_ids,
                images=images,
                images_seq_mask=images_seq_mask,
                images_spatial_crop=images_spatial_crop,
                use_cache=True,
                return_dict=True,
            )

            past_kv = prefill_out.past_key_values
            prompt_len = past_kv[0][0].shape[2]
            if prompt_len >= self.max_seq_len - 2:
                raise RuntimeError(f"Prompt length {prompt_len} exceeds static cache {self.max_seq_len}")

            for i in range(self.n_layers):
                k_pre, v_pre = past_kv[i]
                self.k_caches[i][:, :, :prompt_len, :].copy_(k_pre)
                self.v_caches[i][:, :, :prompt_len, :].copy_(v_pre)
            del past_kv

            self.static_mask.fill_(-65504.0)
            self.static_mask[0, 0, 0, :prompt_len] = 0.0

            next_tok = self._sample_token(prefill_out.logits[:, -1, :], temperature)
            del prefill_out

            generated: list[int] = [next_tok]
            if on_token:
                on_token(next_tok)

            if eos_token_id is not None and next_tok == eos_token_id:
                gen_t = torch.tensor(generated, device=input_ids.device, dtype=input_ids.dtype).unsqueeze(0)
                return torch.cat([input_ids, gen_t], dim=1)

            limit = min(int(max_new_tokens) - 1, self.max_seq_len - prompt_len - 1)
            greedy = temperature <= 0.0
            self.static_tok.fill_(next_tok)

            batch_count = 0
            for step in range(limit):
                if cancel_event is not None and cancel_event.is_set():
                    break
                pos = prompt_len + step
                self.static_cpos.fill_(pos)
                self.static_mask[0, 0, 0, pos] = 0.0

                g, logits_out, argmax_out = self.graphs[self._pick_bucket(pos)]
                g.replay()

                if greedy:
                    next_gpu_tok = argmax_out.view(())
                else:
                    probs = F.softmax(logits_out.float() / temperature, dim=-1)
                    next_gpu_tok = torch.multinomial(probs, num_samples=1).view(())

                self.static_tok.view(()).copy_(next_gpu_tok)
                self._ring_buf[batch_count].copy_(next_gpu_tok)
                batch_count += 1

                if batch_count == self._sync_batch or step == limit - 1:
                    batch_ids = self._ring_buf[:batch_count].tolist()
                    batch_count = 0
                    hit_eos = False
                    for tid in batch_ids:
                        generated.append(tid)
                        if on_token:
                            on_token(tid)
                        if eos_token_id is not None and tid == eos_token_id:
                            hit_eos = True
                            break
                    if hit_eos:
                        break

            gen_t = torch.tensor(generated, device=input_ids.device, dtype=input_ids.dtype).unsqueeze(0)
            return torch.cat([input_ids, gen_t], dim=1)
