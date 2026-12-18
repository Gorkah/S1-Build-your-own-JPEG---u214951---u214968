# GOP explorer – comparison

10 s of `bbb_sunflower_1080p_30fps_normal.mp4` (300 frames) re-encoded with libx264 (`-crf 23 -preset veryfast -sc_threshold 0 -b_strategy 0`) for each `-g`/`-bf` pair. Sizes are per-frame packet sizes from ffprobe.

| -g | -bf | Frames | I | P | B | Avg I size (B) | Avg P size (B) | Avg B size (B) | Total size (KB) | First 30 frames |
|---|---|---|---|---|---|---|---|---|---|---|
| 250 | 0 | 300 | 2 | 298 | 0 | 73787 | 8941 | 0 | 2746 | IPPPPPPPPPPPPPPPPPPPPPPPPPPPPP |
| 250 | 2 | 300 | 2 | 100 | 198 | 77426 | 14457 | 2079 | 1965 | IBBPBBPBBPBBPBBPBBPBBPBBPBBPBB |
| 30 | 2 | 300 | 10 | 100 | 190 | 64884 | 13372 | 2096 | 2328 | IBBPBBPBBPBBPBBPBBPBBPBBPBBPBP |
| 12 | 3 | 300 | 25 | 75 | 200 | 72575 | 11254 | 2240 | 3034 | IBBBPBBBPBBPIBBBPBBBPBBPIBBBPB |

Explanation:
What is every type of frame:
I - Intra frame autocompress like a JPEG image, less efficient and the biggest
P - Predicted frame Uses previos frame to compress, using movement vectors
B - Bi-predicted frame Uses previous and next frame to compress, using movement vectors. It looks previous and futures coincidences making a better compression.

-g controls how many frames are between I frames. A shorter GOP means more I frames and better quality but larger file size. This means that the video can go to other frames faster.

-bf how many b frames can be used. More b usually reduces the size, but more coding power is needed.