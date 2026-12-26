#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const rootDir = path.resolve(__dirname, "..");
const isWin = process.platform === "win32";
const venvDir = path.join(rootDir, ".venv");
const venvPython = isWin
  ? path.join(venvDir, "Scripts", "python.exe")
  : path.join(venvDir, "bin", "python");

function ensureVenv() {
  if (fs.existsSync(venvPython)) {
    return venvPython;
  }

  console.log("[warung] First-time setup: creating Python environment...");
  const uvCheck = spawnSync("uv", ["--version"], { stdio: "ignore", shell: isWin });

  if (uvCheck.status === 0) {
    let r = spawnSync("uv", ["venv", "--python", "3.13", venvDir], {
      cwd: rootDir,
      stdio: "inherit",
      shell: isWin,
    });
    if (r.status !== 0) {
      r = spawnSync("uv", ["venv", "--python", ">=3.11,<3.14", venvDir], {
        cwd: rootDir,
        stdio: "inherit",
        shell: isWin,
      });
    }
    if (r.status === 0) {
      const pip = spawnSync(
        "uv",
        ["pip", "install", "--python", venvPython, "-r", path.join(rootDir, "requirements.txt")],
        { cwd: rootDir, stdio: "inherit", shell: isWin }
      );
      if (pip.status === 0 && fs.existsSync(venvPython)) {
        return venvPython;
      }
    }
  }

  // Fallback to system python / py if uv is unavailable.
  const pyCmd = isWin ? "py" : "python3";
  const pyArgs = isWin ? ["-3", "-m", "venv", venvDir] : ["-m", "venv", venvDir];
  const mk = spawnSync(pyCmd, pyArgs, { cwd: rootDir, stdio: "inherit", shell: isWin });
  if (mk.status === 0 && fs.existsSync(venvPython)) {
    const pip = spawnSync(
      venvPython,
      ["-m", "pip", "install", "-r", path.join(rootDir, "requirements.txt")],
      { cwd: rootDir, stdio: "inherit", shell: isWin }
    );
    if (pip.status === 0) {
      return venvPython;
    }
  }

  console.error(
    "[warung] Could not set up Python environment automatically.\n" +
      "Please install uv (https://docs.astral.sh/uv/) or run install.sh / install.cmd."
  );
  process.exit(1);
}

const pythonBin = ensureVenv();
const result = spawnSync(pythonBin, [path.join(rootDir, "run_warung.py"), ...process.argv.slice(2)], {
  cwd: rootDir,
  stdio: "inherit",
  env: { ...process.env, PYTHONUTF8: "1" },
});

process.exit(result.status === null ? 1 : result.status);
