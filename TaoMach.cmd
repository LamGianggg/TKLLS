@echo off
setlocal
chcp 65001 >nul

set "MODEL_DIR=%~dp0..\models"
set "ART_DIR=%~dp0training\artifacts"

REM 1. Uu tien tim Base Model 14B (IQ4_XS / Q4_K_M) tren o D:\verilogDB\models\
if "%QWEN_GGUF%"=="" (
    if exist "%MODEL_DIR%\Qwen2.5-Coder-14B-Instruct-IQ4_XS.gguf" (
        set "QWEN_GGUF=%MODEL_DIR%\Qwen2.5-Coder-14B-Instruct-IQ4_XS.gguf"
    ) else if exist "%MODEL_DIR%\qwen2.5-coder-14b-instruct-q4_k_m.gguf" (
        set "QWEN_GGUF=%MODEL_DIR%\qwen2.5-coder-14b-instruct-q4_k_m.gguf"
    ) else if exist "%MODEL_DIR%\Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf" (
        set "QWEN_GGUF=%MODEL_DIR%\Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf"
    )
)

REM 2. Chon LoRA khop dung kich thuoc model (14B <-> 14B, 7B <-> 7B)
if "%TKLLS_RTL_LORA%"=="" if "%OPENAI_API_KEY%"=="" (
    if not "%QWEN_GGUF%"=="" (
        if exist "%ART_DIR%\rtl14b-kb5-grpo-lora.gguf" (
            set "TKLLS_RTL_LORA=%ART_DIR%\rtl14b-kb5-grpo-lora.gguf"
        ) else if exist "%ART_DIR%\rtl14b-kb4-orpo-lora.gguf" (
            set "TKLLS_RTL_LORA=%ART_DIR%\rtl14b-kb4-orpo-lora.gguf"
        ) else if exist "%ART_DIR%\rtl14b-kb1-lora.gguf" (
            set "TKLLS_RTL_LORA=%ART_DIR%\rtl14b-kb1-lora.gguf"
        )
    ) else if exist "%ART_DIR%\rtl-output-lora.gguf" (
        set "TKLLS_RTL_LORA=%ART_DIR%\rtl-output-lora.gguf"
    )
)

if not "%TKLLS_REMOTE_URL%"=="" (
    echo [TaoMach] Remote GPU : %TKLLS_REMOTE_URL%
) else (
    if not "%QWEN_GGUF%"=="" echo [TaoMach] Base Model : %QWEN_GGUF%
    if not "%TKLLS_RTL_LORA%"=="" echo [TaoMach] LoRA       : %TKLLS_RTL_LORA%
)

python "%~dp0agent\run_spec2rtl.py" design %*
set "result=%errorlevel%"
pause
exit /b %result%
