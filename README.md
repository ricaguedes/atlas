# Atlas

**32 skills for Claude Code and Codex: video production, visual identity and design systems, licensed media, social content, product photos, business documents, websites, mobile and desktop apps, and zero-downtime migrations.**

[Leia em português](README.pt-BR.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · MIT

## Install

Pick **one** way (mixing them duplicates the skills):

```bash
# 1. Claude Code plugin (inside Claude Code)
/plugin marketplace add ricaguedes/atlas
/plugin install atlas@atlas-skills

# 2. Any agent (Claude Code, Codex and others), in the terminal
npx skills add ricaguedes/atlas

# 3. Zip: download atlas-vX.Y.Z.zip from Releases
#    (github.com/ricaguedes/atlas/releases), unzip, enter the folder and run
bash instalar.sh                                                # Mac/Linux
powershell -ExecutionPolicy Bypass -File .\instalar.ps1         # Windows
```

Then open a **new** conversation. Start with the `atlas` skill: for any request to create or improve something for a business or client, it routes you to the right skill. The skills are written in Brazilian Portuguese (pt-BR); trigger phrases work in Portuguese and English.

## What is inside

| Family | Skills | What they do |
|---|---|---|
| **Base** (9) | `atlas` (portal), `estudio`, `identidade`, `design`, `acervo`, `migrar`, `professor`, `criar-skill`, `sabatina` | Routing; clients, brands and seasons; logo, palette and brand guide; design system and tokens from the brand; stock photo/video/music/SFX/3D with the license recorded; migrate what works without stopping it; learn a topic step by step; create or add your own skills, registered in Atlas; stress-test a plan (answers most questions itself, asks only real doubts) |
| **Video** (10) | `video` (entry point), `video-editar`, `video-roteiro`, `video-audio`, `video-motion`, `video-3d`, `video-ia`, `video-vfx`, `video-gameplay`, `video-revisao` | Reels, stories, shorts and ads, from raw footage, gameplay recordings or from scratch, rendered with HyperFrames (Remotion for 3D characters and VFX) |
| **Sites and apps** (4) | `planejamento-projeto-web`, `web-escalar`, `app`, `programar` | Plan and build sites, stores and systems; later move from Supabase/Vercel to your own server without downtime; mobile apps (Expo, app stores, OTA) and desktop apps (Electron); every coding task fixed at the source, no patches, smallest diff, with proof |
| **Business** (3) | `conteudo`, `documentos`, `fotos-produto` | Social posts and carousels; proposals, quotes, contracts and decks; clean, consistent product photos |
| **Creation** (6) | `criatividade`, `copy`, `roteiro-viral`, `roteiro`, `artes`, `thumbnail` | Professional graphic design (flyers, folders, business cards, banners, static ads) with print-ready PDFs; click-worthy video thumbnails; ideas and campaign concepts that escape the obvious; persuasive copy (ads, sales pages, e-mail) within Brazilian ad law; viral short-video scripts with hooks and metrics; long and spoken scripts (YouTube, VSL, institutional, lessons, podcasts) written for the ear |

```text
request ──> atlas (portal) ──> estudio (who is the client? brand, season, preferences)
              │
              ├─ video ──> roteiro ──(you approve)──> editar / motion / 3d / ia / vfx ──> audio ──> revisao ──> final MP4
              │               └── acervo (licensed stock) · design (theme.ts)
              ├─ identidade (logo, palette) ──> design (design system, tokens)
              ├─ planejamento-projeto-web ──> design system ──> plan ──> build ──> web-escalar (phase 2)
              ├─ app (mobile: Expo, stores, OTA · desktop: Electron)
              ├─ conteudo · documentos · fotos-produto (use the client's brand)
              ├─ migrar (any "swap X for Y without stopping")
              ├─ professor (learn a topic)
              ├─ criar-skill (create or add your own skills)
              └─ sabatina (stress-test a plan before doing it)
```

The agent asks only what matters, shows the script for your approval, and only then produces. Before spending on paid AI it shows the cost.

## Example requests

- `Make a 30-second reel for the launch of the Christmas cake from Bakery X`
- `I have a folder with videos of the job site, cut the silences and make a vertical video with captions`
- `Animate the logo of Bakery X with the text "Fresh batch every day"`
- `Cut the person out of this video and put the title behind them`
- `Find a royalty-free song for the reel`
- `Create the visual identity of Bakery X`
- `I want to build an online store for Bakery X`
- `Make a mobile app for Bakery X and publish it on Google Play`
- `My site on Supabase got expensive, I want to move to my own server`
- `Write the Instagram caption and a 7-slide carousel about the new cake`
- `Make a commercial proposal for the client` / `Clean up the product photos on a white background`
- `Teach me Remotion from scratch`
- `Create the client Bakery X` / `Christmas season for Bakery X, Nov 15 to Dec 26` / `Forget the transition preference`

## Your preferences stay yours

The studio saves how you work, each client's brand and each season in plain text files **outside** the skills:

- Mac/Linux: `~/.config/estudio` · Windows: `%USERPROFILE%\.config\estudio`
- Files: `eu.md` (you), `clientes/<name>/marca.md`, `preferencias.md`, `temporadas/`, `historico.md`.
- Precedence: your request > the project's `DESIGN.md` > season > client > you > skill defaults.
- The agent learns only from what **you** say, choose or correct, tells you in one line what it saved, and forgets on request ("forget X").
- **Updating never erases them.** The installers never touch that folder; a skill with the same name that is not from Atlas, and the old `video-remotion`, are moved (never deleted) to `~/.config/estudio/backup-skills/`.

## Install options

- `instalar.sh` / `instalar.ps1` ask (y/N) whether they may add a 3-line block, between `<!-- atlas:inicio -->` and `<!-- atlas:fim -->`, to `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md` telling the assistant to use the `atlas` skill. It creates the file if missing, replaces the block if it exists, saves a `.bak` first and never touches the rest. `--sim` accepts without asking, `--nao` skips it (PowerShell: `-Sim`, `-Nao`).
- Uninstall: `bash desinstalar.sh` (Windows: `.\desinstalar.ps1`) removes the Atlas skills (identified by a marker file) and that block. It never touches `~/.config/estudio`. Installed through the plugin or `npx skills`? Remove it the same way you installed it (`/plugin uninstall atlas@atlas-skills`, `npx skills remove`).

## Requirements

- Claude Code or Codex.
- Python 3.9+ (`python3`; on Windows `python` or `py`). Pillow (product photos) only when needed: the skill shows the install command.
- Node 22+: video, sites and apps.
- ffmpeg: video.
- Chrome, Edge or Chromium: PDFs, carousels, logo previews and screenshots (`documentos`, `conteudo`, `identidade`, `design`).
- Free local voice and transcription on Mac: `brew install cmake espeak-ng`.
- Each skill checks what is missing and shows how to install it on Mac and Windows.
- Developed and tested on macOS. Windows is supported by design (paths, `python`/`py`, PowerShell installer) but not yet tested end to end. Some VFX routes use macOS-only tools and have a cross-platform alternative.

## Optional API keys

Without keys everything works through the free route (less quality in some steps). With a key the agent uses paid or rate-limited services and always shows the cost first. Never paste a key in the chat or in a project file; set an environment variable.

| Service | Variable | Used for |
|---|---|---|
| Google AI Studio (Gemini) | `GEMINI_API_KEY` | AI images and clips (Nano Banana, Veo), TTS |
| ElevenLabs | `ELEVENLABS_API_KEY` | Voices |
| fal | `FAL_KEY` | Heavy VFX (alternative to Replicate) |
| Replicate | `REPLICATE_API_TOKEN` | Heavy VFX |
| Pexels, Pixabay, Unsplash | `PEXELS_API_KEY`, `PIXABAY_API_KEY`, `UNSPLASH_ACCESS_KEY` | Stock photo and video |
| Freesound | `FREESOUND_API_KEY` | Sound effects |
| Sketchfab | `SKETCHFAB_API_TOKEN` | 3D models |

The open sources work without any key. Mac: `echo 'export GEMINI_API_KEY="paste-here"' >> ~/.zshrc`. Windows: `setx GEMINI_API_KEY "paste-here"`. Restart the terminal and the agent.

## Video engines and licenses

Video is rendered with [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0, no seat limit). 3D characters and VFX still use [Remotion](https://www.remotion.dev): free for individuals and companies of up to 3 people; larger teams need a license ([remotion.dev/license](https://www.remotion.dev/license)). Atlas copies no third-party code; models and tools are downloaded when used, each with its own license (recorded in the project's `licencas.md`).

## Contributing

Found a problem or have an idea? **Open an issue.** The agent can help: `estudio.py propor "your idea"` only writes it to `~/.config/estudio/propostas.md` (nothing is sent), then you paste it into a new issue. Rules for changing skills (size budgets, style, single source of truth) are in [CONTRIBUTING.md](CONTRIBUTING.md); run `python3 scripts/checar_pacote.py` before a pull request.

## License

[MIT](LICENSE) © 2026 ricaguedes
