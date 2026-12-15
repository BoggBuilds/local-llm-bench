@echo off
title llama-server (benchmark: one model at a time)
:: Same presets as the normal router, but --models-max 1 so two models can never
:: share the GPU, and reachable from this machine only.
set "LLAMA_DIR=E:\llama-cpp"
"%LLAMA_DIR%\llama-server.exe" ^
  --models-preset "%LLAMA_DIR%\models.ini" ^
  --models-max 1 ^
  --host 127.0.0.1 ^
  --port 8080
pause
