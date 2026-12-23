# Quality report

Checked on 23 December 2026, on the finished files.

## Files

| | Reel, large | Reel, small | 30-second cut | Archive master |
|---|---|---|---|---|
| Picture | 1440x2560 | 1080x1920 | 1080x1920 | 1440x2560 |
| Frames | 1800 | 1800 | 900 | 1800 |
| Frames a second, constant | 30, yes | 30, yes | 30, yes | 30, yes |
| Length | 60.0 s | 60.0 s | 30.0 s | 60.0 s |
| Codec | H.264 High level 5.0 | H.264 High level 5.0 | H.264 High level 5.0 | H.264 High 4:2:2 level 5.0 |
| Pixels, scan | yuv420p, progressive | yuv420p, progressive | yuv420p, progressive | yuv422p10le, progressive |
| Colour tags | BT.709 | BT.709 | BT.709 | BT.709 |
| Average and peak bit rate | 12.3 and 21.1 Mbps | 9.2 and 16.2 Mbps | 10.3 and 19.2 Mbps | 59.1 and 78.6 Mbps |
| Size | 91.9 MB | 69.4 MB | 38.5 MB | 443.6 MB |
| Sound | AAC 2 channels 48000 Hz 256 kbps | AAC 2 channels 48000 Hz 256 kbps | AAC 2 channels 48000 Hz 256 kbps | AAC 2 channels 48000 Hz 320 kbps |
| Loudness | -14.0 LUFS | -14.0 LUFS | -13.9 LUFS | -14.0 LUFS |
| Loudest peak | -4.1 dBFS | -4.1 dBFS | -4.0 dBFS | -4.1 dBFS |
| Starts before fully loaded | yes | yes | yes | yes |
| Decoding errors | none | none | none | none |
| Black gaps | none | none | none | none |
| Silent gaps | none | none | none | none |

The closing credit stands still for about two seconds. That is on purpose. No other part of the film stands still.

## Picture

| Check | How | Result |
|---|---|---|
| Right car, colours, emblem, proportions | First, middle and last frame of every shot, in both films | Pass |
| Broken or missing frames | All 852 rendered frames compared with their neighbours, whole and in 144 blocks | Pass, after damaged frames were rendered again |
| Flashes and flicker | Every frame of both films against the frames around it | Pass. Only fast camera moves and the rising digits stand out |
| Text inside Instagram's clear area | Edges of all title text measured | Pass: x 143 to 1292 and y 420 to 1525, allowed 86 to 1354 and 358 to 1664 |
| Names, credit and spelling | Read on screen | Pass |
| Browser window, pointer or debug text visible | Every shot | None. The ring that marks a tap is drawn on purpose |
| Plays in a browser | Six seconds of each upload file in Chrome | Pass, 0 to 2 of 184 frames dropped |

## Numbers

| Check | Result |
|---|---|
| 60, 250 and 1.6 in the film against the raw data | Same. Recounted from the raw rows with a separate script |
| Charts against the raw data | Same |
| Browser checks of the app shown in the film | 130 of 130 passed |
| Unit tests | 41 of 41 passed |

## Found and fixed on the way

- More than 50 rendered frames were black or torn, most likely because the computer ran short of graphics memory. They were rendered again, and the script now catches this by itself.
- In the scroll story the camera cut through the bodywork. The chapter is now shown in three stretches.
- In the cabin a sun blind cut through the roof. The camera now looks lower.
- The closing emblem appeared on top of the moving name. It now waits.
- In the short cut the third number was readable for only half a second. It now holds for more than one.
- The report claimed six page loads at 10 megabits where four and five were finished. The test was repeated in full.

## Not checked

- **Nobody has listened to the film yet.** Loudness, peaks, gaps and the balance between voice and music were measured, not heard. Listen once with headphones and once on a phone before posting, above all to how the names are said.
- The film was not uploaded to Instagram, which compresses every video again.
- It was not played on a phone.
