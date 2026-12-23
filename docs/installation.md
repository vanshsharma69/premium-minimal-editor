# Installation

## 1. Programs

| Program | Where | Check |
|---|---|---|
| Claude Code | https://code.claude.com/docs/en/setup | `claude --version` |
| Python 3.11 to 3.13 (3.12 is tested) | https://www.python.org/downloads/ (tick "Add to PATH") | `python --version` |
| Node.js 18 or newer | https://nodejs.org | `node --version` |
| FFmpeg, **full** build | `winget install Gyan.FFmpeg` | `ffmpeg -version` |

Open a new terminal after installing, so that the programs are found.

## 2. The skill

In Claude Code:

```
/plugin marketplace add vanshsharma69/premium-minimal-editor
/plugin install premium-minimal-editor@premium-minimal-editor
```

## 3. The studio

The studio is the folder where the engine and your projects live. Start a new session and write:

`Set up the Premium Minimal Editor on this computer`

Claude runs the setup for you after your yes. By hand it is one command:

```
python <skill folder>/scripts/setup_studio.py C:\premium-minimal-editor-studio --install --sounds
```

| Download | Size |
|---|---|
| Node packages and a small browser for drawing | about 500 MB |
| Python packages (PyTorch, speech recognition, OpenCV) | about 3 GB with an NVIDIA card, 1 GB without |
| Cut-out model IS-Net | 180 MB |
| SFX Kit by Wyzowl, 320 sounds, CC0 (`--sounds`) | 120 MB |
| Speech model, with the first transcript | 1.5 GB |

Without `--install` the setup only checks your computer and copies the files.

## 4. Test it

In the studio folder:

```
.venv\Scripts\python Pro-Shoot-Editor\validation\engine_test.py
.venv\Scripts\python Pro-Shoot-Editor\validation\same_result.py
```

The second one draws frames of the example on your computer and compares them with ours.

## Update

`/plugin marketplace update premium-minimal-editor`, then write `Update the studio`. Your projects, footage, references and saved preferences stay.

## Remove

`/plugin uninstall premium-minimal-editor@premium-minimal-editor`, then delete the studio folder. **Your projects and finished videos are in that folder: copy them first.** Working files are in the studio's `cache` folder; you can empty it at any time, it fills itself again.
