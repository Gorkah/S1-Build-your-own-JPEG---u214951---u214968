# P2 · Exercise 7: AI pipeline

## Pipeline

1. **Issue (written by us):** [#1 Reuse of the `_read_video_upload()` function for all the video endpoints](https://github.com/Gorkah/S1-Build-your-own-JPEG---u214951---u214968/issues/1)
2. **Implementation (AI agent):** commit `0b63dd3` on branch `fix/video-upload-validation`: `/video/info` and `/video/tracks` now use `_read_video_upload()`, plus tests for empty (400) and oversized (413) uploads.
3. **Pull request:** [#2 Validate all uploaded video endpoints (closes #1)](https://github.com/Gorkah/S1-Build-your-own-JPEG---u214951---u214968/pull/2). The branch was updated with `main` (merge commit) because `main` had been refactored in the meantime. The only conflict was in `test_video.py`, where both sides had added tests; we kept both.
4. **AI review (a different AI: Claude Opus via Devin):** [review on PR #2](https://github.com/Gorkah/S1-Build-your-own-JPEG---u214951---u214968/pull/2). It recommends merging. Its main finding is that the third point of the issue (checking that the upload really is a video) is only enforced later by ffprobe in the FFmpeg container, not by the API.

## Tests

`docker compose run --rm api pytest -q` on the PR branch: **92 passed, 5 skipped**.

## Our decision

We will merge we have read the issue, the diff and the AI review.
- The PR fix a bug: video/info and video/tracks accepted empty and unlimited uploads.
- The change is very small aprox. 2 lines but important for security and user experience.
- It's tested and passed all the tests.
- We can agree the AI review that the issue only is part solved because checking the file is really a video occurs later, in the FFMPEG container, but this is not a security problem.
- We don't accept finding the #3 in this PR, because it would change the image endpoints that are unrelated to that issue.

Follow-up issue for the missing part: [#3 Check that uploaded files really are videos before calling FFmpeg](https://github.com/Gorkah/S1-Build-your-own-JPEG---u214951---u214968/issues/3).
