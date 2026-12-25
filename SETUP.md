# Setting up on Linux, step by step

No programming knowledge needed. You copy a command, paste it, press **Enter**, and wait for it to finish before doing the next one.

## Before you start

You need:

- a Linux PC running Ubuntu (or similar) with an **NVIDIA graphics card** and its driver; rendering does not work without one
- at least 15 GB of free space, plus room for your videos
- a good internet connection (several GB are downloaded)
- a **paid Claude account** (Pro, Max, Team or Enterprise; the free plan does not include Claude Code)
- a **Google account** for Antigravity

On Windows, use the guide on the `windows-low-spec` branch instead.

## How to open a terminal

Press **Ctrl + Alt + T**. Commands go in the window that opens.

- To paste, press **Ctrl + Shift + V**.
- A command is finished when the line ending in `$` comes back.
- If it asks for your password, type it and press Enter. Nothing shows while you type.

Check the graphics card driver:

```bash
nvidia-smi
```

It should show your card. If it says "command not found", install the driver with `sudo ubuntu-drivers install`, then restart.

## Step 1: Install the tools

```bash
sudo apt update
sudo apt install -y git curl ffmpeg fontconfig fonts-noto-core libfribidi0
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Close the terminal and open it again.**

## Step 2: Download the project

```bash
cd ~
git clone https://github.com/h4k5r/video-pipeline.git
cd video-pipeline
```

You now have a `video-pipeline` folder in your home folder.

## Step 3: Set up the project

```bash
uv sync
```

This can take several minutes.

## Step 4: Install Antigravity (watches your videos)

```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

**Close the terminal and open it again**, then sign in. A web browser opens; choose your Google account.

```bash
agy login
```

## Step 5: Install Claude Code (does the editing)

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Nothing shows while it downloads. When it finishes, **close the terminal and open it again**.

## Step 6: Check everything

```bash
git --version
ffmpeg -version
agy --version
claude --version
```

Each should print a version number. If one says "command not found", see [Problems](#problems).

## Step 7: Edit your first video

1. Open your file manager and go to `video-pipeline/raw` in your home folder.
2. Copy your video into that folder. A simple name without spaces is easiest, for example `myvideo.mp4`.
3. Open a terminal and start Claude:

   ```bash
   cd ~/video-pipeline
   claude
   ```

   The first time, sign in through the browser and agree to trust the folder.

4. Type what you want in normal language. For example:

   > Follow WORKFLOW.md. Edit raw/myvideo.mp4. It is in Tamil. Make it vertical, cut mistakes and gaps, remove the green screen and add graphs for the main points. Show me a preview first.

5. Claude will first ask you about the style, titles, graphics and captions. Pick a suggestion, or type your own idea.
6. Claude may ask permission before running something. Read it, then approve it.
7. Your preview appears in the `out` folder. Watch it and tell Claude what to change, for example "the cut at 0:45 is too sudden".
8. When you are happy, say "render the final video".

The first video takes longer because a speech recognition model is downloaded.

**To match another video's style,** put an example in the `reference` folder and mention it in your request.

## Getting updates

```bash
cd ~/video-pipeline
git pull
uv sync
```

## Problems

| What you see | What to do |
|---|---|
| `command not found` | Close the terminal and open it again. If it still happens, restart the PC. |
| `nvidia-smi` fails, or an error mentions `nvenc` | The NVIDIA driver is missing. Run `sudo ubuntu-drivers install` and restart. |
| Anything else | Copy the whole error message and paste it to Claude. |

## Your privacy

Your video is uploaded to **Google** so that Antigravity can watch it, and Claude sends the text and still pictures it reads to **Anthropic**. Don't use private or sensitive footage without telling Claude to keep it off Gemini.
