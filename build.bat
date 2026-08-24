@echo off
chcp 65001 >nul
echo 正在打包电子木鱼桌宠...

set PYTHON=.venv\Scripts\python.exe
set PYI=.venv\Scripts\pyinstaller.exe

%PYI% --onefile --noconsole --name 木鱼桌宠 --icon=src\assets\app.ico --add-data "src\skins;skins" --add-data "src\assets;assets" --hidden-import=PyQt5.sip src\main.py

if %errorlevel% == 0 (
    echo 打包成功！
    echo 输出文件：dist\木鱼桌宠.exe
) else (
    echo 打包失败，请检查错误信息。
)
pause
