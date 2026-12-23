# Kawsar TTS Lab for Mac

Text to speech and voice cloning on Apple Silicon Macs. Mac edition by **Kawsar Mahmud**, built on open-source code under the MIT licence; the original copyright notice is in `LICENSE`.

## You need

- A Mac with an Apple chip (M1 or newer). Intel Macs do not work.
- macOS 13.3 or newer.
- 16 GB of memory is comfortable. 8 GB is tight: close other apps first.
- About 10 GB of free disk space for OmniVoice.

## Start

1. Unzip, and move the folder to your home folder.
2. Double-click `Start Kawsar TTS Lab.command`.
3. The first time, macOS blocks it because it is not from the App Store. Press Done, open **System Settings > Privacy & Security**, scroll down and press **Open Anyway**.
4. A Terminal window opens, fetches a private copy of Python (20 MB) and opens the app in the browser. Keep that window open; closing it stops the app.
5. On the **Models** page press **Install** next to OmniVoice (about 5.2 GB, once).

If recording does not work in Safari, open the same address in Chrome, or upload an audio file.

## Which model

| Model | Bangla | Commercial use | Runs on |
|---|---|---|---|
| OmniVoice | Yes | **No** (CC-BY-NC) | PyTorch, Metal |
| Chatterbox | No | Yes (MIT) | audio.cpp, Metal |
| VoxCPM2 | No | Yes (Apache 2.0) | audio.cpp, Metal |

Clone only your own voice, or a voice you have permission to use.

## Remove

Delete the folder. Everything the app downloads or makes stays inside it.

## Changed from the Windows edition

Mac start file; Apple Silicon builds of the engine, Python and PyTorch, each pinned by checksum; Metal instead of CUDA and Vulkan; hardware detection for macOS; Bangla as a first choice; full-precision retry if Apple graphics return an empty clip.
