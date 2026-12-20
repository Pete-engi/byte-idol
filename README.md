# Byte Idol

Turn an English prompt into a song on your own Windows PC. Choose a vocal style or an instrumental, play the result, and save a WAV or MP3. This is an early Windows preview.

> A sunny indie pop song about missing the last bus and walking home with friends. Start with muted guitar, then bring everyone in for a handclap chorus. 112 BPM.

## [Download Byte Idol for Windows x64](https://github.com/Pete-engi/byte-idol/releases/download/v1.0.0-beta.1/Byte-Idol-Setup.exe)

Use Windows x64 with a BF16-capable NVIDIA GPU, a current driver, and about 25 GB free on the system drive. Development hardware used 10 GB of VRAM. There is no CPU-only backend. First setup needs internet access. Generation runs locally without a ChatGPT account, API key, or DAW.

1. Download and run **Byte-Idol-Setup.exe**. This preview is unsigned. See the [release notes and SHA-256 checksum](https://github.com/Pete-engi/byte-idol/releases/tag/v1.0.0-beta.1) or build from source below.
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
