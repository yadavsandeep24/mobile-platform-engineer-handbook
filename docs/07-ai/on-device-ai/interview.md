# On-Device AI — Interview Questions

## Beginner

1. What is on-device AI?
2. Why would an app run a model on the phone instead of in the cloud?
3. What is quantization?
4. What is an NPU?
5. Why can't every model run on a phone?

## Intermediate

1. Walk through the pipeline from a trained model to on-device inference.
2. How does int8 affine quantization work?
3. Compare LiteRT (TensorFlow Lite) on Android with Core ML on iOS.
4. Should a model be bundled with the app or downloaded on demand?
5. Why is on-device language-model generation limited by memory bandwidth?

## Senior

1. How do you design hybrid on-device and cloud routing?
2. How do you handle device fragmentation for on-device models?
3. How do you manage memory for on-device models on Android and iOS?
4. How do you integrate native on-device models into Flutter and React Native apps?
5. What security limits apply to on-device models in a payments app?

## Staff Engineer

1. Design EduVerse's on-device AI platform for offline learning.
2. After an on-device model update, crash reports spiked on low-end Android phones. How do you respond?
3. Should PayFlow move card OCR from the cloud to the device? Make the case.

---

# Model Interview Answers

## Beginner

### Q1. What is on-device AI?

**Answer**

On-device AI means running a machine-learning model directly on the phone — on its CPU, GPU, or neural accelerator — instead of sending data to a server. Examples include recognising handwriting, scanning text from a card, translating offline, or running a small language model. The model file is shipped with the app or downloaded to the device. The data being processed doesn't have to leave the phone.

---

### Q2. Why would an app run a model on the phone instead of in the cloud?

**Answer**

Privacy: data such as card images or children's voices stays on the device. Offline use: the feature works without a network. Latency: there's no network round trip, which enables real-time camera and audio features. Cost: there's no server bill per request. The trade-off is that phones can only run smaller models, which are usually less capable than cloud models.

---

### Q3. What is quantization?

**Answer**

Quantization stores a model's numbers with fewer bits, for example converting 32-bit floats to 8-bit integers plus a scale and zero point. This makes the model about four times smaller and often faster, because less data is read from memory and accelerators handle integers efficiently. Each value becomes slightly less precise, so accuracy can drop a little. Teams measure that accuracy on real data before shipping.

---

### Q4. What is an NPU?

**Answer**

An NPU (neural processing unit) is a chip component designed specifically for the arithmetic neural networks need, such as large numbers of multiply-adds on small integers. Apple calls its version the Neural Engine. Running a model on an NPU is usually faster and more energy-efficient than on the CPU. Not every operation is supported, so runtimes fall back to the GPU or CPU when needed.

---

### Q5. Why can't every model run on a phone?

**Answer**

Phones have limited memory, storage, battery, and cooling. A large language model can need many gigabytes of memory, more than a phone can give one app, and generating text would drain the battery and heat the device. App downloads also have size limits, and users on slow data plans won't download huge files. So phones run small, optimised models, and large models stay in the cloud.

---

## Intermediate

### Q1. Walk through the pipeline from a trained model to on-device inference.

**Answer**

A model is trained on servers, then converted to a mobile format — `.tflite` for LiteRT or a Core ML model for Apple platforms. It's optimised: quantized (post-training or quantization-aware), possibly pruned or distilled, with operations fused. It's shipped either inside the app or downloaded on demand with a version and hash. At run time the app loads the model (memory-mapped or compiled once), preprocesses inputs (resize, normalise, tokenize) into tensors, runs inference on CPU, GPU, or NPU, and postprocesses outputs into labels or text. Telemetry records latency and failures.

---

### Q2. How does int8 affine quantization work?

**Answer**

Find the value range [min, max], extended to include zero. The scale is (max − min) / 255, the size of one integer step. The zero point is round(−min / scale) − 128, the integer that represents exactly 0.0. Each value becomes q = clamp(round(x / scale) + zero point, −128, 127), and is recovered as scale × (q − zero point). The error per value is at most half a step. Converters usually choose ranges per tensor or per channel and use calibration data for activations; full-integer models let integer-only accelerators run the whole graph.

---

### Q3. Compare LiteRT (TensorFlow Lite) on Android with Core ML on iOS.

**Answer**

LiteRT runs `.tflite` models through an `Interpreter` on Android (and other platforms), on the CPU by default, with delegates handing supported operations to the GPU or vendor NPUs; models are often memory-mapped from files, and tensors live in native memory released by `close()`. Core ML runs compiled `.mlmodelc` models on Apple platforms, with `computeUnits` letting it schedule layers across the CPU, GPU, and Neural Engine; downloaded models are compiled once at run time. Both support quantized models. Converting the same trained model to both formats is common, and both have higher-level APIs (ML Kit, Vision) for standard tasks.

---

### Q4. Should a model be bundled with the app or downloaded on demand?

**Answer**

Bundle small models that most users need and that must work on first launch or at critical moments, such as card-edge detection at checkout. Download larger or optional models on demand: only users who need them pay the size, and models can be updated without an app release. Downloads need integrity checks (hash or signature), versioning so preprocessing and labels match, Wi-Fi preferences for large files, storage that won't be purged unexpectedly, and a fallback until the model is ready.

---

### Q5. Why is on-device language-model generation limited by memory bandwidth?

**Answer**

