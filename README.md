# penv

Finds a Python virtual environment in the current directory and activates it.

## Installation

```bash
pip install -e .
```

## Usage

Since Python scripts cannot modify the parent shell's environment, you need to use `eval` or `source` to activate the virtual environment:

```bash
# Using eval (recommended)
eval "$(penv)"

# Or using process substitution
source <(penv)
```

### Shell Alias

For convenience, add this to your aliases (`~/.bashrc`, `~/.zshrc`, etc):

```bash
alias venv='eval "$(penv)"'
```

Then you can simply run:

```bash
venv
```

## Options

```
-d, --directory DIR   Directory to search (default: current directory)
--depth N             Maximum search depth (default: 1)
-l, --list            List all found virtual environments
-s, --select N        Select the Nth environment if multiple are found
-q, --quiet           Only output the activation command
```

## How It Works

1. **Priority search**: First checks for common venv names (`.venv`, `venv`, `env`, `.env`) in the directory
2. **Deep search**: Then recursively searches subdirectories up to the specified depth
3. **Validation**: Verifies each candidate by checking for `bin/activate` (Unix) or `Scripts/activate` (Windows)

If multiple environments are found, it uses the first one by default. Use `--list` to see all found environments, and `--select N` to choose a specific one.