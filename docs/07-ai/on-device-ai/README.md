# On-Device AI

> **Volume 7 – AI**
>
> *"The fastest, most private model call is the one that never leaves the phone."*

---

## 1. Introduction

Priya studies in a village where the mobile signal drops for hours at a time. She does her maths homework on EduVerse, writing answers with her finger. Every handwritten answer used to be uploaded for recognition — which meant a spinner, then an error, whenever the network disappeared.

At the same time, PayFlow's card-scanning feature was sending photos of customers' cards to a server for text recognition. It worked, but it meant card images left the device, adding privacy and compliance risk for no real benefit.

Both problems have the same solution: run the model **on the device**.

**On-device AI** means running machine-learning models directly on the phone's CPU, GPU, or dedicated neural accelerator (**NPU**), instead of calling a server. Modern phones can recognise handwriting, scan text, translate, classify images, transcribe speech, and even run small language models — offline, instantly, and without sending data anywhere.

<!-- diagram: diagrams/01-device-vs-cloud.mmd -->
```mermaid
flowchart TB
    R["AI request"] --> D["on device<br/>private, offline, instant"]
    R --> C["cloud<br/>large models, always current"]
    D --> D2["limited by RAM,<br/>battery, model size"]
    C --> C2["needs network,<br/>costs per call"]
```

The catch is that phones have limited memory, storage, battery, and heat headroom, and they vary enormously from flagship to entry-level. This chapter explains how on-device models work, how to make them small enough, how to ship and run them, and how to combine them with the cloud.

### Learning Objectives

After completing this chapter, you will be able to:

* Decide which AI features belong on the device and which in the cloud.
* Describe the pipeline from a trained model to on-device inference.
* Explain mobile runtimes (LiteRT/TensorFlow Lite, Core ML), ready-made APIs (ML Kit, Vision), and hardware accelerators.
* Quantize weights to int8 and estimate the size and accuracy impact.
* Estimate memory and throughput limits, including for small language models.
* Ship models safely: bundling vs downloading, versioning, and integrity checks.
* Run models from Kotlin, Swift, Flutter (platform channels), and React Native (Turbo Modules).

---

## 2. Why Did On-Device AI Emerge?

### The Problem: The Cloud Isn't Always Right

| Cloud limitation | Example |
| ---------------- | ------- |
| Needs a network | Handwriting recognition fails offline |
| Round-trip latency | A camera feature that should react every frame can't wait for a server |
| Privacy and compliance | Card images, faces, or children's voices leave the device |
| Cost per call | Millions of tiny requests (autocomplete, classification) add up |
| Server capacity | Exam-night spikes hit backend GPUs |

### How On-Device ML Evolved

