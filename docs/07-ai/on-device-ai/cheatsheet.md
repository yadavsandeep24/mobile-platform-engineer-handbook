# On-Device AI — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Why | Privacy, offline, latency, cost |
| Android runtime | LiteRT (TensorFlow Lite) `Interpreter` + delegates |
| iOS runtime | Core ML, `computeUnits = .all` |
| Ready-made | ML Kit, Vision, NaturalLanguage, Speech |
| Shrink | int8 / 4-bit quantization |
| Ship | Bundle small, download large (verified, versioned) |

## Cost Quick Reference

| Factor | Grows with | Note |
| ------ | ---------: | ---- |
| Weight memory | Params × bytes | 4-bit = 1/8 of float32 |
| Inference time | Operations (params × input size) | Accelerators help large layers |
| LLM decode | Model bytes per token | Bandwidth-bound |
| KV cache | Layers × tokens | Cap context on device |
| First run | Load + compile + warm-up | Do it off the critical path |

## Precision Quick Reference (1 billion parameters)

| Precision | Size |
| --------- | ---: |
| float32 | 4 GB |
| float16 | 2 GB |
| int8 | 1 GB |
| 4-bit | 0.5 GB |

## Integration by Platform

| Platform | Pattern |
| -------- | ------- |
| Android | Memory-mapped `.tflite`, direct `ByteBuffer`, `close()` |
| iOS | Compile once to `.mlmodelc`; actor around `MLModel` |
| Flutter | `MethodChannel` to native; typed lists across |
| React Native | Turbo Module spec; release in `useEffect` cleanup |

## Production Checklist

- [ ] Placement decided per feature: device, cloud, or hybrid
- [ ] Quantized model accuracy measured on real data
- [ ] Benchmarked on low-end and high-end real devices
- [ ] Large models downloaded on demand, hash-verified, versioned, Wi-Fi only
- [ ] Device capability checks and fallbacks
- [ ] Models released on memory pressure and screen exit
- [ ] Privacy-safe telemetry: latency, accelerator, model version, failures
- [ ] Device never makes final security or payment decisions
