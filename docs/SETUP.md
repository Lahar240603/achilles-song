# Phase 0 setup notes

What each tool is, why the project needs it, and how to check it works. Written 2026-11-30 on an
Apple M5 MacBook Pro, 16 GB, macOS 26.

## The folder name

The folder is `Achilles' Song`: it has a space and an apostrophe. In zsh, always wrap it in
double quotes:

```bash
cd "$HOME/Desktop/Achilles' Song"
```

Single quotes would break on the apostrophe, and no quotes would split it into two arguments at
the space. The GitHub repo is named `achilles-song` (lowercase, hyphen) so URLs and clone paths stay
clean. The local folder name doesn't have to match the repo name.

## Toolchain

| Tool | What it is | Why we need it | Verify |
|---|---|---|---|
| Xcode Command Line Tools | Apple's compiler (`clang`), linker, SDK headers, without the full Xcode app | Everything that compiles C/C++ (our ring buffer, pybind11, some pip packages) uses it | `xcode-select -p` prints `/Library/Developer/CommandLineTools` |
| Homebrew | macOS package manager. Installs into `/opt/homebrew` on Apple Silicon | One command to install and upgrade every native tool below | `brew --version` |
| Git | Version control | The repo | `git --version` |
| CMake | Generates build files for C/C++ projects | Phase 3 C++ code and gtest | `cmake --version` |
| Python 3.12 | Homebrew's Python (`python3.12`). The system `python3` is Apple's 3.9: don't use it | Backend, pipeline, benchmarks | `python3.12 --version` |
| llama.cpp | C/C++ LLM inference engine using Metal on the GPU. Ships `llama-cli` (chat in terminal), `llama-server` (OpenAI-compatible HTTP API), `llama-bench` (throughput benchmark) | Phase 1 LLM runtime | `llama-cli --version` |
| whisper.cpp | Same author and same `ggml` tensor library as llama.cpp, but for Whisper speech-to-text. Ships `whisper-cli`, `whisper-server`, `whisper-stream` | Phase 2 STT | `whisper-cli --help` |
| PostgreSQL 17 | Relational database. pgvector gets added on top in Phase 6 | Memory (Phase 5) and RAG (Phase 6) | `/opt/homebrew/opt/postgresql@17/bin/psql --version` |
| gh | GitHub's CLI. Handles login and repo creation | Pushing the repo | `gh --version` |

Notes:
- `postgresql@17` is "keg-only": Homebrew doesn't put `psql` on your PATH, to avoid clashing with
  other versions. It's **installed but not running**. Don't start it until Phase 5
  (`brew services start postgresql@17`). Running it now just costs RAM.
- The models that llama.cpp and whisper.cpp run are separate downloads (GGUF for LLMs, `ggml-*.bin`
  for Whisper). They go in `models/`, which git ignores.

## Python environment

```bash
cd "$HOME/Desktop/Achilles' Song"
source .venv/bin/activate        # prompt shows (.venv); `deactivate` leaves it
which python                     # should point inside .venv
```

A **virtualenv** (`.venv/`) is a private copy of the Python interpreter plus its own `site-packages`.
`pip install` inside it doesn't touch the system or other projects, so each project pins its own
versions. It's machine-specific (absolute paths baked in) and large, so it's git-ignored. Anyone
cloning the repo recreates it.

## Repo hygiene

- `.gitignore`: keeps `.venv/`, `models/`, `*.gguf`, `*.bin`, `*.wav`, builds, and `.env` out of git.
  A 2.5 GB model in git history would be there forever (even after deletion) and GitHub rejects files
  over 100 MB.
- `pre-commit`: a framework that runs checks every time you `git commit`. If a check fails or
  rewrites a file, the commit stops, and you `git add` the fixes and commit again. Configured in
  `.pre-commit-config.yaml`:
  - `ruff-check` (Python linter, with `--fix`) and `ruff-format` (Python formatter). Rules live in
    `pyproject.toml`.
  - `clang-format` for C/C++, style in `.clang-format` (Google base, 4-space indent, 100 cols).
  - Housekeeping: trailing whitespace, end-of-file newline, YAML syntax, and a block on any file over
    1 MB (a second guard against committing models).
  - Run manually anytime: `pre-commit run --all-files`.
- Empty folders contain a `.gitkeep`, because git tracks files, not directories.

## GitHub (one-time)

```bash
gh auth login        # GitHub.com → HTTPS → login with a web browser
gh auth setup-git    # lets plain `git push` use gh's credentials
```
