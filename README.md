# Song Lab

Turn an English prompt into a song on your own Windows PC. Choose a vocal style or an instrumental, play the result, and save a WAV or MP3. The [Pete-engi project](https://github.com/Pete-engi/song-lab) is a pre-release source build.

> A sunny indie pop song about missing the last bus and walking home with friends. Start with muted guitar, then bring everyone in for a handclap chorus. 112 BPM.

## Try it

Use Windows x64 with a BF16-capable NVIDIA GPU, a current driver, and about 25 GB free on the system drive. Development hardware used 10 GB of VRAM. There is no CPU-only backend. First setup needs internet access. Generation runs locally without a ChatGPT account, API key, or DAW.

1. Build the installer below. Run **Song Lab Setup.exe** under your regular Windows account.
2. Choose Reed, Kai, Ivy, June, Miles, or Luz. These are style descriptions. Voice identity can vary between takes. Choose **Instrumental** to skip lyrics.
3. Enter your prompt, choose a length, and click **Create song**. Start with 45 seconds. The first run offers to download the runtime and models.
4. Listen in **My songs** and save a copy. The app keeps a 48 kHz stereo WAV and a 256 kbps MP3 locally. See [data and privacy](PRIVACY.md) before sharing screenshots or logs.

## How it works

I used Codex to help write and test the Windows interface and Python pipeline. Song Lab coordinates pretrained models. It does not train a new music model or call Codex during rendering.

| Stage | Implementation |
| --- | --- |
| Plan | [quickjob.py](engine/quickjob.py) reads duration, tempo, key and style and picks a seed. |
| Lyrics | [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) writes lyrics locally for vocal tracks. |
| Music | [ACE-Step 1.5 Turbo in Diffusers format](https://huggingface.co/Runware/acestep-v15-turbo-diffusers) generates the arrangement and initial singing together. |
| Optional voice pass | With locally prepared singer references, [HTDemucs](https://huggingface.co/adefossez/HTDemucs) separates the lead, [Wav2Vec2](https://docs.pytorch.org/audio/stable/pipelines.html) helps align words, and [SoulX-Singer](https://huggingface.co/Soul-AILab/SoulX-Singer) sings the aligned part. Timing failures can leave the initial mix in place. |
| Finish | [create.py](engine/create.py) handles levels, fades and encoding. WPF handles playback and export. |

This community package excludes all recordings, previews and aligned voice profiles. The optional pass is inactive in the stock build. Its code is included for developers. No standalone voice pack is distributed. Pronunciation and lyric accuracy vary.

## Build on Windows

Install Python 3.11 x64 with pip and a working python command, PowerShell and .NET Framework 4.8 with its C# compiler and WPF. From a fresh checkout run

```powershell
.\package.ps1
```

[build.ps1](build.ps1) compiles the WPF app and checks the window. [package.py](package.py) assembles the app, scripts, licenses and uv into an embedded ZIP. [Installer.cs](Installer.cs) extracts it per user and creates a Start menu shortcut during normal installation. The build also runs a hidden extraction and window check. This checks packaging, not GPU inference. Local builds are unsigned.

The app uses uv for private Python and PyTorch installs. See [dependencies](engine/locked.txt), [runtime setup](SongLab.cs) and [model downloads](engine/setup.py). Some downloads rely on upstream defaults. Build results may change over time.

## Credits and scope

Original code and documentation are available under [MIT](LICENSE). Thanks to Qwen, ACE-Step, Runware, Meta, PyTorch, Hugging Face, Soul AI Lab and Astral. See [third-party notices](THIRD_PARTY.md) for installer contents and model terms. The optional vocal pass requires a separate SoulX-Singer checkout and prepared voice profiles.

## Verification

Run `python -m unittest discover -s tests` after packaging to include the archive checks. Run the app with `--player-test` followed by a WAV or MP3 path to test muted playback. On a clean Windows machine verify downloads, vocal and instrumental generation, both save dialogs and library persistence.
