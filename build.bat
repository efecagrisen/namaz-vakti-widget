@echo off
echo ============================================
echo   Namaz Vakti Widget - EXE Olusturuluyor
echo ============================================

python -m pip install --upgrade pip
python -m pip install requests pyinstaller

python -m PyInstaller --onefile --windowed --name NamazVaktiWidget --collect-data certifi --collect-data requests namaz_vakti.py

if exist dist\NamazVaktiWidget.exe (
    echo.
    echo ============================================
    echo   Islem tamamlandi!
    echo   Olusan dosya: dist\NamazVaktiWidget.exe
    echo   Bu exe dosyasini arkadaslarinla paylasabilirsin.
    echo ============================================
) else (
    echo.
    echo ============================================
    echo   HATA: exe olusturulamadi.
    echo   Yukaridaki kirmizi/hata satirlarini kontrol et.
    echo ============================================
)
pause
