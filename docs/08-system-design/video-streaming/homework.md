# Video Streaming — Homework

## Exercise 1

A lesson is 50 minutes long. Calculate the data used to watch it at 360p (800 kbps), 480p (1,400 kbps), and 720p (2,800 kbps). A student has a 1.5 GB daily data pack. Which renditions let her watch two lessons a day?

## Exercise 2

The ladder has renditions at 400, 800, 1,400, 2,800, and 5,000 kbps. A player uses an 80% safety factor. For bandwidth estimates of 600, 1,200, 2,000, 3,600, and 7,000 kbps, which rendition does it choose?

## Exercise 3

A player has 6 seconds buffered and starts downloading a 4-second, 720p (2,800 kbps) segment while bandwidth is 1,000 kbps. How long does the download take, and does playback stall? If so, for how long? What would happen at 480p?

## Exercise 4

EduVerse expects 30,000 concurrent viewers for a live class, with an average delivered bitrate of 1.6 Mbps. Estimate the CDN bandwidth, and the data transferred during a 60-minute class.

## Exercise 5

A library has 5,000 hours of lessons. The ladder's total bitrate across all renditions is 10.4 Mbps. Estimate storage for all renditions. If AV1 renditions (about 30% smaller) are added alongside H.264, how much more storage is needed?

---

# Model Homework Answers

### Exercise 1

Data = kbps × seconds ÷ 8. 50 minutes = 3,000 s.

| Rendition | Calculation | Data |
| --------- | ----------- | ---: |
| 360p | 800,000 × 3,000 ÷ 8 | 300 MB |
| 480p | 1,400,000 × 3,000 ÷ 8 | 525 MB |
| 720p | 2,800,000 × 3,000 ÷ 8 | 1,050 MB |

Two lessons: 600 MB at 360p and 1,050 MB at 480p both fit within 1.5 GB; 720p (2.1 GB) doesn't. A data-saver cap at 480p lets her watch both.

---

### Exercise 2

| Estimate | 80% | Chosen rendition |
| -------: | --: | ---------------- |
| 600 | 480 | 400 kbps (240p) |
| 1,200 | 960 | 800 kbps (360p) |
| 2,000 | 1,600 | 1,400 kbps (480p) |
| 3,600 | 2,880 | 2,800 kbps (720p) |
| 7,000 | 5,600 | 5,000 kbps (1080p) |

---

### Exercise 3

Segment size at 720p: 2,800 kbps × 4 s = 11,200 kb. At 1,000 kbps: **11.2 s** to download.

The buffer holds 6 s and drains while downloading, so it empties after 6 s; playback **stalls for 11.2 − 6 = 5.2 s** before the segment arrives.

At 480p: 1,400 × 4 = 5,600 kb → **5.6 s**, which is under the 6 s buffer — no stall (the buffer drops to 0.4 s, then gains 4 s). The right move is to step down further, to 360p (3.2 s), to rebuild the buffer.

---

### Exercise 4

Bandwidth: 30,000 × 1.6 Mbps = **48,000 Mbps = 48 Gbps**.

Data: 48 Gbps × 3,600 s = 172,800 Gb ÷ 8 = **21,600 GB ≈ 21.6 TB** for the hour.

---

### Exercise 5

Per content hour: 10.4 Mbps × 3,600 ÷ 8 = 4,680 MB ≈ **4.68 GB**. For 5,000 hours: ≈ **23.4 TB**.

AV1 renditions at 70% of the size: 0.7 × 23.4 ≈ **16.4 TB** more (total ≈ 39.8 TB). Storage is usually much cheaper than CDN egress, so the extra storage pays off if enough viewers' devices can play AV1.