| Stage | Idea | Limitation |
| ----- | ---- | ---------- |
| **Cloud-only ML** | Send inputs to servers | Network, latency, privacy |
| **Mobile runtimes** (TensorFlow Lite, 2017; Core ML, 2017) | Convert trained models into compact formats that run on phones | Developers must train, convert, and optimise models themselves |
| **Neural accelerators** | Phones gain NPUs (for example, Apple's Neural Engine) | Each vendor's hardware supports different operations |
| **Ready-made APIs** (ML Kit, Apple's Vision and NaturalLanguage) | Common tasks as simple APIs with built-in models | Limited to the provided tasks |
| **Small LLMs on device** | Quantized language models and OS-provided models on supported devices | Memory, speed, and device coverage |

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    A["cloud-only ML<br/>send everything to servers"] --> B["mobile runtimes<br/>TensorFlow Lite, Core ML"]
    B --> C["neural accelerators<br/>NPUs in phones"]
    C --> D["ready-made APIs<br/>ML Kit, Vision, NaturalLanguage"]
    D --> E["small on-device LLMs<br/>and OS-provided models"]
```

> **Note:** TensorFlow Lite has been renamed **LiteRT** by Google; the `.tflite` format and APIs continue under the new name. This chapter uses "LiteRT (TensorFlow Lite)" to mean both.

---

## 3. Problem Statement

> **How can an app run useful AI models within a phone's memory, storage, battery, and thermal limits — across thousands of device models — while keeping data private and staying correct when the device can't do the job?**

### EduVerse

Offline handwriting recognition for maths answers, on-device speech recognition for reading practice, and a small on-device model for hints when offline — all on entry-level Android phones as well as new iPhones.

### PayFlow

On-device card scanning (text recognition) so card images never leave the phone, and on-device signals (for example, whether the device looks tampered with) that feed the server-side fraud decision — without ever making the final decision on the device.

### Engineering Challenge

| Application | On-device model | Constraint |
| ----------- | --------------- | ---------- |
| Messaging App | Smart suggestions | Privacy of messages |
| Video Streaming | Caption generation | Battery during playback |
| FinTech App | Card OCR | Card data must not leave the device |
| EdTech App | Handwriting recognition | Entry-level phones, offline |
| AI Assistant | Small language model | RAM and tokens per second |

Engineers must decide:

* Which features run on device, in the cloud, or both?
* How small must the model be, and how much accuracy can we lose?
* Do we bundle the model or download it?
* What happens on devices that can't run it?

---

## 4. Internal Working

### From Trained Model to Phone

<!-- diagram: diagrams/03-pipeline.mmd -->
```mermaid
flowchart TB
    T["train on servers"] --> C["convert<br/>.tflite or Core ML"]
    C --> O["optimise<br/>quantize, prune"]
    O --> S["ship<br/>bundle or download"]
    S --> R["run: load, preprocess,<br/>infer, postprocess"]
```

1. **Train** on servers with a standard framework.
2. **Convert** to a mobile format: `.tflite` for LiteRT (Android, iOS, and more) or a Core ML model package for Apple platforms.
3. **Optimise:** quantize weights (and sometimes activations), prune or distil to a smaller model, and fuse operations.
4. **Ship:** bundle in the app or download on demand (§21).
5. **Run:** load the model, **preprocess** inputs (resize, normalise, tokenize), run **inference**, and **postprocess** outputs (pick the top label, decode text).

### Runtimes and Accelerators

<!-- diagram: diagrams/04-runtime.mmd -->
```mermaid
flowchart TB
    M["model graph"] --> RT["runtime<br/>LiteRT or Core ML"]
    RT --> N["NPU / Neural Engine<br/>fastest, most efficient"]
    RT --> G["GPU<br/>parallel floats"]
    RT --> C["CPU<br/>always available"]
    N ~~~ F["unsupported ops<br/>fall back to CPU"]
```

| Platform | Runtime | Accelerator access |
| -------- | ------- | ------------------ |
| Android | LiteRT (TensorFlow Lite) `Interpreter`; ONNX Runtime Mobile and others exist | CPU by default; GPU and vendor NPU via **delegates** |
| iOS | Core ML | `MLComputeUnits`: `.cpuOnly`, `.cpuAndGPU`, `.cpuAndNeuralEngine`, `.all` |
| Both | Ready-made APIs | ML Kit (text recognition, barcode scanning, digital ink, translation …); Apple Vision, NaturalLanguage, Speech |

* A **delegate** (Android) hands supported parts of the graph to the GPU or NPU; unsupported operations fall back to the CPU, and moving data between them costs time.
* Android's older NNAPI delegate is deprecated as of Android 15; newer accelerator paths go through LiteRT's GPU/NPU support and vendor plugins.
* Core ML decides per layer where to run when `computeUnits = .all`.

> **Real hardware caveat:** The same model can run several times faster on one phone than another, and an accelerator isn't always faster for small models (dispatch overhead). Benchmark on real low-end and high-end devices, not just emulators.

### Quantization

Training uses 32-bit floats. Most weights don't need that precision. **Quantization** stores them as small integers plus a few parameters.

<!-- diagram: diagrams/05-quantization.mmd -->
```mermaid
flowchart TB
    F["float32 weights<br/>−1.2 … 2.1"] --> S["scale = range / 255<br/>zero point keeps 0.0 exact"]
    S --> Q["int8 values<br/>−128 … 127"]
    Q --> R["4× smaller<br/>small rounding error"]
```

Affine (asymmetric) int8 quantization:

```
scale      = (max − min) / 255
zero_point = round(−min / scale) − 128
q          = clamp(round(x / scale) + zero_point, −128, 127)
x ≈ scale × (q − zero_point)
```

* **Post-training quantization** converts an already trained model; it's quick, usually with a small accuracy loss.
* **Quantization-aware training** simulates quantization during training for better accuracy at low bit widths.
* **Weight-only** quantization (common for LLMs, for example 4-bit) shrinks memory; **full integer** quantization also quantizes activations so integer-only accelerators can run it.

### Hybrid Routing

<!-- diagram: diagrams/07-hybrid-routing.mmd -->
```mermaid
flowchart TB
    R["request"] --> P{"personal data?"}
    P -->|"yes"| D["on device only"]
    P -->|"no"| H{"needs large model?"}
    H -->|"yes"| C["cloud if online"]
    H -->|"no"| D2["on device if ready,<br/>else cloud"]
```

Few apps are purely on-device. A router decides per request: personal data stays on device; hard tasks go to the cloud when online; easy tasks run locally when the model is ready and the device isn't in a low-power state.

### Model Delivery

<!-- diagram: diagrams/06-delivery.mmd -->
```mermaid
flowchart TB
    M["model file"] --> B["bundled in the app<br/>works on first launch"]
    M --> D["downloaded on demand<br/>smaller app, updatable"]
    B --> B2["bigger install,<br/>update = app release"]
    D --> D2["verify hash, version,<br/>Wi-Fi, storage"]
```

| | Bundled | Downloaded on demand |
| - | ------- | -------------------- |
| First launch | Works immediately, offline | Needs a download first |
| App size | Larger for everyone | Only users who need it pay |
| Updates | App release | Server-side, versioned |
| Risks | Store size limits | Integrity, storage, metered data |

Downloaded models must be **verified** (hash or signature), **versioned** (so the app knows which labels and preprocessing go with which model), stored where the OS won't silently purge them if they're needed offline, and downloaded on Wi-Fi when large.

---

## 5. Model Representation

### Inside a Model File

<!-- diagram: diagrams/08-model-file.mmd -->
```mermaid
flowchart TB
    F["model file"] --> G["graph<br/>operations and order"]
    F --> W["weights<br/>quantized tensors"]
    G ~~~ M["metadata<br/>input shape, labels,<br/>normalisation"]
    F --> M
```

| Part | Contents |
| ---- | -------- |
| Graph | Operations (convolution, matrix multiply, attention …) and how tensors flow between them |
| Weights | The learned tensors — most of the file size |
| Metadata | Input shapes and types, normalisation (for example, pixels scaled to 0–1), output labels, version |

A **tensor** is a multi-dimensional array with a **shape** (for example `[1, 28, 28, 1]` for one 28×28 grayscale image) and a **data type** (`float32`, `int8`).

### Memory at Run Time

<!-- diagram: diagrams/09-memory-budget.mmd -->
```mermaid
flowchart TB
    T["app memory budget"] --> W["weights<br/>params × bytes"]
    T --> A["activations<br/>intermediate tensors"]
    W ~~~ K["KV cache for LLMs<br/>grows per token"]
    T --> K
    K --> O["exceed it → OS<br/>terminates the app"]
```

| Component | Size driver |
| --------- | ----------- |
| Weights | Parameters × bytes per parameter (memory-mapped where possible) |
| Activations | Intermediate tensors; depends on input size and architecture |
| KV cache (language models) | Grows with every token ([LLM §8](../llm/README.md#8-memory-and-cost)) |
| Runtime overhead | Interpreter, delegate buffers |

### Model Lifecycle

<!-- diagram: diagrams/12-lifecycle.mmd -->
```mermaid
flowchart TB
    D["download + verify"] --> L["load / compile<br/>once, cached"]
    L --> W["warm-up run"]
    W --> U["inference"]
    U --> P["memory warning or<br/>screen closed → release"]
```

Loading (and, on iOS, compiling) a model and its first inference are much slower than later runs, so apps prepare models **before** the user needs them — for example, when a quiz screen opens, not when the student submits an answer — and run one warm-up inference. Models are released when the feature closes or the OS signals memory pressure.

### Runtime Caveats

* **Android:** model weights memory-mapped from a file (or uncompressed asset) stay outside the Java heap; tensors used by the interpreter live in **native memory**, freed by `close()`.
* **iOS:** Core ML compiles models to `.mlmodelc`; compiling a downloaded model at run time takes time, so compile once and cache. Under memory pressure, iOS can terminate apps that hold large models in the background — release them.
* **Flutter / React Native:** run models in **native code** (via platform channels or Turbo Modules) and pass only small inputs and results across. Large tensors should never be serialised through the Dart or JS heap if it can be avoided.

---

## 6. Step-by-Step Execution

### Quantizing Five Weights

Take five weights from a layer: **−1.2, −0.3, 0.0, 0.45, 2.1**.

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    W["−1.2, −0.3, 0.0, 0.45, 2.1"] --> P["scale 0.012941<br/>zero point −35"]
    P --> Q["int8: −128, −58, −35, 0, 127"]
    Q --> R["restored: −1.2035, −0.2976,<br/>0.0, 0.4529, 2.0965"]
```

**Step 1: Range.** min = −1.2, max = 2.1. The range must include 0, which it does.

**Step 2: Scale.** (2.1 − (−1.2)) / 255 = 3.3 / 255 ≈ **0.012941**. Each integer step represents about 0.013.

**Step 3: Zero point.** round(1.2 / 0.012941) − 128 = round(92.73) − 128 = 93 − 128 = **−35**. The integer −35 represents exactly 0.0.

**Step 4: Quantize.** q = round(x / scale) + zero point:

| Weight | x / scale | q |
| -----: | --------: | -: |
| −1.2 | −92.73 | −128 |
| −0.3 | −23.18 | −58 |
| 0.0 | 0 | −35 |
| 0.45 | 34.77 | 0 |
| 2.1 | 162.27 | 127 |

**Step 5: Dequantize.** x ≈ 0.012941 × (q + 35): **−1.2035, −0.2976, 0.0, 0.4529, 2.0965**.

**Step 6: Error and size.** The largest error is about **0.0035** — within half a step (≈ 0.0065), as rounding guarantees. Storage drops from 20 bytes (5 × float32) to 5 bytes: **4× smaller**.

> **Simplified model:** Real converters choose ranges per tensor or per channel, handle outliers, and often quantize activations using a small calibration dataset. The arithmetic is the same.

### Running One Inference

**Step 7:** Priya draws "7". The app scales the stroke image to 28×28 grayscale, normalises pixels to 0–1, and writes them into the input tensor.

**Step 8:** The runtime runs the int8 model on the NPU or CPU in a few milliseconds and returns 10 scores.

**Step 9:** The app picks the highest score ("7", 0.97) and fills in the answer — no network involved.

---

## 7. Time Complexity and Throughput

### Classic Models

Inference cost is roughly proportional to the number of arithmetic operations, which for most layers scales with the number of parameters and the input size. A small image classifier or handwriting model typically runs in milliseconds on a modern phone.

| Factor | Effect |
| ------ | ------ |
| Parameters | More multiply-adds per inference |
| Input size | Higher resolution → more work in convolution layers |
| Precision | int8 lets accelerators do more operations per cycle and per byte read |
| Accelerator | NPU/GPU help on large layers; small models may run best on CPU |
| First run | Loading, compiling, and warming up can take much longer than steady-state inference |

### Language Models: Memory Bandwidth Bound

When a language model generates a token, it reads roughly **all** of its weights ([LLM §4](../llm/README.md#4-internal-working)). So decode speed is capped by memory bandwidth:

```
tokens per second ≤ memory bandwidth ÷ bytes read per token (≈ model size)
```

<!-- diagram: diagrams/11-throughput.mmd -->
```mermaid
flowchart TB
    W["bytes read per token<br/>≈ model size"] --> B["tokens/s ≤ bandwidth ÷ size"]
    B --> E1["1.5 GB at 50 GB/s<br/>≤ ~33 tokens/s"]
    E1 --> E2["illustrative upper bound<br/>real numbers are lower"]
```

For an illustrative 3-billion-parameter model at 4 bits (≈ 1.5 GB) on a phone with about 50 GB/s of memory bandwidth, the ceiling is about **33 tokens per second**; at 8 bits (3 GB) it halves. Real throughput is lower (compute, thermal throttling, other apps), but the bound explains why quantization speeds up generation, not just storage.

**Best case:** a small quantized model on an NPU-equipped phone — instant results.
**Worst case:** an entry-level phone, CPU-only, thermally throttled after minutes of use — slow enough that the router should prefer the cloud or a simpler feature.

---

## 8. Space Complexity

### Weights

| Illustrative model | float32 | float16 | int8 | 4-bit |
| ------------------ | ------: | ------: | ---: | ----: |
| 1 billion parameters | 4 GB | 2 GB | 1 GB | 0.5 GB |
| 3 billion parameters | 12 GB | 6 GB | 3 GB | 1.5 GB |
| Handwriting model (≈ 40 M parameters) | 160 MB | 80 MB | 40 MB | — |

### KV Cache for an On-Device LLM

For an illustrative small model with 28 layers, 4 key-value heads, a head dimension of 128, and 16-bit values: 2 × 28 × 4 × 128 × 2 = **57,344 bytes (56 KiB) per token**, so a 4,096-token context needs **224 MiB** on top of the weights.

### What Fits?

* Phones share RAM between the OS, the foreground app, and background apps. A model that needs several GB will be terminated on many devices.
* App-store download limits and users' patience make huge bundled models impractical.
* Practical rule: classic models of tens of MB run almost everywhere; LLMs of a GB or more need capable devices, careful memory management, and a fallback.

---

## 9. Advantages and Risks

**Advantages:**

* **Privacy:** data never leaves the device.
* **Offline:** features work without a network.
* **Latency:** no round trip; real-time camera and audio features become possible.
* **Cost:** no per-call server cost; scales with users' devices.
* **Resilience:** no dependency on backend capacity during spikes.

**Risks:**

* **Device fragmentation:** speed and accelerator support vary widely.
* **Resource limits:** memory pressure terminations, battery drain, thermal throttling.
* **App size:** bundled models enlarge every install.
* **Lower capability:** small models are less accurate than large hosted ones.
* **Update lag:** bundled models only update with the app.
* **Model extraction:** a model on the device can be copied; don't ship secrets or proprietary data inside it.
* **Silent quality drift:** without telemetry, nobody knows how the model performs in the field.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Affine int8 quantization and dequantization, reproducing §6.

```kotlin
import kotlin.math.abs
import kotlin.math.roundToInt

/** Affine int8 quantization parameters: real ≈ scale × (q − zeroPoint). */
data class QuantParams(val scale: Float, val zeroPoint: Int)

/** Chooses scale and zero point so [min, max] maps onto −128..127 and 0.0 is exact. */
fun quantParams(values: FloatArray): QuantParams {
    val min = minOf(values.min(), 0f)                 // the range must include zero
    val max = maxOf(values.max(), 0f)
    val scale = (max - min) / 255f
    val zeroPoint = (-min / scale).roundToInt() - 128
    return QuantParams(scale, zeroPoint)
}

fun quantize(values: FloatArray, p: QuantParams): ByteArray =
    ByteArray(values.size) { i -> ((values[i] / p.scale).roundToInt() + p.zeroPoint).coerceIn(-128, 127).toByte() }

fun dequantize(q: ByteArray, p: QuantParams): FloatArray =
    FloatArray(q.size) { i -> p.scale * (q[i] - p.zeroPoint) }

fun main() {
    val weights = floatArrayOf(-1.2f, -0.3f, 0.0f, 0.45f, 2.1f)
    val p = quantParams(weights)
    val q = quantize(weights, p)
    val back = dequantize(q, p)
    println("scale=%.6f zeroPoint=%d".format(p.scale, p.zeroPoint))
    println("int8:     ${q.joinToString()}")
    println("restored: ${back.joinToString { "%.4f".format(it) }}")
    println("max error: %.4f".format(weights.indices.maxOf { abs(weights[it] - back[it]) }))
    println("bytes: ${weights.size * 4} -> ${q.size}")
}
```

Output:

```
scale=0.012941 zeroPoint=-35
int8:     -128, -58, -35, 0, 127
restored: -1.2035, -0.2976, 0.0000, 0.4529, 2.0965
max error: 0.0035
bytes: 20 -> 5
```

What happens internally:

* `ByteArray` holds signed 8-bit values (−128..127) — exactly the int8 range — so each weight takes one byte instead of four.
* Forcing the range to include 0 guarantees that 0.0 maps to an exact integer (the zero point), which matters because padding and ReLU outputs produce many exact zeros.
* `coerceIn` clamps values that round just outside the range.
* In real models this is done per tensor or per channel by the conversion tool; the app only consumes the result.

---

## 11. Dart Example

A hybrid router: privacy rules first, then capability, then cost and device state.

```dart
enum Where { onDevice, cloud, unavailable }

/// What the app knows right now about the device and the request.
class Context {
  const Context({
    required this.online,
    required this.modelDownloaded,
    required this.batteryPercent,
    required this.lowPowerMode,
    required this.containsPersonalData,
    required this.needsLargeModel,
  });
  final bool online;
  final bool modelDownloaded;
  final int batteryPercent;
  final bool lowPowerMode;
  final bool containsPersonalData;
  final bool needsLargeModel;
}

/// Routes one AI request. Privacy rules come first, then capability, then cost.
(Where, String) route(Context c) {
  final deviceOk = c.modelDownloaded && !(c.lowPowerMode && c.batteryPercent < 20);
  if (c.containsPersonalData) {
    return deviceOk ? (Where.onDevice, 'personal data stays on device') : (Where.unavailable, 'needs on-device model');
  }
  if (c.needsLargeModel) {
    if (c.online) return (Where.cloud, 'task needs the large hosted model');
    return (Where.unavailable, 'offline and task is too hard for the small model');
  }
  if (deviceOk) return (Where.onDevice, 'free, instant, works offline');
  if (c.online) return (Where.cloud, 'on-device model missing or paused to save battery');
  return (Where.unavailable, 'offline and the on-device model is missing or paused');
}

void main() {
  const base = Context(online: true, modelDownloaded: true, batteryPercent: 80,
      lowPowerMode: false, containsPersonalData: false, needsLargeModel: false);
  final cases = {
    'hint for a maths step': base,
    'scan of a card for OCR': Context(online: true, modelDownloaded: true, batteryPercent: 80,
        lowPowerMode: false, containsPersonalData: true, needsLargeModel: false),
    'essay feedback, offline': Context(online: false, modelDownloaded: true, batteryPercent: 80,
        lowPowerMode: false, containsPersonalData: false, needsLargeModel: true),
    'hint, low battery saver': Context(online: true, modelDownloaded: true, batteryPercent: 12,
        lowPowerMode: true, containsPersonalData: false, needsLargeModel: false),
  };
  cases.forEach((name, c) {
    final (where, why) = route(c);
    print('$name -> ${where.name} ($why)');
  });
}
```

Output:

```
hint for a maths step -> onDevice (free, instant, works offline)
scan of a card for OCR -> onDevice (personal data stays on device)
essay feedback, offline -> unavailable (offline and task is too hard for the small model)
hint, low battery saver -> cloud (on-device model missing or paused to save battery)
```

What happens internally:

* Personal data **never** falls back to the cloud: if the device can't handle it, the feature is unavailable rather than leaking data.
* "Unavailable" is a real outcome; the UI must explain it ("Essay feedback needs a connection — we'll do it when you're back online").
* Returning a record `(Where, String)` keeps the reason with the decision, so it can be logged for analytics on how often each route is taken.
* In Flutter, the inputs come from connectivity, battery, and model-manager state; the router itself stays a pure, easily tested function.

---

## 12. Android Example

Running a bundled LiteRT (TensorFlow Lite) model with the `Interpreter` API.

```kotlin
import android.content.Context
import org.tensorflow.lite.Interpreter
import java.io.Closeable
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel

/**
 * Classifies a 28×28 grayscale sketch (for example, a hand-drawn digit in a maths quiz)
 * with a LiteRT / TensorFlow Lite model bundled in assets.
 */
class DoodleClassifier(context: Context, assetName: String = "digits_int8.tflite") : Closeable {
    private val interpreter: Interpreter

    init {
        val model = loadModel(context, assetName)
        val options = Interpreter.Options().setNumThreads(4)   // CPU; GPU/NPU delegates are optional add-ons
        interpreter = Interpreter(model, options)
    }

    /** Memory-maps the model so its weights aren't copied into the Java heap. */
    private fun loadModel(context: Context, name: String): MappedByteBuffer =
        context.assets.openFd(name).use { fd ->
            FileInputStream(fd.fileDescriptor).channel.use { channel ->
                channel.map(FileChannel.MapMode.READ_ONLY, fd.startOffset, fd.declaredLength)
            }
        }

    /** [pixels] are 784 values in 0..1. Returns the most likely digit and its probability. */
    fun classify(pixels: FloatArray): Pair<Int, Float> {
        require(pixels.size == 28 * 28)
        val input = ByteBuffer.allocateDirect(4 * pixels.size).order(ByteOrder.nativeOrder())
        pixels.forEach { input.putFloat(it) }
        input.rewind()
        val output = Array(1) { FloatArray(10) }               // shape [1, 10]
        interpreter.run(input, output)
        val scores = output[0]
        val best = scores.indices.maxBy { scores[it] }
        return best to scores[best]
    }

    override fun close() = interpreter.close()                 // frees native memory
}
```

What happens internally:

* `openFd` requires the asset to be stored **uncompressed** in the APK (configure `noCompress` for `.tflite` in the Gradle build if needed); the model is then memory-mapped, so its pages load lazily and don't count against the Java heap.
* `allocateDirect` creates a buffer in native memory that the interpreter can read without copying; `nativeOrder()` matches the CPU's byte order.
* This model takes float input even though its weights are int8 — the converter inserts quantize/dequantize steps at the edges. A fully integer model would take a `ByteBuffer` of int8 values instead.
* `close()` releases native tensors. Create the classifier once (for example, in a ViewModel or a singleton tied to the feature), call `classify` on `Dispatchers.Default`, and close it when the feature goes away.
* For common tasks, **ML Kit** wraps models behind simple APIs (for example, digital ink recognition for handwriting), so no model file management is needed at all.

---

## 13. Flutter Example

Flutter apps usually run models in native code and talk to them through a **platform channel**. The Dart side stays small and handles errors and fallbacks.

```dart
import 'dart:typed_data';

import 'package:flutter/services.dart';

/// Result of one on-device inference, measured on the native side.
class Prediction {
  const Prediction(this.label, this.score, this.latencyMs, this.accelerator);
  final String label;
  final double score;
  final int latencyMs;
  final String accelerator;   // e.g. "npu", "gpu", "cpu" — reported by native code
}

/// Dart side of a platform channel. The model runs in native code (LiteRT on Android,
/// Core ML on iOS); only small inputs and results cross the channel.
class OnDeviceClassifier {
  static const _channel = MethodChannel('eduverse/on_device_classifier');

  /// Loads (or downloads and verifies) the model natively. Call once, off the critical path.
  Future<bool> prepare({required String modelId, required String sha256}) async =>
      await _channel.invokeMethod<bool>('prepare', {'modelId': modelId, 'sha256': sha256}) ?? false;

  /// [pixels] is sent as a Float32List, which the standard codec transfers as a typed array.
  Future<Prediction?> classify(Float32List pixels) async {
    try {
      final r = await _channel.invokeMapMethod<String, Object?>('classify', {'pixels': pixels});
      if (r == null) return null;
      return Prediction(
        r['label'] as String,
        (r['score'] as num).toDouble(),
        r['latencyMs'] as int,
        r['accelerator'] as String,
      );
    } on PlatformException catch (e) {
      if (e.code == 'MODEL_NOT_READY') return null;     // caller falls back to the cloud or a hint
      rethrow;
    }
  }

  Future<void> release() => _channel.invokeMethod<void>('release');   // free native memory
}
```

What happens internally:

* `MethodChannel` messages are encoded by the standard codec; a `Float32List` is sent as a typed array, so 784 floats are about 3 KB — cheap to transfer.
* The model and its tensors live in **native memory** on the platform side (the Android class from §12 or the iOS class from §14), never in the Dart heap.
* `prepare` passes the expected SHA-256, so native code can verify a downloaded model before loading it.
* Reporting `latencyMs` and `accelerator` from native code feeds field telemetry: the team can see how the model performs across real devices.
* Packages exist that wrap LiteRT for Dart directly; the channel approach keeps one native implementation shared with the platform's own code.

---

## 14. iOS Example

Loading a downloaded Core ML model, compiling it once, and running predictions inside an actor.

```swift
import CoreML
import Foundation

/// Runs a downloaded Core ML model. Input name, shape, and labels come from the model's
/// own description, so the app doesn't hard-code them.
actor OnDeviceClassifier {
    private let model: MLModel
    private let inputName: String
    private let labels: [String]

    /// [compiledURL] points to a compiled `.mlmodelc` directory (see `compileIfNeeded`).
    init(compiledURL: URL, labels: [String]) throws {
        let config = MLModelConfiguration()
        config.computeUnits = .all                    // let Core ML use the Neural Engine, GPU, or CPU
        model = try MLModel(contentsOf: compiledURL, configuration: config)
        guard let name = model.modelDescription.inputDescriptionsByName.keys.first else {
            throw CocoaError(.fileReadCorruptFile)
        }
        inputName = name
        self.labels = labels
    }

    /// A model downloaded at runtime arrives uncompiled; compile it once and keep the result.
    static func compileIfNeeded(downloaded: URL, cacheDir: URL) async throws -> URL {
        let target = cacheDir.appendingPathComponent(downloaded.deletingPathExtension().lastPathComponent + ".mlmodelc")
        if FileManager.default.fileExists(atPath: target.path) { return target }
        let temp = try await MLModel.compileModel(at: downloaded)
        try FileManager.default.moveItem(at: temp, to: target)
        return target
    }

    /// Classifies 784 grayscale pixels shaped [1, 784]; returns the top label and its score.
    func classify(_ pixels: [Float]) async throws -> (label: String, score: Float) {
        let input = try MLMultiArray(shape: [1, NSNumber(value: pixels.count)], dataType: .float32)
        for (i, p) in pixels.enumerated() { input[i] = NSNumber(value: p) }
        let features = try MLDictionaryFeatureProvider(dictionary: [inputName: MLFeatureValue(multiArray: input)])
        let result = try await model.prediction(from: features)
        guard let outputName = result.featureNames.first,
              let scores = result.featureValue(for: outputName)?.multiArrayValue else {
            throw CocoaError(.coderValueNotFound)
        }
        var best = 0
        for i in 0..<scores.count where scores[i].floatValue > scores[best].floatValue { best = i }
        return (labels.indices.contains(best) ? labels[best] : "\(best)", scores[best].floatValue)
    }
}
```

What happens internally:

* `MLModel.compileModel(at:)` turns a downloaded model into an optimised `.mlmodelc` bundle; compiling is slow, so the result is cached and reused across launches.
* `computeUnits = .all` lets Core ML split the graph across the Neural Engine, GPU, and CPU; `.cpuOnly` is useful for comparisons and debugging.
* Making the classifier an **actor** serialises access to the model, so concurrent calls from different tasks are safe under Swift 6 strict concurrency.
* `MLMultiArray` holds the input tensor; `prediction(from:)` (async on iOS 17+) runs inference without blocking the main thread.
* For text recognition, Apple's **Vision** framework offers on-device OCR without a custom model — the right choice for PayFlow's card scanner.

---

## 15. React Native Example

With the New Architecture, a **Turbo Module** gives JavaScript a typed, JSI-backed interface to native inference. Codegen generates the native glue from this TypeScript spec.

```ts
// NativeOnDeviceClassifier.ts
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

/** Codegen spec for a native module that runs the model with LiteRT / Core ML. */
export interface Spec extends TurboModule {
  prepare(modelId: string, sha256: string): Promise<boolean>;
  classify(pixels: ReadonlyArray<number>): Promise<{ label: string; score: number; latencyMs: number }>;
  release(): void;
}

export default TurboModuleRegistry.getEnforcing<Spec>('OnDeviceClassifier');
```

```ts
// useDigitRecognizer.ts
import { useCallback, useEffect, useState } from 'react';
import Classifier from './NativeOnDeviceClassifier';

/** Prepares the native model while the screen is open and releases it afterwards. */
export function useDigitRecognizer(modelId: string, sha256: string) {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    Classifier.prepare(modelId, sha256)
      .then((ok) => { if (active) setReady(ok); })
      .catch(() => { if (active) setReady(false); });
    return () => {                         // cleanup: free native memory when the screen closes
      active = false;
      Classifier.release();
    };
  }, [modelId, sha256]);

  const recognize = useCallback(
    (pixels: number[]) => (ready ? Classifier.classify(pixels) : Promise.resolve(null)),
    [ready],
  );

  return { ready, recognize };
}
```

What happens internally:

* `TurboModuleRegistry.getEnforcing` loads the native module lazily through **JSI** and throws a clear error if it isn't linked — better than a silent `undefined`.
* The model, its weights, and its tensors live in the **native heap**; only the 784-number input and a small result object cross into the **JS heap** (Hermes).
* The effect cleanup calls `release()`, so a large model isn't kept in memory after the student leaves the quiz screen.
* The `active` flag ignores a `prepare` result that arrives after unmount.
* For per-frame camera features, process frames entirely in native code (for example, a camera frame-processor plugin) and send only results to JavaScript.

---

## 16. FinTech Example

### PayFlow On Device

| Feature | On-device role | What stays on the server |
| ------- | -------------- | ------------------------ |
| Card scanning | OCR of card number and expiry with the OS text-recognition APIs; image never uploaded | Tokenisation and authorisation |
| Document capture for onboarding | Edge detection, blur and glare checks before upload | Verification decision |
| Device risk signals | Signals such as emulator or tampering indicators, collected locally | The fraud decision, combining many signals |
| Merchant receipt categorisation | Small on-device classifier for offline bookkeeping | Sync and reporting |

### Rules

* **The device informs; the server decides.** On-device models can be inspected or tampered with, so they never make final security or payment decisions.
* **Don't upload what you don't need.** If OCR extracts the card number on device, the image needn't leave it.
* **Handle extracted data like typed data.** A scanned card number is still card data; it goes straight into the secure payment flow and isn't logged.

---

## 17. EdTech Example

| EduVerse feature | On-device approach |
| ---------------- | ------------------ |
| Handwritten maths answers | Digital ink recognition (for example, ML Kit), works offline |
| Reading practice | On-device speech recognition where available; children's audio stays on the phone |
| Offline hints | A small model (or OS-provided model on supported devices) gives short hints; long explanations wait for the cloud |
| Photo of homework | On-device crop and enhancement; OCR before optional upload |
| Low-end phones | Device-capability check at first launch; heavier features fall back to the cloud or are hidden |
| Data plans | Models download on Wi-Fi, per subject, with progress and a size shown first |

---

## 18. AI Example

### Small Language Models on Phones

| Consideration | Guidance |
| ------------- | -------- |
| Size | Billions of parameters need 4-bit quantization to fit in RAM; even then, only capable devices qualify |
| Speed | Bounded by memory bandwidth (§7); keep answers short |
| Context | The KV cache grows per token; cap context length |
| Quality | Good for short, constrained tasks (rewriting, classification, simple hints); weaker at deep reasoning and facts |
| Grounding | Pair with on-device retrieval over downloaded lessons ([RAG](../rag/README.md)) instead of trusting the model's memory |
| OS-provided models | Some platforms offer built-in on-device language models on supported devices (for example, Apple's Foundation Models framework and Android's ML Kit generative AI APIs); availability varies by device and OS version, so always check and fall back |

### Telemetry for On-Device Models

* Log latency, accelerator used, model version, device class, and failures — **not** user inputs.
* Track how often the router chooses device, cloud, or unavailable.
* Ship model updates gradually (by device class and percentage), watching crash rates and memory terminations ([Observability](../../08-system-design/observability/README.md)).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a camera translation feature, you would run text detection on device for real-time frames and send only extracted text to the cloud when needed. |
| **Stripe** | If designing a card-scanning SDK, you would recognise card details on device so images never leave the phone. |
| **Juspay** | If designing a payments SDK for many device classes, you would keep on-device models small and feature-detect accelerators at runtime. |
| **Paytm** | If designing offline expense categorisation, you would ship a small on-device classifier and sync results later. |
| **Physics Wallah** | If designing offline doubt-solving, you would use a small on-device model for short hints and defer full explanations to the cloud. |
| **Teachmint** | If designing handwriting input for quizzes, you would use on-device digital ink recognition so it works without a network. |

---

## 20. Architecture Insight

A Staff Engineer treats on-device AI as a **portfolio decision**: each feature is placed on the device, in the cloud, or both, based on privacy, latency, cost, and the device fleet.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Placement | Device — private, offline, free per call | Cloud — capable, current |
| Precision | int8 / 4-bit — small, fast | float16 — more accurate, bigger |
| Delivery | Bundled — instant, bigger app | Downloaded — smaller app, updatable |
| Accelerator | NPU/GPU — fast on big models | CPU — predictable, universal |
| Coverage | All devices with a simple model | Capable devices with a better model |

How experienced teams apply this:

* **Route per request:** privacy first, then capability, then cost and device state.
* **Quantize and measure** accuracy on real data before shipping.
* **Download large models on demand**, verified and versioned, on Wi-Fi.
* **Benchmark on low-end devices** and gate features by device capability.
* **Collect privacy-safe telemetry** and roll out model updates gradually.

Experienced engineers ask:

> "What happens on our slowest supported phone, offline, at 15% battery?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's handwriting recognition model is 40 MB (int8). About a third of students use handwritten answers. The app is currently 60 MB.

**Should the team:**

* **Option A** — Bundle the model in the app so it works immediately for everyone?
* **Option B** — Download it on demand the first time a student opens handwritten input (on Wi-Fi, with progress), verify its hash, cache it, and update it from the server?

<!-- diagram: diagrams/13-decision.mmd -->
```mermaid
flowchart TB
    Start["40 MB handwriting model<br/>used by some students"] --> A
    Start --> B
    subgraph A["Option A — bundle in the app"]
        A1["every install grows"] --> A2["updates need<br/>an app release"]
    end
    subgraph B["Option B — download on demand"]
        B1["fetch on first use, Wi-Fi"] --> B2["verified, versioned,<br/>updatable"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A works on first launch, even offline, but it adds 40 MB to every install — two-thirds larger — including for the two-thirds of students who never use handwriting. Larger downloads reduce install rates on slow connections and cheap data plans, and every model improvement needs an app release that many students install late.

Option B keeps the app small and puts the cost only on students who use the feature. The model can improve without an app release, by device class and in gradual rollouts. The downside — no handwriting until the download completes — is handled by prompting the download when a student enrols in a course that uses handwritten answers, and by falling back to typed answers until it's ready. Integrity checks and versioning keep it safe.

EduVerse chooses **Option B**. Tiny, essential models (a few MB) that must work on first launch remain bundled.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| LiteRT (TensorFlow Lite) documentation | Conversion, quantization, delegates |
| Core ML documentation | Model conversion, compute units, performance |
| ML Kit documentation | Ready-made on-device APIs for Android and iOS |

---

## Chapter Summary

* On-device AI runs models on the phone's CPU, GPU, or NPU for privacy, offline use, low latency, and zero per-call cost.
* Models are trained on servers, converted (LiteRT / Core ML), optimised (quantized), shipped, and run with preprocessing and postprocessing.
* int8 quantization stores weights as scale × (q − zero point): 4× smaller with a small, bounded error.
* Language-model decode speed is bounded by memory bandwidth ÷ model size; memory is weights + activations + KV cache.
* Download large models on demand with integrity checks and versioning; bundle only small essential ones.
* Route per request: personal data stays on device, hard tasks go to the cloud, and the device informs but never makes final security decisions.
* Benchmark on real low-end devices and collect privacy-safe telemetry.

**Next chapters:** [Large Language Models](../llm/README.md) · [RAG](../rag/README.md) · [Agents](../agents/README.md)
