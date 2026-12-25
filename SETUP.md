# Setting up on Windows, step by step

No programming knowledge needed. You copy a command, paste it, press **Enter**, and wait for it to finish before doing the next one.

## Before you start

You need:

- a Windows 10 or 11 PC, ideally with an NVIDIA graphics card (without one it still works, but slowly)
- at least 15 GB of free space, plus room for your videos
- a good internet connection (several GB are downloaded)
- a **paid Claude account** (Pro, Max, Team or Enterprise; the free plan does not include Claude Code)
- a **Google account** for Antigravity

## How to open PowerShell

Press the **Windows key**, type `PowerShell`, and click **Windows PowerShell**. A blue or black window opens. Commands go in there.

- To paste, **right-click** inside the window.
- A command is finished when you see the line starting with `PS C:\` again.
- If Windows asks "Do you want to allow this app to make changes?", click **Yes**.

## Step 1: Install Git

Git downloads this project.

```powershell
winget install --id Git.Git -e
```

If it asks you to agree to terms, type `Y` and press Enter.

**Now close PowerShell and open it again.**

## Step 2: Download the project

```powershell
cd $HOME
git clone -b windows-low-spec https://github.com/h4k5r/video-pipeline.git
cd video-pipeline
```

You now have a folder at `C:\Users\<your name>\video-pipeline`.

## Step 3: Run the setup

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

This can take 10 to 30 minutes. It installs the video tools. At the end it prints a few checks:

| You see | Meaning |
|---|---|
| `NVIDIA encoder: ok` | good |
| `NVIDIA encoder: not working` | it will work, but slower |
| `Tamil shaping: ok` | good |
| `agy: NOT FOUND` | normal at this point; do step 4 |

## Step 4: Install Antigravity (watches your videos)

```powershell
irm https://antigravity.google/cli/install.ps1 | iex
```

**Close PowerShell and open it again**, then sign in. A web browser opens; choose your Google account.

```powershell
agy login
```

## Step 5: Install Claude Code (does the editing)

```powershell
irm https://claude.ai/install.ps1 | iex
```

Nothing shows while it downloads. When it finishes, **close PowerShell and open it again**.

## Step 6: Check everything

```powershell
git --version
ffmpeg -version
agy --version
claude --version
```

Each should print a version number. If one says "not recognized", see [Problems](#problems).

## Step 7: Edit your first video

1. Open File Explorer and go to `C:\Users\<your name>\video-pipeline\raw`.
2. Copy your video into that folder. A simple name without spaces is easiest, for example `myvideo.mp4`.
3. Open PowerShell and start Claude:

   ```powershell
   cd $HOME\video-pipeline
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

```powershell
cd $HOME\video-pipeline
git pull
uv sync
```

## Problems

| What you see | What to do |
|---|---|
| `... is not recognized` | Close PowerShell and open it again. If it still happens, restart the PC. |
| `winget is not recognized` | Install "App Installer" from the Microsoft Store. |
| `running scripts is disabled` | Use the full command in step 3, including `-ExecutionPolicy Bypass`. |
| `agy` still not recognized | It is installed in `%LOCALAPPDATA%\agy\bin`. Add that folder to your PATH, or ask Claude to do it. |
| Anything else | Copy the whole error message and paste it to Claude. |

## Your privacy

Your video is uploaded to **Google** so that Antigravity can watch it, and Claude sends the text and still pictures it reads to **Anthropic**. Don't use private or sensitive footage without telling Claude to keep it off Gemini.