Each generated token requires a full pass through the model, which reads roughly all of the weights from memory, while the arithmetic per byte is relatively small. So the time per token is dominated by moving weights, and tokens per second is bounded by memory bandwidth divided by model size. A 1.5 GB model on a phone with about 50 GB/s of bandwidth can't exceed about 33 tokens per second, and real speeds are lower. This is why 4-bit quantization speeds up generation, and why on-device answers should be short.

---

## Senior

### Q1. How do you design hybrid on-device and cloud routing?

**Answer**

Make routing a pure, tested function evaluated per request, with ordered rules. Privacy first: requests containing personal data that policy keeps on device never fall back to the cloud — if the device can't handle them, the feature is unavailable. Capability next: tasks that need a large model go to the cloud when online. Then cost and device state: easy tasks run on device when the model is ready and the device isn't in a low-power or thermally constrained state, otherwise in the cloud. Make "unavailable" a designed outcome with clear UI and queueing. Log the route and reason (not inputs) to monitor how often each path is taken and its quality.

---

### Q2. How do you handle device fragmentation for on-device models?

**Answer**

Measure first: benchmark latency, memory, and accuracy on a matrix of real devices, including entry-level phones common among users. Classify devices into tiers using capability checks at runtime (RAM, OS version, accelerator availability, a quick benchmark), and ship different model variants or disable heavy features per tier. Keep a CPU path that works everywhere, since accelerator support for operations varies, and fall back automatically on delegate failures. Roll out model updates by device tier and percentage, watching crash rates, memory terminations, and latency, and keep the previous model for rollback.

---

### Q3. How do you manage memory for on-device models on Android and iOS?

**Answer**

Memory-map model files so weights stay outside managed heaps and pages can be reclaimed. On Android, use direct `ByteBuffer`s for tensors, create interpreters once per feature, close them when the feature ends, and respond to `onTrimMemory`. On iOS, keep models in an actor or service, release them on memory warnings or when backgrounded, and avoid loading several large models at once. Cap context length for language models, since the KV cache grows per token. Monitor field memory terminations and peak memory per device class.

---

### Q4. How do you integrate native on-device models into Flutter and React Native apps?

**Answer**

Run inference in native code with the platform runtime (LiteRT, Core ML) and expose a small, typed interface. In Flutter, a `MethodChannel` (or Pigeon-generated API) offers `prepare`, `classify`, and `release`, passing typed arrays and small result maps; heavy work stays off the UI thread on the native side. In React Native's New Architecture, define a Turbo Module spec in TypeScript; codegen builds JSI bindings, and a hook prepares the model on mount and releases it in the effect cleanup. Keep tensors and weights in native memory, never serialise large data through the Dart or JS heap, and for camera frames process entirely natively and return only results.

---

### Q5. What security limits apply to on-device models in a payments app?

**Answer**

Anything on the device can be inspected, modified, or bypassed: the model file can be extracted, its inputs manipulated, and its outputs faked by a tampered app. So on-device models can provide convenience (card OCR) and signals (device risk indicators), but final decisions — authorisation, fraud, KYC verification — stay on the server, combining signals the client can't fully control. Don't embed secrets or proprietary data in model files. Treat on-device outputs such as an OCR'd card number as sensitive data: send it straight into the secure payment flow, never log it, and validate it server-side.

---

## Staff Engineer

### Q1. Design EduVerse's on-device AI platform for offline learning.

**Answer**

Provide a shared model manager in each app: a registry of models (ID, version, size, hash, device-tier requirements, preprocessing spec), download on demand over Wi-Fi with resumable transfers and integrity checks, storage outside purgeable caches for offline-critical models, and loading/releasing tied to feature lifecycles. Features — handwriting recognition, speech for reading practice, offline hints with a small language model plus on-device retrieval over downloaded lessons — call a hybrid router that applies privacy, capability, and device-state rules. Native implementations use LiteRT and Core ML (or OS-provided models where available), exposed to Flutter or React Native through typed bridges. A capability check assigns device tiers. Telemetry records latency, accelerator, model version, route, and failures without user content. Model updates roll out by tier and percentage with rollback, and quality is evaluated offline per model version on representative data.

---

### Q2. After an on-device model update, crash reports spiked on low-end Android phones. How do you respond?

**Answer**

Stop the rollout and roll back to the previous model for affected tiers via the model registry, which doesn't need an app release. Then investigate with crash and telemetry data sliced by device, OS version, and model version: native crashes in a delegate (an unsupported operation on a particular GPU or NPU), out-of-memory terminations from a bigger model or higher activation memory, or a preprocessing mismatch causing invalid tensor shapes. Reproduce on the affected devices. Fixes might include forcing the CPU path on those devices, shipping a smaller variant for low tiers, or correcting the version-to-preprocessing mapping. Prevent recurrence with pre-release benchmarks on low-end devices, staged rollouts by tier, and automatic rollback on crash-rate thresholds.

---

### Q3. Should PayFlow move card OCR from the cloud to the device? Make the case.

**Answer**

Yes. Today card images leave the device, which enlarges the data-protection scope, adds latency, fails offline or on poor networks, and costs server capacity. On-device OCR using the OS text-recognition APIs (Vision on iOS, ML Kit on Android) recognises card number and expiry in real time on camera frames, so images never leave the phone and the scan feels instant. Risks: accuracy varies across devices and card designs, so the user always confirms the result and can edit it, the number is validated (length, Luhn checksum) and sent directly into the secure tokenisation flow, and nothing is logged. Measure success: scan success rate, edit rate, time to complete checkout, and errors per device tier, compared against the cloud baseline in a staged rollout. Keep authorisation and fraud decisions on the server.
