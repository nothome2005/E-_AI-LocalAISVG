"""Bucketed Static KV-Cache + CUDA Graph decode loop with optional N-gram Speculative Decoding."""

from __future__ import annotations

import threading
from typing import Any, Callable

import torch
import torch.nn.functional as F
from transformers.models.llama.modeling_llama import apply_rotary_pos_emb


class CudaGraphDecoder:
    """Captures bucketed 1-token and 5-token (speculative) decode steps in CUDA Graphs."""

    SPEC_K = 4  # Draft 4 tokens -> verify 1 + 4 = 5 tokens in one forward pass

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

        # Single shared static KV cache
        self.k_caches = [
            torch.zeros(1, self.n_kv_heads, max_seq_len, self.head_dim, device=self.device, dtype=self.dtype)
            for _ in range(self.n_layers)
        ]
        self.v_caches = [
            torch.zeros(1, self.n_kv_heads, max_seq_len, self.head_dim, device=self.device, dtype=self.dtype)
            for _ in range(self.n_layers)
        ]

        # 1-token decode buffers
        self.static_tok = torch.zeros(1, 1, device=self.device, dtype=torch.long)
        self.static_cpos = torch.zeros(1, device=self.device, dtype=torch.long)
        self.static_mask = torch.full(
            (1, 1, 1, max_seq_len), -65504.0, device=self.device, dtype=self.dtype
        )

        # 5-token speculative verify buffers (1 + SPEC_K)
        self.spec_len = 1 + self.SPEC_K
        self.spec_toks = torch.zeros(1, self.spec_len, device=self.device, dtype=torch.long)
        self.spec_cpos = torch.zeros(self.spec_len, device=self.device, dtype=torch.long)
        self.spec_mask = torch.full(
            (1, 1, self.spec_len, max_seq_len), -65504.0, device=self.device, dtype=self.dtype
        )

        self.buckets = [b for b in (1024, 2048, 4096, 8192, 16384, 32768) if b <= max_seq_len]
        if not self.buckets or self.buckets[-1] != max_seq_len:
            self.buckets.append(max_seq_len)

        self._sync_batch = 8
        self._ring_buf = torch.zeros(self._sync_batch, device=self.device, dtype=torch.long)

        self.graphs: dict[int, tuple[torch.cuda.CUDAGraph, torch.Tensor, torch.Tensor]] = {}
        self.spec_graphs: dict[int, tuple[torch.cuda.CUDAGraph, torch.Tensor]] = {}
        self._capture_all_buckets()

    def _decode_step_n(
        self,
        tok_buf: torch.Tensor,
        cpos_buf: torch.Tensor,
        mask_buf: torch.Tensor,
        kv_len: int,
        q_len: int,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.lm.embed_tokens(tok_buf)
        cos = self.cos_full[:, cpos_buf, :]
        sin = self.sin_full[:, cpos_buf, :]
        mask_slice = mask_buf[:, :, :, :kv_len]

        for i, layer in enumerate(self.layers):
            residual = h
            h = layer.input_layernorm(h)
            attn = layer.self_attn
            q = attn.q_proj(h).view(1, q_len, self.n_heads, self.head_dim).transpose(1, 2)
            k = attn.k_proj(h).view(1, q_len, self.n_kv_heads, self.head_dim).transpose(1, 2)
            v = attn.v_proj(h).view(1, q_len, self.n_kv_heads, self.head_dim).transpose(1, 2)
            q, k = apply_rotary_pos_emb(q, k, cos, sin)
            self.k_caches[i].index_copy_(2, cpos_buf, k)
            self.v_caches[i].index_copy_(2, cpos_buf, v)
            out = F.scaled_dot_product_attention(
                q,
                self.k_caches[i][:, :, :kv_len, :],
                self.v_caches[i][:, :, :kv_len, :],
                attn_mask=mask_slice,
            )
            out = out.transpose(1, 2).reshape(1, q_len, self.n_heads * self.head_dim)
            h = residual + attn.o_proj(out)

            residual = h
            h = layer.post_attention_layernorm(h)
            h = residual + layer.mlp(h)

        h = self.lm.norm(h)
        logits = self.model.lm_head(h[0])  # [q_len, vocab]
        argmax_toks = logits.argmax(dim=-1)  # [q_len]
        return logits, argmax_toks

    def _capture_all_buckets(self) -> None:
        with torch.inference_mode():
            for bucket in self.buckets:
                # 1-token graph
                for _ in range(2):
                    _ = self._decode_step_n(self.static_tok, self.static_cpos, self.static_mask, bucket, 1)
                torch.cuda.synchronize()
                g1 = torch.cuda.CUDAGraph()
                with torch.cuda.graph(g1):
                    logits1, argmax1 = self._decode_step_n(
                        self.static_tok, self.static_cpos, self.static_mask, bucket, 1
                    )
                torch.cuda.synchronize()
                self.graphs[bucket] = (g1, logits1, argmax1)

                # 5-token speculative verify graph
                for _ in range(2):
                    _ = self._decode_step_n(
                        self.spec_toks, self.spec_cpos, self.spec_mask, bucket, self.spec_len
                    )
                torch.cuda.synchronize()
                g5 = torch.cuda.CUDAGraph()
                with torch.cuda.graph(g5):
                    _, argmax5 = self._decode_step_n(
                        self.spec_toks, self.spec_cpos, self.spec_mask, bucket, self.spec_len
                    )
                torch.cuda.synchronize()
                self.spec_graphs[bucket] = (g5, argmax5)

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
        spec_decode: bool = True,
        cancel_event: threading.Event | None = None,
        on_token: Callable[[int], None] | None = None,
        **_: Any,
    ) -> torch.Tensor:
        """Run prefill once, then decode with N-gram speculative lookup + CUDA Graphs."""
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
            if prompt_len >= self.max_seq_len - 8:
                raise RuntimeError(f"Prompt length {prompt_len} exceeds static cache {self.max_seq_len}")

            for i in range(self.n_layers):
                k_pre, v_pre = past_kv[i]
                self.k_caches[i][:, :, :prompt_len, :].copy_(k_pre)
                self.v_caches[i][:, :, :prompt_len, :].copy_(v_pre)
            del past_kv

            self.static_mask.fill_(-65504.0)
            self.static_mask[0, 0, 0, :prompt_len] = 0.0

            first_tok = self._sample_token(prefill_out.logits[:, -1, :], temperature)
            del prefill_out

            generated: list[int] = [first_tok]
            if on_token:
                on_token(first_tok)

            if eos_token_id is not None and first_tok == eos_token_id:
                gen_t = torch.tensor(generated, device=input_ids.device, dtype=input_ids.dtype).unsqueeze(0)
                return torch.cat([input_ids, gen_t], dim=1)

            limit = min(int(max_new_tokens) - 1, self.max_seq_len - prompt_len - 8)
            greedy = temperature <= 0.0

            if greedy and spec_decode:
                self._decode_speculative(
                    generated=generated,
                    prompt_len=prompt_len,
                    limit=limit,
                    eos_token_id=eos_token_id,
                    cancel_event=cancel_event,
                    on_token=on_token,
                )
            else:
                self._decode_batched(
                    generated=generated,
                    prompt_len=prompt_len,
                    limit=limit,
                    greedy=greedy,
                    temperature=temperature,
                    eos_token_id=eos_token_id,
                    cancel_event=cancel_event,
                    on_token=on_token,
                )

            gen_t = torch.tensor(generated, device=input_ids.device, dtype=input_ids.dtype).unsqueeze(0)
            return torch.cat([input_ids, gen_t], dim=1)

    def _decode_batched(
        self,
        *,
        generated: list[int],
        prompt_len: int,
        limit: int,
        greedy: bool,
        temperature: float,
        eos_token_id: int | None,
        cancel_event: threading.Event | None,
        on_token: Callable[[int], None] | None,
    ) -> None:
        self.static_tok.fill_(generated[-1])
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

    def _decode_speculative(
        self,
        *,
        generated: list[int],
        prompt_len: int,
        limit: int,
        eos_token_id: int | None,
        cancel_event: threading.Event | None,
        on_token: Callable[[int], None] | None,
    ) -> None:
        """3-gram Prompt Lookup speculative decoding (100% lossless greedy)."""
        ngram_index: dict[tuple[int, int, int], int] = {}
        step = 0

        def _index_tail(start_from: int) -> None:
            for idx in range(max(2, start_from), len(generated) - 1):
                key = (generated[idx - 2], generated[idx - 1], generated[idx])
                ngram_index[key] = idx + 1

        while step < limit:
            if cancel_event is not None and cancel_event.is_set():
                break

            pos = prompt_len + step
            n_gen = len(generated)
            draft: list[int] | None = None

            if n_gen >= 4 and step + self.SPEC_K < limit:
                key = (generated[-3], generated[-2], generated[-1])
                match_idx = ngram_index.get(key)
                if match_idx is not None and match_idx + self.SPEC_K <= n_gen:
                    draft = generated[match_idx : match_idx + self.SPEC_K]

            if draft is not None:
                # Verify [cur_tok, draft[0..3]] in a single 5-token CUDA Graph pass
                seq = [generated[-1]] + draft
                self.spec_toks[0].copy_(torch.tensor(seq, device=self.device, dtype=torch.long))
                self.spec_cpos.copy_(torch.arange(pos, pos + self.spec_len, device=self.device, dtype=torch.long))

                # Build causal mask for the 5 new positions on top of valid prefix 0..pos-1
                self.spec_mask.fill_(-65504.0)
                self.spec_mask[0, 0, :, :pos] = 0.0
                for r in range(self.spec_len):
                    self.spec_mask[0, 0, r, pos : pos + r + 1] = 0.0

                g5, argmax5 = self.spec_graphs[self._pick_bucket(pos + self.SPEC_K)]
                g5.replay()
                preds = argmax5.tolist()

                accepted = 0
                for j in range(self.SPEC_K):
                    if preds[j] == draft[j]:
                        accepted += 1
                    else:
                        break

                new_toks = draft[:accepted] + [preds[accepted]]
                # Sync 1-token static_mask up to pos + accepted
                self.static_mask[0, 0, 0, pos : pos + accepted + 1] = 0.0

                prev_len = len(generated)
                hit_eos = False
                for tid in new_toks:
                    generated.append(tid)
                    if on_token:
                        on_token(tid)
                    step += 1
                    if eos_token_id is not None and tid == eos_token_id:
                        hit_eos = True
                        break
                _index_tail(prev_len - 2)
                if hit_eos:
                    break
            else:
                # Standard 1-token CUDA Graph step
                self.static_tok.fill_(generated[-1])
                self.static_cpos.fill_(pos)
                self.static_mask[0, 0, 0, pos] = 0.0
                g1, _, argmax1 = self.graphs[self._pick_bucket(pos)]
                g1.replay()
                tid = int(argmax1.item())

                prev_len = len(generated)
                generated.append(tid)
                if on_token:
                    on_token(tid)
                step += 1
                _index_tail(prev_len - 2)
                if eos_token_id is not None and tid == eos_token_id:
                    break
