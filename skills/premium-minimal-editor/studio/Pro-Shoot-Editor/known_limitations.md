# Known limitations

## Engine
- Windows 10 and 11 only: the text and face detector is part of Windows. Without an NVIDIA card everything works, but cut-outs and transcripts are much slower.
- Cut-out edges: very fine loose hair in front of a similar colour can look slightly soft. A chair or an object that touches the person can be cut out together with them.
- Zooms above about 1.3x look soft on 1080p footage.
- Real 3D objects, liquid or cloth effects, face or body changes, and object removal are not part of the engine. Text "in the scene" follows the picture frame, there is no camera tracking.
- Music is made by code. It is original and free to use, but simpler than produced library music. Any file with a licence can be used instead.
- Cleaning removes steady noise and some room tail. It cannot remove a second voice, wind bursts or strong echo.
- Whisper writes some Hinglish in Hindi letters and mishears names; captions need a check by eye.
- The raw-cut helper finds repeated takes by comparing words. It cannot judge which take is acted better, and it keeps the last one.
- The detector built into Windows sometimes stops answering. It is restarted automatically, up to three times; if that fails, a message asks for a Windows restart.

## Knowledge
- The tutorial was studied by its transcript and single pictures, not frame by frame. Sizes and timings of the style are judged by eye.
- Sound is measured, not heard. Fonts are named as "similar to". No retention numbers are claimed.
- The examples use English speech. Hindi and Hinglish captions were tested for font and layout, not in a full example reel.

## Same result?
- The same `timeline.json` with the same footage gives the same edit: same cuts, words, timing, colours and sound. Another graphics card or browser build can shift single pixels by a shade.
- For a new video Claude makes the choices together with you, so two people with the same clip can end up with different edits, as with any editor.
