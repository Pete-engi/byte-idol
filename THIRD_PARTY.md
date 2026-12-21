# Distribution boundary

The root MIT license covers the original application, glue code, scripts and documentation. Keep the copyright and license with copies. It grants no rights to third-party assets, recordings, names, model parameters or generated music.

## Included in the Windows installer

The application build adds only the Windows x64 executable from [uv 0.14.0](https://pypi.org/project/uv/0.14.0/) and its two supplied license texts. [Astral distributes uv](https://github.com/astral-sh/uv) under MIT or Apache-2.0. We use the MIT option and retain the upstream copyright and both license files in the tools directory. The builder checks the binary digest. Recheck notices and the digest when upgrading. No uv binary is committed to Git.

## Downloaded on the user's computer

The runtime and dependencies are installed directly from their providers. See the Python package list in [locked.txt](engine/locked.txt) and model revisions in [setup.py](engine/setup.py). Their licenses apply independently, including to Python, PyTorch, CUDA components, Diffusers, Transformers and audio codecs. Do not distribute the installed directory as a portable build.

| Resource | Review |
| --- | --- |
| [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | Model card specifies Apache-2.0. Fetched for lyrics. |
| [Whisper small.en](https://huggingface.co/openai/whisper-small.en) | Downloaded separately for local English transcription and take comparison. The model is excluded from the repository and installer. |
| [ACE-Step 1.5 Turbo conversion](https://huggingface.co/Runware/acestep-v15-turbo-diffusers) | Fetched for music. The [upstream code license](https://github.com/ace-step/ACE-Step-1.5) does not establish terms for every converted weight. No explicit redistribution license was found on the conversion card. Keep weights out of builds and confirm terms before a public launch. |
| [SoulX-Singer](https://github.com/Soul-AILab/SoulX-Singer), [HTDemucs](https://huggingface.co/adefossez/HTDemucs), [Wav2Vec2](https://docs.pytorch.org/audio/stable/pipelines.html) | Optional developer integration. The stock build excludes third-party singing code, voice recordings, alignment files and all model weights. Verify individual terms and voice permissions before adding any of them. |

Build from a fresh checkout and review the ZIP member list against package.py. Never attach a runtime, cache, voice pack or song library to a release. This inventory describes the supplied source and installer only.
