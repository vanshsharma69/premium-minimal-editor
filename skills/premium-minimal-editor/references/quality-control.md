# Quality control

Always on the rendered file, not on the timeline.

**Pass 1, technical:** `PSE qc <project>`. It checks size, fps, codec, length, black or frozen frames, loudness, true peak, clipping, speech still understandable (transcribes the finished video and compares words), captions against speech, real clicks, too sharp s-sounds, and makes contact sheets. Any FAIL must be fixed. If a check looks wrong, prove it with the waveform or the picture before you change the check.

**Pass 2, creative:** open the contact sheets, then dense frames (every frame or every second frame) of the first 3 seconds, every transition and every big graphic. Look once at phone size (about 360 px wide), and at least four frames at full size: contact sheets hide cut-out faults, objects in the corners and a bad skin tone (all three happened in tests). Compare one graded frame with the raw frame. Ask:
- Is the topic clear with the sound off after 2 seconds?
- Is any text cut off, on the face, hard to read, or misspelt?
- Any hair or edge errors around the cut-out? Any black border during movement?
- Next to the reference (`PSE look <project> --mine ...`): is ours as clean, as big, as well placed and as smooth? Fix the largest difference first.
  Typical fault from the first tests: small text and an almost still picture for 2 s, while professional reels show bigger text and a visible change about every half second. Look for such flat stretches first.
- Does each effect help? Remove the weakest two.
- Is there a calm moment, and one moment people remember?

**Score /100 with evidence:** hook 15, cutting 15, captions 15, motion and transitions 15, sound 20, colour 10, polish 10. Aim for 90 or more, but write the honest number. You cannot hear, so sound points rest on measurements; say that. Fix, render again, repeat the two passes until no critical fault is left. Report what is still weak.
