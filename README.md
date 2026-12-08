# WIKI AI (Windows)

Assistant IA local connecte a Wikipedia hors ligne (Ollama + Qwen + Kiwix).

## Prerequis
1. Installer Python 3.10+ (cocher "Add Python to PATH") puis installer les dependances : `pip install requests beautifulsoup4`.
2. Installer Ollama (https://ollama.com) et telecharger le modele : `ollama pull qwen35-9b-edu`.
3. Telecharger un fichier Wikipedia `.zim` depuis https://library.kiwix.org.

## Installation
1. Extraire l'archive ZIP.
2. Executer `installer.ps1` avec PowerShell (accepter l'autorisation administrateur).
3. Placer le fichier `.zim` dans `%LOCALAPPDATA%\WIKI AI`.
4. Double-cliquer sur le raccourci **WIKI AI** sur le Bureau.
