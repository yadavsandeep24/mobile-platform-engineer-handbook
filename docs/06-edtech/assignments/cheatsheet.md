# Assignments — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Model | Assignment + per-student submissions + overrides |
| Capture | Crop, sample-decode, compress, PDF, save first |
| Upload | Presigned direct to storage; resumable chunks |
| Submission time | Server time at upload-session creation |
| Deadlines | Instant + school zone ID |
| History | Versioned submissions |
| Grading | Rubric; raw score and penalty shown separately |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Upload file of size S | O(S) |
| Resume after failure | O(S − committed) |
| SHA-256 checksum | O(S) |
| Downscale image | O(pixels) |
| Late penalty | O(1) |
| Rubric score | O(criteria) |

## Platform Tools

| Platform | Background upload | Image processing |
| -------- | ----------------- | ---------------- |
| Android | WorkManager (network constraint) | `BitmapFactory` with `inSampleSize` |
| iOS | Background `URLSession` from file | ImageIO thumbnails |
| Flutter | Plugins over WorkManager / URLSession | Native resize plugins |
| React Native | Native background uploader modules | Native resize modules |

## Production Checklist

- [ ] Work saved to durable app storage before upload
- [ ] Upload runs in the background, not tied to a screen
- [ ] Presigned URLs: short expiry, one object key, size and type limits
- [ ] Resumable uploads for large files; completion idempotent by session ID
- [ ] Checksum verified; malware scanned; photo metadata stripped
- [ ] Submission time from server at session creation; grace period
- [ ] Deadlines stored as instants with zone IDs; overrides supported
- [ ] Submissions versioned; files private with signed downloads
- [ ] AI grading suggestions require teacher confirmation; disagreement monitored
- [ ] Monitoring: save-to-submitted time, failure reasons by device and network, lost submissions
