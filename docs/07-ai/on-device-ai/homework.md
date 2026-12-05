# On-Device AI — Homework

## Exercise 1

Quantize the weights **−0.5, 0.0, 0.33, 1.0** to int8 using affine quantization. Compute the scale, zero point, int8 values, restored values, and the maximum error.

## Exercise 2

An illustrative on-device language model has 2 billion parameters stored at 4 bits. Its KV cache uses 24 layers, 4 key-value heads, a head dimension of 64, and 16-bit values. Estimate the weight memory, the KV cache per token, and the KV cache for a 2,048-token context.

## Exercise 3

A phone has about 60 GB/s of memory bandwidth (illustrative), and a quantized model is 2 GB. What is the upper bound on tokens per second? What is the minimum time to generate a 200-token answer? Name two reasons real throughput will be lower.

## Exercise 4

Using the Dart router from §11, predict the route and reason for each request:

(a) offline, model not downloaded, personal data, small task
(b) offline, model downloaded, battery 15% in low-power mode, no personal data, small task
(c) online, model not downloaded, no personal data, small task
(d) online, model downloaded, personal data, task that needs the large model

## Exercise 5

Decide whether to **bundle** or **download on demand**, and justify: (a) a 2 MB language-detection model used on the login screen; (b) a 40 MB handwriting model used by a third of students; (c) a 1.5 GB on-device language model for offline hints; (d) a 6 MB card-edge-detection model used in PayFlow checkout.

---

# Model Homework Answers

### Exercise 1

```
min = −0.5, max = 1.0
scale      = 1.5 / 255 ≈ 0.005882
zero_point = round(0.5 / 0.005882) − 128 = 85 − 128 = −43
```

| Weight | x / scale | q | Restored |
| -----: | --------: | -: | -------: |
| −0.5 | −85.0 | −128 | −0.5000 |
| 0.0 | 0 | −43 | 0.0000 |
| 0.33 | 56.1 | 13 | 0.3294 |
| 1.0 | 170.0 | 127 | 1.0000 |

Maximum error ≈ **0.0006** (for 0.33), well within half a step (≈ 0.0029). Storage: 16 bytes → 4 bytes. The Kotlin example in §10 prints exactly these values for this input.

---

### Exercise 2

```
weights   = 2,000,000,000 × 0.5 byte = 1 GB
KV/token  = 2 × 24 × 4 × 64 × 2 bytes = 24,576 bytes = 24 KiB
KV (2,048 tokens) = 2,048 × 24 KiB = 48 MiB
```

Total ≈ 1.05 GB plus activations and runtime overhead — feasible only on phones with plenty of RAM, and the app must release it when backgrounded.

---

### Exercise 3

```
tokens/s ≤ 60 GB/s ÷ 2 GB = 30 tokens/s
200 tokens ≥ 200 ÷ 30 ≈ 6.7 s
```

Real throughput is lower because: compute isn't free (attention and other operations add time), the phone **throttles** as it heats, other apps and the OS share memory bandwidth, the KV cache must also be read each step, and the model may not run entirely on the fastest accelerator. Keep on-device answers short.

---

### Exercise 4

| Case | Route | Reason |
| ---- | ----- | ------ |
| (a) | unavailable | needs on-device model — personal data never falls back to the cloud |
| (b) | unavailable | offline and the on-device model is missing or paused (low-power mode below 20% pauses it) |
| (c) | cloud | on-device model missing or paused to save battery |
| (d) | onDevice | personal data stays on device — the privacy rule is checked before "needs large model" |

Case (d) shows that rule order is a product decision: privacy wins, even if the answer will be weaker. The UI should say so ("Processed privately on your phone").

---

### Exercise 5

| Model | Choice | Why |
| ----- | ------ | --- |
| (a) 2 MB language detection | Bundle | Tiny, needed on first launch, used by everyone |
| (b) 40 MB handwriting | Download on demand | Only a third of users need it; prompt download when they enrol; fall back to typed answers |
| (c) 1.5 GB offline LLM | Download on demand, opt-in, Wi-Fi only, capable devices only | Far too large to bundle; check RAM and storage first; show size before download |
| (d) 6 MB card-edge detection | Bundle | Small, and checkout must work instantly and reliably — a download at payment time is unacceptable |

The deciding questions: how big, how many users need it, must it work on first launch, and how often will it change?
