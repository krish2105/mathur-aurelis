# Export settings

The measured values of every finished file are in `video/checks.json` and in the [quality report](QA_REPORT.md).

| Setting | Reel, large | Reel, small | 30-second cut | Archive master |
|---|---|---|---|---|
| File | `MATHUR_AURELIS_INSTAGRAM_REEL_1440x2560_30FPS.mp4` | `MATHUR_AURELIS_INSTAGRAM_REEL_1080x1920_30FPS.mp4` | `MATHUR_AURELIS_30S_CUT_1080x1920_30FPS.mp4` | `MATHUR_AURELIS_ARCHIVAL_MASTER_1440x2560.mp4` |
| Picture | 1440 x 2560, 9:16 | 1080 x 1920, 9:16 | 1080 x 1920, 9:16 | 1440 x 2560, 9:16 |
| Codec | H.264 High, two passes | H.264 High, two passes | H.264 High, two passes | H.264 High 4:2:2, 10 bit |
| Colour | yuv420p, BT.709 | yuv420p, BT.709 | yuv420p, BT.709 | yuv422p10, BT.709 |
| Bit rate aimed at | 12 Mbps, at most 24 | 9 Mbps, at most 24 | 10 Mbps, at most 24 | By quality (CRF 12) |
| Pace | 30 frames a second, constant | the same | the same | the same |
| Key frames | Every second at the latest, closed groups | the same | the same | Every second at the latest |
| Sound | AAC, stereo, 48 kHz, 256 kbps | the same | the same | AAC, stereo, 48 kHz, 320 kbps |
| Starts before fully loaded | Yes (faststart) | Yes | Yes | Yes |

## Why these

- Meta's page for developers allows H.264, 23 to 60 frames a second, up to 25 Mbps and up to 1920 pixels across for Reels. All three upload files stay inside that.
- 30 frames a second, because every frame is a real picture. A 60 label would need invented frames.
- The small version comes from the large master, so it is scaled down, never up.
- Important text stays between y 358 and y 1664, and at least 86 pixels from the sides, at 1440 x 2560. Meta's ads guide asks for the top 14%, the bottom 35% and 6% at each side to stay clear. The guide is written for ads and is used here as the careful choice.

## Which one to upload

Use the 1440 x 2560 file. If Instagram or the phone refuses it, use the 1080 x 1920 file. In the Instagram app, turn on "Upload at highest quality" if your version offers it.

Sources: [Meta for Developers, Reels specifications](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media/), [Meta Ads Guide, Instagram Reels](https://www.facebook.com/business/ads-guide/update/video/instagram-reels), both read on 23 December 2026.
