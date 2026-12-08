# 🧠 WIKI AI (Windows)

Assistant IA local en français connecté à Wikipédia hors ligne (**Ollama** + **Qwen** + **Kiwix**), avec support multi-fichiers `.zim` et raccourci Bureau.

## ⚡ Prérequis (intallation automatique via PowerShell)

```powershell
winget install --id Python.Python.3.12 -e --source winget --accept-source-agreements --accept-package-agreements
winget install --id Ollama.Ollama -e --source winget --accept-source-agreements --accept-package-agreements
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
python -m pip install requests beautifulsoup4
ollama pull qwen35-9b-edu
```

### 🔗 Liens directs
* **Python 3.10+** : [python.org/downloads](https://www.python.org/downloads/) (cocher *Add Python to PATH*)
* **Ollama** : [ollama.com/download/windows](https://ollama.com/download/windows)
* **Fichiers `.zim`** : [library.kiwix.org](https://library.kiwix.org)

## 🚀 Installation

1. Extraire **`WIKI-AI-Windows.zip`** (onglet **Releases**).
2. Double-cliquer sur **`Installer-WIKI-AI.bat`** (ou clic droit sur `installer.ps1` → *Exécuter avec PowerShell*) et accepter l'admin (`UAC`).
3. Placer un ou plusieurs fichiers **`.zim`** dans `%LOCALAPPDATA%\WIKI AI`.
4. Double-cliquer sur le raccourci **WIKI AI** sur le Bureau.


## Configuration minimum recommandée (pour une expérience fluide)

    RAM : 16 Go (ou 32 Go si vous ouvrez plusieurs gros fichiers .zim en parallèle).

    GPU dédié : Carte NVIDIA avec 8 Go de VRAM (ex. RTX 3060 / 4060) ou GPU AMD compatible ROCm. Avec 8 Go de VRAM, l'intégralité du modèle qwen35-9b-edu tient dans la mémoire vidéo, rendant les réponses quasi instantanées.

    Processeur : 6 à 8 cœurs (Intel Core i5/i7 récent ou AMD Ryzen 5/7).

    Stockage : SSD NVMe avec au moins 70 Go libres si vous téléchargez la version complète de Wikipédia FR.

Sources officielles :

    Prérequis matériels Ollama : Documentation Ollama – Hardware & GPU Support

    Taille et versions des archives Wikipédia hors ligne : Catalogue Kiwix

    Prérequis Python 3.12 sur Windows : Documentation Python – Using Python on Windows
