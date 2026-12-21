# Byte Idol

Make music with **Codex or Claude Code** on a Windows PC. Describe a song, choose a vocal style and ask for up to three takes. Your agent runs the local engine and returns links to MP3s, WAVs and lyrics. The desktop interface is optional.

## Share this prompt

Paste this into a local coding agent with terminal access.

> Use https://github.com/Pete-engi/byte-idol to make two 45-second versions of a sunny indie pop song about missing the last bus with friends. Use June and a handclap chorus. Clone the repo, read its Byte Idol skill, check my GPU and explain any downloads before setup. Run locally and link both MP3s.

**Requirements** — Windows x64, a BF16-capable NVIDIA GPU with current drivers, roughly 25 GB free and internet for first setup. Development hardware had 10 GB VRAM. No CPU-only backend. GitHub hosts the code. The PC runs the music models. Your coding agent may send prompts or tool output to its provider and may require its own account. The renderer requires no API key.

## Run from the repository

Clone or download this repository and open its root in your agent. The project includes [Codex instructions](.agents/skills/byte-idol/SKILL.md) and [Claude Code instructions](.claude/skills/byte-idol/SKILL.md). No global skill installation is required. See [Codex skills](https://developers.openai.com/codex/skills/) and [Claude Code skills](https://code.claude.com/docs/en/skills).

**Codex**

~~~text
$byte-idol Make two country takes about a rainy county fair with Reed.
~~~

**Claude Code**

~~~text
/byte-idol Make a 45-second instrumental with muted trumpet and brushed drums.
~~~

### Manual setup and verification

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run the following in PowerShell from a fresh checkout. Setup downloads Python, PyTorch, dependencies and models. Review [third-party terms](THIRD_PARTY.md) first.

~~~powershell
.\setup-agent.ps1
& .\.venv\Scripts\python.exe .\byte_idol.py 'A bright pop chorus about a midnight train' --voice june --seconds 45 --versions 2
~~~

Use `--plan` to check the request without generating. Use `--output` for a custom destination. Each run creates a new folder under your home Music/Byte Idol folder by default. Progress goes to stderr. The final JSON lists each take's files. Do not publish these files without reviewing them.

For a reviewed performance, pass `--lyrics "lyrics.txt"` with a vocal style. Use a UTF-8 file with section labels like `[Verse 1]` and `[Chorus]` and one phrase per line. This skips automatic writing. The singer may still change, omit or repeat words. Listen through each take before sharing.

### Checking the performance

For standard English vocal tracks, the renderer transcribes the mix locally with Whisper and compares the words in order. A mismatch triggers another performance. Short lines can share a phrase on retries. Byte Idol keeps the closest match out of up to three attempts per version (two for tracks over a minute). This adds time. A matching first take ends the search early. Instrumentals, previews, extensions and the optional custom voice pass skip this check.

The local `check.json` contains automatic transcripts, word differences and the zero-based selected attempt. The lower score indicates fewer estimated differences. It's a ranking heuristic. Background music, accents and intentional vocal effects can confuse the checker. When differences remain, the app shows a warning and the agent returns a review note. Listen before sharing.

For an older checkout, update the source and rerun `setup-agent.ps1` to fetch the English checker (about 1 GB). Existing desktop users can reuse the installed app's engine without opening a window. Older desktop engines lack the new checks, so use the updated checkout and its own environment for those features.

~~~powershell
$python = "$env:LOCALAPPDATA\ByteIdol\App-1.0\runtime\cpython-3.11.18-windows-x86_64-none\python.exe"
& $python .\byte_idol.py 'Acoustic guitar at sunrise' --desktop --voice instrumental --seconds 30
~~~

## Optional Windows desktop app

1. Build from source using the instructions below. Run the locally built **Byte Idol Setup.exe**.
2. Click **Try an example** or describe your idea. Leave the defaults in place for one 45-second song. First use offers to download the runtime and models.
3. Under **Versions**, choose 1, 2 or 3. Click **Create song** or **Create 2 versions**. When it finishes, press **Play** in **My songs**.

## Five ways to use Byte Idol

| Feature | How to use it |
| --- | --- |
| The Audition | Pick Reed, Kai, Ivy, June, Miles or Luz. Click **Hear** to generate a 15-second sample. The first preview takes time. Later previews use the local cache. These are styles, so vocal identity can vary. |
| The Studio | In **Create**, describe a song, choose a length and optionally select **Instrumental only**. |
| The Showdown | Choose two or three versions. Each uses the same lyrics with a different musical seed. In **My songs**, switch with **Play version 2** and use **Pick favorite**. A star marks the favorite in that group. |
| The Encore | **Extend by 30 seconds** adds a musical ending. **Generate again with new lyrics** starts again from the prompt. Each saves a new copy. |
| The Stage | In **My songs**, play, seek, read lyrics or export a 48 kHz stereo WAV or 256 kbps MP3. |

The Windows app keeps its own library under `%LOCALAPPDATA%\ByteIdol\Songs`. Previous development builds keep their own libraries. See [data and privacy](PRIVACY.md) before sharing screenshots or logs.

## How it works

I used Codex to help write and test the Windows interface and Python pipeline. Byte Idol coordinates pretrained models. It does not train a new music model or call Codex during rendering.

| Stage | Implementation |
| --- | --- |
| Plan | [quickjob.py](engine/quickjob.py) reads duration, tempo, key and style and picks a seed. |
| Lyrics | [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) writes lyrics locally for vocal tracks. |
| Music | [ACE-Step 1.5 Turbo in Diffusers format](https://huggingface.co/Runware/acestep-v15-turbo-diffusers) generates the arrangement and initial singing together. |
| Optional voice pass | With locally prepared singer references, [HTDemucs](https://huggingface.co/adefossez/HTDemucs) separates the lead, [Wav2Vec2](https://docs.pytorch.org/audio/stable/pipelines.html) helps align words, and [SoulX-Singer](https://huggingface.co/Soul-AILab/SoulX-Singer) sings the aligned part. Timing failures can leave the initial mix in place. |
| Finish | [create.py](engine/create.py) handles levels, fades and encoding. WPF handles playback and export. |

The package excludes recordings and aligned voice profiles. Previews are synthesized locally. The optional pass is inactive in the stock build. Its integration code is included for developers. Pronunciation and lyric accuracy vary.

## Build on Windows

Install Python 3.11 x64 with pip and a working python command, PowerShell and .NET Framework 4.8 with its C# compiler and WPF. From a fresh checkout run

```powershell
.\package.ps1
```

[build.ps1](build.ps1) compiles the WPF app and checks the window. [package.py](package.py) assembles the app, scripts, licenses and uv into an embedded ZIP. [Installer.cs](Installer.cs) extracts it per user and creates a Start menu shortcut during normal installation. The build also runs a hidden extraction and window check. This checks packaging, not GPU inference. Local builds are unsigned.

The app uses uv for private Python and PyTorch installs. See [dependencies](engine/locked.txt), [runtime setup](ByteIdol.cs) and [model downloads](engine/setup.py). Some downloads rely on upstream defaults. Build results may change over time.

## Credits and scope

Original code and documentation are available under [MIT](LICENSE). Thanks to Qwen, ACE-Step, Runware, Meta, PyTorch, Hugging Face, Soul AI Lab and Astral. See [third-party notices](THIRD_PARTY.md) for installer contents and model terms. The optional vocal pass requires a separate SoulX-Singer checkout and prepared voice profiles.

## Verification

Run `python -m unittest discover -s tests` after packaging to include the archive checks. Run the app with `--player-test` followed by a WAV or MP3 path to test muted playback. On a clean Windows machine verify downloads, vocal and instrumental generation, both save dialogs and library persistence.
