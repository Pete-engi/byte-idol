# Data and privacy

The English vocal check runs locally. Its report in the song folder includes machine transcripts of attempted performances and word differences. These may contain private lyrics. Avoid posting raw reports. The local checker does not send audio to a transcription API.

The agent workflow runs the renderer locally. Your agent provider may receive prompts, file paths, tool output or audio you share with it. Check its settings before using private material. Agent outputs go to the Music/Byte Idol folder under your home directory unless you choose another destination. Each take stores its prompt and settings with the audio. The following storage paths describe the optional Windows app.

Byte Idol has no account system, hosted generation endpoint or built-in analytics. Ordinary generation uses local models. Initial installation contacts software and model hosts including Python package indexes, GitHub, PyTorch and Hugging Face. Those services can see connection metadata such as IP address and requested files. The launcher disables implicit Hugging Face token use and filters several common credential variables. This is not a security sandbox.

The community app stores its runtime and models under `%LOCALAPPDATA%\ByteIdol\App-1.0`. Songs, prompts, lyrics, job settings and render logs live under `%LOCALAPPDATA%\ByteIdol\Songs`. The app also saves the last selected style. Files are ordinary local files without app-level encryption. Backups, sync tools and people with local access may see them. Deleting the app leaves songs in place. Remove unwanted song folders separately and check exported copies.

Generated voice samples live under `%LOCALAPPDATA%\ByteIdol\Auditions`. They use a fixed sample lyric. Each comparison group stores its favorite locally.

For bug reports, describe the symptom, Windows version, GPU family and the failing step. Use a made-up prompt. Never post raw logs, account tokens, home directory paths, your song library or an uncropped desktop. Check screenshots for usernames and notifications. Use recordings you have permission to share.

For maintainers, build from a clean checkout. Review the staged file list, diff, commit identity, archive members and release assets separately. Ignore rules cannot protect a file already tracked. Keep build tools, runtime caches, recordings and test output out of Git. Test new builds in a separate Windows account with an empty library before release.
