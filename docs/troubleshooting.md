# Troubleshooting

Start with `python <skill folder>/scripts/setup_studio.py <studio>`. BAD lines must be fixed; `--` lines explain small differences.

| Problem | What to do |
|---|---|
| `ffmpeg not found` | Install it, then open a new terminal or restart the Claude app. |
| "this FFmpeg has no ..." | You have a small build. Install the full one: `winget install Gyan.FFmpeg`. |
| Python is too old or too new | Install 3.12 next to it and run the setup with `py -3.12`. |
| "No approved style" | This is on purpose. Choose one of the five directions first. |
| The first transcript takes long | It downloads the speech model (1.5 GB) once. |
| Cut-outs are very slow | Without an NVIDIA card they run on the processor. Choose a direction with less "behind the head", or let it run. |
| The computer runs out of memory | Close the browser and other programs, then render again. Finished parts are kept. |
| Face or text detector stops | It restarts itself up to three times. If a message asks for it, restart Windows. |
| Captions show a wrong name | Tell Claude the right spelling. Speech recognition does not know names. |
| Text is cut off or covers the face | Tell Claude the time ("at 0:12"). The check should stop this, so please open an issue, too. |

Still stuck? [Open an issue](../../../issues) with the output of the setup. Remove private paths first.
