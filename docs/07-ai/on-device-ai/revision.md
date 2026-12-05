# On-Device AI — Revision Sheet

## Remember These Concepts

* On-device AI runs models on the phone's CPU, GPU, or NPU: private, offline, low latency, no per-call cost.
* Pipeline: train → convert (LiteRT `.tflite` / Core ML) → optimise (quantize) → ship → run (pre-process, infer, post-process).
* Runtimes: LiteRT (TensorFlow Lite) with delegates on Android; Core ML with compute units on iOS; ML Kit, Vision, NaturalLanguage for ready-made tasks.
* int8 affine quantization: q = round(x / scale) + zero point; 4× smaller; error ≤ half a step.
* Memory = weights + activations (+ KV cache for LLMs).
* LLM decode speed ≤ memory bandwidth ÷ model size.
* Bundle small essential models; download large ones on demand, verified and versioned.
* Route per request: privacy first, then capability, then cost and device state.
* The device informs; the server makes security and payment decisions.
* Benchmark on low-end devices; collect privacy-safe telemetry; roll out gradually.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| NPU / Neural Engine | Dedicated neural-network accelerator |
| LiteRT | Google's on-device runtime (formerly TensorFlow Lite) |
| Core ML | Apple's on-device ML framework |
| Delegate | Hands parts of a LiteRT graph to GPU/NPU |
| Compute units | Core ML setting for CPU / GPU / Neural Engine |
| Quantization | Storing values with fewer bits |
| Scale / zero point | Parameters mapping integers back to real values |
| Tensor | Multi-dimensional array with shape and type |
| Hybrid routing | Choosing device or cloud per request |
| Model delivery | Bundling or downloading model files |

## Key Formulas / Rules

```
scale = (max − min) / 255
zero_point = round(−min / scale) − 128
q = clamp(round(x / scale) + zero_point, −128, 127)
x ≈ scale × (q − zero_point)
weights = params × bytes per param
tokens/s ≤ bandwidth / model bytes
```

## Related Chapters

* [Large Language Models](../llm/README.md) — weights, KV cache, decode
* [Embeddings](../embeddings/README.md) — on-device embeddings with NaturalLanguage
* [Vector Databases](../vector-db/README.md) — memory-mapped vector packs
* [RAG](../rag/README.md) — offline retrieval fallback
* [Offline Sync](../../08-system-design/offline-sync/README.md) — offline-first design
* [Observability](../../08-system-design/observability/README.md) — field telemetry
