# AnemoVault

> **Zero-knowledge encrypted vault, RAM-streamed media/PDF viewer, image & video steganography, end-to-end encrypted P2P sharing, and recovery suite.**

**Language / Dil:** [English](#overview) · [Türkçe](#türkçe-dokümantasyon)

## Demo

*Creating a `.avlt` vault with a generated password, adding files with secure delete and RAM preview, embedding the vault into an MP4 carrier, playing the MP4 normally, then unlocking the same MP4 as a vault inside AnemoVault:*

https://github.com/user-attachments/assets/3653f991-4dda-470d-a25d-513819c42570

---

## Overview

**AnemoVault** (`v0.7.0`) is a source-available (non-commercial) encrypted workspace built on **AES-256-GCM + scrypt + HKDF-SHA256 + SHA-256** (`AVLT4` format). It combines a modern **`pywebview` (HTML/CSS/JS)** desktop interface with a full headless CLI so you can store, view, play, hide, transfer, and recover sensitive files from a single portable application.

### Key Features

- **Zero-Knowledge `AVLT4` Format (`.avlt`) & Lossless Compression:**
  - Chunked **AES-256-GCM** AEAD encryption with unique random 96-bit nonces and strict AAD binding for the master-key slot, encrypted index, and every file chunk.
  - **`scrypt`** memory-hard KDF (default `log_n=17`, `r=8`, `p=1`) + **HKDF-SHA256** deriving a KEK that wraps a random 256-bit master key, plus SHA-256 integrity verification.
  - Configurable lossless `zlib` compression (`off` / `smart` / `aggressive`) and **Optimize Vault**.
- **Modern `pywebview` Desktop Workspace:**
  - Multi-tab explorer and viewers, custom in-app modal dialogs (zero native browser popups), configurable keyboard & mouse shortcuts, drag-and-drop with self-inclusion protection, and single-instance IPC.
  - **Built-in Password Generator & Sensitive Clipboard Copy:** Generate strong random passwords (`16 / 20 / 24 / 32` chars) inside Create Vault, Change Password, Auto-Filter (new vault), and Archive-to-Vault modals with instant strength estimation and one-click sensitive copy (excluded from Windows Clipboard History and auto-cleared).
  - **Privacy & Safety Controls:** Panic lock, auto-lock, recent-vault privacy toggle, optional secure delete on move (`secure_delete`), **Auto-Filter** folder-to-vault mover, and Windows Explorer right-click integration.
  - **6 Themes & 15 Languages:** Dark, Light, Retro Hacker, Sakura, Tsukimi, and Bozkır (with Dark/Light modes & custom accents for main themes) across 15 UI languages.
  - **Automatic Browser Fallback:** If Microsoft Edge WebView2 Runtime is missing, AnemoVault launches cleanly in an isolated ephemeral browser window with zero persistent profile data; installing WebView2 switches it back to the native desktop window automatically.
- **Zero-Extraction RAM Viewer:**
  - Stream images, videos, audio, text, and PDF documents (`pypdfium2`) straight from decrypted memory over a per-launch, 256-bit token-gated loopback server (`LocalWebServer`, `127.0.0.1`), with zero plaintext temp files written to disk.
  - Configurable preload buffering, custom media controls with true fullscreen mode, **background media playback across tabs** (with a playing indicator on the tab), and optional encrypted in-vault thumbnail cache.
  - **Encrypted Archive Support:** Browse `.zip` (including WinZip AES-256), `.rar` (bundled read-only `UnRAR.exe` in Windows releases), and `.7z` (when system 7-Zip is installed) and convert archives straight to `.avlt`.
- **Steganography (Image & Video Carriers):**
  - **EOF Polyglot:** Hide `.avlt` vaults inside **`.mp4`/`.mov`/`.m4v`** videos using spec-compliant 64-bit ISO BMFF `free`-box wrapping (playable in standard video players, supports in-carrier edits and byte-exact carrier stripping), as well as `.mkv`/`.webm`/`.avi` and any ordinary carrier file.
  - **PNG LSB:** Embed encrypted vaults directly inside PNG pixel channels, open/list directly from the carrier, or extract cleanly.
- **E2EE P2P Transfer (`AVP2P-v2`):**
  - PIN-authenticated key exchange using **X25519 + RFC 3526 Group-14 SPAKE2 PAKE + HKDF-SHA256 + AES-256-GCM** with Short Authentication String (SAS) verification.
  - Zero-internet **UDP LAN Discovery** (`47890`), optional UPnP/STUN NAT traversal, or self-hosted **`P2PRelayServer`** (supports `--auth-token`, TLS, and Docker Compose).
- **Recovery Engine:**
  - Forgotten-password recovery via Smart Clue, Wordlist (+ mutations), Mask (`?l?u?d?s?a?w?W`), and Brute-Force keyspace estimation, plus resumable background CLI jobs.
  - Corrupted file/archive salvage (`.avlt`, `.zip`, `.7z`, `.rar`) and damaged/noise-wrapped `.avlt` header repair.
- **Full Headless CLI:**
  - `licenses`, `selftest`, `gui`, `create`, `info`, `list`, `add`, `extract`, `verify`, `passwd`, `repair`, `recover`, `p2p-send`, `p2p-recv`, `relay`, `stego-embed`, `stego-extract`.

---

## Quick Comparison

| Feature | AnemoVault | VeraCrypt | Cryptomator | Picocrypt |
| --- | :---: | :---: | :---: | :---: |
| **Zero-extraction RAM media & PDF viewer** | Yes | No *(OS mount)* | No *(OS mount)* | No *(decrypt to disk)* |
| **Single portable EXE (no admin / no driver)** | Yes | No *(driver + admin)* | Installer / mount driver | Yes |
| **MP4 ISO BMFF & PNG LSB steganography** | Yes | Hidden volume only | No | No |
| **Built-in E2EE P2P transfer + recovery suite** | Yes | No | No | Basic reed-solomon |
| **Full-disk / partition encryption** | No | Yes | No | No |
| **Cloud folder file-by-file sync** | No | No | Yes | No |

*Choose VeraCrypt for full-disk encryption, Cryptomator for cloud-synced folders, and AnemoVault when you want a portable zero-extraction media/PDF workspace with steganography, P2P sharing, and recovery in one app.*

---

## Installation & Usage

```bash
# 1. Clone the repository
git clone https://github.com/rainamitsu/AnemoVault.git
cd AnemoVault

# 2. Install (Python 3.10+; Python 3.12+ recommended for OpenSSL 3.x)
pip install -e .
# Optional archive extras (note: pulls LGPL-2.1 py7zr):
pip install -e ".[full]"

# 3. Launch the Desktop GUI
python run.py

# 4. Run self-tests & full unit test suite
python run.py --selftest
python -m unittest -v tests/test_suite.py
```

### Optional URL Constants (`config.py`)

You can configure `GITHUB_RELEASES_URL` (releases/updates link) and `DONATION_URL` (support/donation link) in `anemo_vault/config.py`. To enable the GitHub Sponsor button on your repository or fork, uncomment and edit the relevant lines in `.github/FUNDING.yml`.

---

## Building the Windows Standalone Executable

To compile a windowed single-file `dist/AnemoVault.exe` (with third-party notices collected and GPL/LGPL optional packages excluded):

```bash
pip install pyinstaller
python scripts/build_exe.py
```

Verify the compiled binary:

```powershell
.\dist\AnemoVault.exe --selftest
.\dist\AnemoVault.exe licenses
```

*(Optional Authenticode signing via certificate thumbprint: `python scripts/build_exe.py --sign-sha1 <THUMBPRINT>`.)*

---

## P2P Encrypted Transfer Testing Guide

AnemoVault's P2P module (`AVP2P-v2`) uses real network sockets and can be tested in 4 scenarios:

### 1. Single-Machine GUI (Loopback)
1. In **P2P Share → Send Files**, select local file(s) or items from an unlocked vault.
2. Note the generated (or custom) **6–8 digit PIN** and click **Start Sharing** to generate a `Share Code / Ticket`.
3. Switch to **Receive Files**, paste the Ticket and PIN, pick a destination folder, and click **Connect & Download**. Both sides display the matching **SAS verification code** and verify exact file transfer.

### 2. Two Terminals via CLI (Loopback)
Terminal 1 (Sender):
```bash
python run.py cli p2p-send ./sample.txt --pin 123456 --no-upnp
```
Copy the printed `AVP2P1:...` ticket string and run it in Terminal 2 (Receiver):
```bash
python run.py cli p2p-recv "AVP2P1:..." ./downloads --pin 123456
```

### 3. Self-Hosted Relay Server (NAT / Internet)
When direct port forwarding (UPnP) is unavailable, run your own relay (optionally via Docker Compose):
```bash
# Terminal 1: Start relay server (optional --auth-token & TLS)
python run.py cli relay --host 0.0.0.0 --port 47891
# Or with Docker:
docker compose up -d
```
Enter `127.0.0.1:47891` (or your server `host:port`) in the sender's **Custom Relay Server** field and share the ticket + PIN with the receiver.

### 4. Two Devices on the Same Network (Zero-Internet LAN Discovery)
1. Connect both devices to the same Wi-Fi/Ethernet network (allow UDP port `47890` in your local firewall).
2. Start sharing on the sender device under **Send Files**.
3. On the receiver device, open **Receive Files → Local Network Devices (LAN)**, select the discovered peer, enter the PIN, and download directly.

---

## Project File Map

```text
AnemoVault/
├── run.py                                  # Application & CLI entry point
├── pyproject.toml                          # Package metadata and dependencies
├── AnemoVault.spec                         # PyInstaller single-file Windows EXE spec
├── Dockerfile                              # Self-hosted P2P Relay container image
├── docker-compose.yml                      # Hardened P2P Relay Docker Compose config
├── .dockerignore                           # Docker build context exclusions
├── .gitignore                              # Git ignore rules (build, dist, *.exe, *.avlt, etc.)
├── LICENSE                                 # PolyForm Noncommercial License 1.0.0
├── THIRD_PARTY_LICENSES.md                 # Third-party dependency license summary
├── THIRD_PARTY_NOTICES.txt                 # Full verbatim bundled third-party license texts
├── CHANGELOG.md                            # Version changelog
├── SECURITY.md                             # Cryptographic design & vulnerability reporting
├── CONTRIBUTING.md                         # Development setup & contribution guidelines
├── .github/
│   ├── FUNDING.yml                         # GitHub Sponsor button template
│   └── workflows/ci.yml                    # GitHub Actions CI (Ubuntu/Windows, Python 3.10 & 3.12)
├── scripts/
│   ├── build_exe.py                        # Windows EXE build & optional Authenticode signing script
│   ├── collect_third_party_notices.py      # Generates THIRD_PARTY_NOTICES.txt from installed packages
│   ├── convert_vault_to_avlt.py            # Zero-dependency converter for legacy AVLT4 .vault -> .avlt
│   └── licenses/                           # Extra bundled license texts (aom, lucide)
├── tests/
│   └── test_suite.py                       # Comprehensive unittest/pytest regression & E2E suite
└── anemo_vault/                            # Core Python package
    ├── __init__.py                         # Package version and public exports
    ├── __main__.py                         # `python -m anemo_vault` launcher & single-instance IPC
    ├── config.py                           # Constants, tool detection, themes, thread-safe Settings
    ├── crypto.py                           # AES-256-GCM (OpenSSL fallback), scrypt, HKDF, X25519, gen_password
    ├── exceptions.py                       # Custom vault exceptions
    ├── i18n.py                             # 15-language translation table (S), T(), and detect_lang()
    ├── os_integration.py                   # Windows Explorer context menu & IPC socket transport
    ├── vault_io.py                         # AVLT4 engine, zlib compression, thumb cache, Polyglot/MP4/PNG stego, repair
    ├── p2p.py                              # AVP2P-v2 SPAKE2+X25519 E2EE, LAN discovery, UPnP/STUN, P2PRelayServer
    ├── recovery.py                         # Smart/Wordlist/Mask/Brute recovery & archive/vault salvage
    ├── cli.py                              # Full headless CLI subcommands
    ├── selftest.py                         # Built-in end-to-end self-test suite (`--selftest`)
    └── gui/                                # pywebview desktop UI
        ├── __init__.py
        ├── app.py                          # Window lifecycle, WebView2 hardening & ephemeral browser fallback
        ├── api.py                          # JS <-> Python bridge (VaultApi), modals, P2P, recovery & Win32 fullscreen
        ├── server.py                       # Token-gated loopback server (RAM media stream, PDF, thumbs, SSE keepalive)
        ├── theme.py                        # 6 theme definitions & Windows titlebar theming
        └── web/                            # Local frontend assets (zero external CDNs/deps)
            ├── index.html                  # Single-page app shell
            ├── style.css                   # Responsive styles, 6 themes, custom media player & modals
            ├── app.js                      # State management, tabs, explorer, viewers, P2P, recovery & shortcuts
            ├── sakura-bg.svg               # Sakura theme vector backdrop
            ├── lunar-bg.svg                # Tsukimi theme vector backdrop
            ├── bozkir-bg.svg               # Bozkır theme vector backdrop
            └── anemovault.ico              # Windows application icon
```

---

## Security, Contributing & License

- **Security:** AnemoVault uses standard, vetted cryptographic primitives and avoids rolling custom crypto. It has **not** yet undergone an independent third-party security audit; cryptographic review and issue reports are warmly welcome. Please report suspected vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).
- **License:** Licensed under the **[PolyForm Noncommercial License 1.0.0](LICENSE)** (free for personal, educational, and non-commercial use). For **commercial / business licensing inquiries**, please contact the repository maintainer.
- **Third-Party Notices:** See [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) and [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) (also viewable inside the app under *Settings → Licenses & Notices*).

---

## Türkçe Dokümantasyon

[↑ English](#anemovault) · [Demo Videosu ↑](#demo)

### Genel Bakış

**AnemoVault** (`v0.7.0`), dosyalarınızı ve medya arşivlerinizi **AES-256-GCM + scrypt + HKDF-SHA256 + SHA-256** (`AVLT4` formatı) ile sıfır-bilgi mimarisinde koruyan, ticari olmayan kullanımlar için kaynak koduna açık bir şifreli çalışma alanıdır. Modern **`pywebview` (HTML/CSS/JS)** tabanlı masaüstü arayüzü ile tam başsız CLI'yi tek taşınabilir uygulamada birleştirir.

### Temel Özellikler

- **Sıfır-Bilgi `AVLT4` Formatı (`.avlt`) ve Kayıpsız Sıkıştırma:**
  - Her dosya parçası (chunk), şifreli dizin ve ana anahtar yuvası için benzersiz rastgele 96-bit nonce ve sıkı AAD bağlantısıyla **AES-256-GCM** AEAD şifreleme.
  - **`scrypt`** bellek-zor KDF (varsayılan `log_n=17`, `r=8`, `p=1`) + **HKDF-SHA256** ile 256-bit ana anahtarı (master key) sarmalama ve SHA-256 bütünlük doğrulaması.
  - İsteğe bağlı kayıpsız `zlib` sıkıştırma (`off` / `smart` / `aggressive`) ve **Kasayı Optimize Et** aracı.
- **Modern `pywebview` Masaüstü Arayüzü:**
  - Çoklu sekme (tab) gezgini ve görüntüleyiciler, uygulama içi özel onay/uyarı pencereleri (tarayıcı `alert`/`confirm`/`prompt` yok), özelleştirilebilir klavye/fare kısayolları, kendini eklemeye karşı korumalı sürükle-bırak ve tek-örnek IPC desteği.
  - **Yerleşik Parola Üretici & Hassas Pano Kopyalama:** Yeni Kasa Oluştur, Parola Değiştir, Auto-Filter (yeni kasa) ve Arşivden Kasaya Dönüştür pencerelerinde güçlü rastgele parola üretme (`16 / 20 / 24 / 32` karakter), anlık güç ölçümü ve tek tıkla hassas kopyalama (Windows Pano Geçmişi'ne düşmez, ayarlı süre sonunda otomatik temizlenir).
  - **Gizlilik ve Güvenlik Kontrolleri:** Panik kilidi, otomatik kilitleme, son kasalar gizlilik ayarı, taşıma sırasında isteğe bağlı güvenli silme (`secure_delete`), **Auto-Filter** klasörden kasaya taşıma aracı ve Windows sağ-tık menüsü entegrasyonu.
  - **6 Tema & 15 Dil:** Dark, Light, Retro Hacker, Sakura, Tsukimi ve Bozkır temaları (ana temalarda özel vurgu rengi, özel temalarda koyu/açık mod) ve Türkçe dahil 15 arayüz dili.
  - **Otomatik Tarayıcı Fallback:** Microsoft Edge WebView2 Runtime kurulu olmayan bilgisayarlarda izole, geçici bir tarayıcı penceresinde kalıcı profil izi bırakmadan açılır; WebView2 kurulduğunda otomatik olarak yerel masaüstü penceresine döner.
- **Sıfır-İz RAM Akışı (Zero-Extraction):**
  - Görseller, videolar, ses dosyaları, metinler ve PDF belgeleri (`pypdfium2`) diske şifresiz kopya yazmadan doğrudan her başlatmaya özel 256-bit token korumalı yerel RAM sunucusundan (`LocalWebServer`, `127.0.0.1`) oynatılır.
  - Yapılandırılabilir ön-bellekleme (preload), özel oynatıcı kontrolleri ve gerçek tam ekran modu, **sekmeler arası kesintisiz arka plan medya oynatma** (sekme üstünde playing ikonu) ve isteğe bağlı kasa içi şifreli küçük resim önbelleği.
  - **Şifreli Arşiv Desteği:** `.zip` (WinZip AES-256 dahil), `.rar` (Windows sürümlerinde salt-okunur `UnRAR.exe` paketli) ve `.7z` (sistemde 7-Zip varsa) arşivlerini açıp doğrudan `.avlt` kasasına dönüştürme.
- **Steganografi (Görsel ve Video Taşıyıcılar):**
  - **EOF Polyglot:** `.avlt` kasalarını **`.mp4`/`.mov`/`.m4v`** videolarının içine standartlara uyumlu 64-bit ISO BMFF `free` kutusu sarmalamasıyla gizleme (normal video oynatıcılarda sorunsuz oynar, taşıyıcı içinde düzenleme ve byte-byte orijinale döndürerek temizleme destekler), ayrıca `.mkv`/`.webm`/`.avi` ve diğer tüm dosya türleri.
  - **PNG LSB:** Şifreli kasaları doğrudan PNG piksel kanallarına gömme, taşıyıcı üzerinden listeleme ve çıkarma.
- **Uçtan Uca Şifreli P2P Transfer (`AVP2P-v2`):**
  - **X25519 + RFC 3526 Group-14 SPAKE2 PAKE + HKDF-SHA256 + AES-256-GCM** ve SAS kod doğrulaması ile tek kullanımlık PIN tabanlı güvenli dosya aktarımı.
  - İnternetsiz **UDP LAN Keşfi** (`47890`), isteğe bağlı UPnP/STUN ve kendi barındırabileceğiniz **`P2PRelayServer`** (`--auth-token`, TLS ve Docker Compose destekli).
- **Kurtarma Motoru (Recovery):**
  - Smart Clue, Sözlük (Wordlist + mutasyonlar), Maske (`?l?u?d?s?a?w?W`) ve Kaba Kuvvet (Brute-Force + aday sayısı tahmini) modları; kaldığı yerden devam edebilen arka plan CLI kurtarma görevleri.
  - Bozuk dosya/arşiv kurtarma (salvage: `.avlt`, `.zip`, `.7z`, `.rar`) ve hasarlı/gürültü sarılı `.avlt` başlık onarımı.
- **Başsız CLI:**
  - `licenses`, `selftest`, `gui`, `create`, `info`, `list`, `add`, `extract`, `verify`, `passwd`, `repair`, `recover`, `p2p-send`, `p2p-recv`, `relay`, `stego-embed`, `stego-extract`.

---

### Hızlı Karşılaştırma

| Özellik | AnemoVault | VeraCrypt | Cryptomator | Picocrypt |
| --- | :---: | :---: | :---: | :---: |
| **Sıfır-çıkarma RAM medya & PDF oynatıcı** | Var | Yok *(OS bağlama)* | Yok *(OS bağlama)* | Yok *(diske çözer)* |
| **Tek taşınabilir EXE (admin / sürücü yok)** | Var | Yok *(sürücü + admin)* | Kurulum / sürücü | Var |
| **MP4 ISO BMFF & PNG LSB steganografi** | Var | Gizli birim (volume) | Yok | Yok |
| **Yerleşik E2EE P2P transfer + kurtarma paketi** | Var | Yok | Yok | Temel Reed-Solomon |
| **Tam disk / bölüm şifreleme** | Yok | Var | Yok | Yok |
| **Bulut klasör dosya-dosya senkronizasyon** | Yok | Yok | Var | Yok |

*Tam disk şifreleme için VeraCrypt, bulut senkronizasyonu için Cryptomator; diske iz bırakmadan RAM'de medya/PDF oynatmak, video/PNG steganografi, P2P paylaşım ve kurtarma özelliklerini tek taşınabilir uygulamada istiyorsanız AnemoVault idealdir.*

---

### Kurulum ve Çalıştırma

```bash
# 1. Depoyu klonla
git clone https://github.com/rainamitsu/AnemoVault.git
cd AnemoVault

# 2. Kurulum (Python 3.10+; OpenSSL 3.x için Python 3.12+ önerilir)
pip install -e .
# Opsiyonel arşiv ek paketleri (not: LGPL-2.1 py7zr çeker):
pip install -e ".[full]"

# 3. Masaüstü Uygulamasını Başlat
python run.py

# 4. Kendi Kendini Sınama ve Birim Testleri
python run.py --selftest
python -m unittest -v tests/test_suite.py
```

#### İsteğe Bağlı Bağlantı Sabitleri (`config.py`)

`anemo_vault/config.py` içindeki `GITHUB_RELEASES_URL` (sürüm/güncelleme sayfası) ve `DONATION_URL` (destek/bağış sayfası) sabitlerini kendi deponuza göre düzenleyebilirsiniz. GitHub Sponsor butonunu etkinleştirmek için `.github/FUNDING.yml` dosyasındaki ilgili satırların yorum işaretini kaldırıp doldurmanız yeterlidir.

---

### Windows Tek Dosya `.exe` Derleme

Arka planda konsol açmayan tek dosya `dist/AnemoVault.exe` üretmek için (üçüncü parti lisans metinlerini otomatik toplar ve copyleft opsiyonel paketleri hariç tutar):

```bash
pip install pyinstaller
python scripts/build_exe.py
```

Derlenen dosyayı doğrulamak için:

```powershell
.\dist\AnemoVault.exe --selftest
.\dist\AnemoVault.exe licenses
```

*(Opsiyonel Authenticode kod imzalama: `python scripts/build_exe.py --sign-sha1 <THUMBPRINT>`.)*

---

### P2P Şifreli Transfer Test Rehberi

AnemoVault'un P2P modülü (`AVP2P-v2`) gerçek ağ soketleri üzerinde çalışır ve 4 farklı senaryoda test edilebilir:

#### 1. Tek Bilgisayarda GUI Üzerinden (Loopback)
1. **P2P Paylaşım → Dosya Gönder** sekmesinden dosya(lar) veya açık kasadan öğe seçin.
2. Otomatik üretilen (veya belirlediğiniz) **6–8 haneli PIN**'i not alıp **Paylaşımı Başlat** butonuna basın (`Share Code / Ticket` oluşturulur).
3. **Dosya Al** sekmesine geçip Ticket'ı ve PIN'i yapıştırın, hedef klasörü seçip **Bağlan ve İndir** butonuna tıklayın. Her iki tarafta da aynı **SAS doğrulama kodu** görünür ve dosya birebir aktarılır.

#### 2. İki Terminal ile CLI Üzerinden (Loopback)
Terminal 1 (Gönderici):
```bash
python run.py cli p2p-send ./ornek_dosya.txt --pin 123456 --no-upnp
```
Çıktıdaki `AVP2P1:...` ticket dizesini kopyalayın ve Terminal 2'de (Alıcı) çalıştırın:
```bash
python run.py cli p2p-recv "AVP2P1:..." ./indirilenler --pin 123456
```

#### 3. Kendi Relay Sunucunuz İle (NAT / İnternet Senaryosu)
Doğrudan port yönlendirmenin (UPnP) mümkün olmadığı ağlarda yerel veya Docker tabanlı Relay sunucusunu kullanabilirsiniz:
```bash
# Terminal 1: Relay sunucusunu başlat (opsiyonel --auth-token ve TLS destekli)
python run.py cli relay --host 0.0.0.0 --port 47891
# veya Docker ile:
docker compose up -d
```
Göndericide **Özel Relay Sunucu** alanına `127.0.0.1:47891` (veya sunucu `IP:port`) yazıp paylaşımı başlatın; alıcı bu Relay adresi ve oda kimliği (`Share ID` + `PIN`) üzerinden dosyayı indirecektir.

#### 4. Aynı Ağdaki 2 Cihazda (İnternetsiz LAN Discovery)
1. Her iki cihazı aynı Wi-Fi/Ethernet ağına bağlayın (UDP `47890` portu yerel güvenlik duvarında açık olmalıdır).
2. Göndericide **Dosya Gönder** üzerinden paylaşımı başlatın.
3. Alıcıda **Dosya Al → Aynı Ağdaki Cihazlar (LAN)** bölümünde cihaz otomatik listelenir; seçip PIN'i girerek doğrudan aktarım yapabilirsiniz.

---

### Proje Dosya Haritası

```text
AnemoVault/
├── run.py                                  # Uygulama ve CLI giriş noktası
├── pyproject.toml                          # Paket meta verileri ve bağımlılıklar
├── AnemoVault.spec                         # PyInstaller tek-dosya Windows (.exe) derleme tarifi
├── Dockerfile                              # Kendi barındırılabilir P2P Relay Docker imajı
├── docker-compose.yml                      # Sertleştirilmiş P2P Relay Docker Compose yapılandırması
├── .dockerignore                           # Docker derleme bağlamı hariç tutmaları
├── .gitignore                              # Git yoksayma kuralları (build, dist, *.exe, *.avlt vb.)
├── LICENSE                                 # PolyForm Noncommercial License 1.0.0
├── THIRD_PARTY_LICENSES.md                 # Üçüncü parti kütüphane lisans özeti
├── THIRD_PARTY_NOTICES.txt                 # Paketlenen tüm tam üçüncü parti lisans metinleri
├── CHANGELOG.md                            # Sürüm değişiklik geçmişi
├── SECURITY.md                             # Kriptografik mimari ve güvenlik açığı bildirimi
├── CONTRIBUTING.md                         # Geliştirme kurulumu ve katkı rehberi
├── .github/
│   ├── FUNDING.yml                         # GitHub Sponsor bağlantı şablonu
│   └── workflows/ci.yml                    # GitHub Actions CI (Ubuntu/Windows, Python 3.10 ve 3.12)
├── scripts/
│   ├── build_exe.py                        # Windows EXE derleme & opsiyonel Authenticode imzalama betiği
│   ├── collect_third_party_notices.py      # Kurulu paketlerden THIRD_PARTY_NOTICES.txt üretim betiği
│   ├── convert_vault_to_avlt.py            # Bağımlılıksız eski AVLT4 .vault -> .avlt dönüştürme betiği
│   └── licenses/                           # Ek bağımlılık lisans metinleri (aom, lucide)
├── tests/
│   └── test_suite.py                       # Kapsamlı unittest/pytest regresyon ve E2E testleri
└── anemo_vault/                            # Ana Python paketi
    ├── __init__.py                         # Paket sürüm ve dışa aktarım tanımları
    ├── __main__.py                         # `python -m anemo_vault` yönlendiricisi ve tek-örnek IPC
    ├── config.py                           # Sabitler, araç tespiti, temalar ve thread-safe Settings
    ├── crypto.py                           # AES-256-GCM (OpenSSL yedekli), scrypt, HKDF, X25519, gen_password
    ├── exceptions.py                       # Özel kasa hata sınıfları
    ├── i18n.py                             # 15 dilli çeviri tablosu (S), T() ve detect_lang()
    ├── os_integration.py                   # Windows sağ-tık menüsü kayıt defteri ve IPC soket aktarımı
    ├── vault_io.py                         # AVLT4 motoru, zlib sıkıştırma, önbellek, Polyglot/MP4/PNG stego, onarım
    ├── p2p.py                              # AVP2P-v2 SPAKE2+X25519 E2EE, LAN keşfi, UPnP/STUN, P2PRelayServer
    ├── recovery.py                         # Smart/Wordlist/Mask/Brute kurtarma ve arşiv/kasa salvage
    ├── cli.py                              # Tam başsız CLI alt komutları
    ├── selftest.py                         # Paket içi uçtan uca doğrulama testleri (`--selftest`)
    └── gui/                                # pywebview masaüstü arayüzü
        ├── __init__.py
        ├── app.py                          # Pencere yaşam döngüsü, WebView2 sertleştirme ve tarayıcı fallback
        ├── api.py                          # JS <-> Python köprüsü (VaultApi), modallar, P2P, kurtarma & Win32 tam ekran
        ├── server.py                       # Token korumalı yerel sunucu (RAM medya, PDF, thumbnail, SSE keepalive)
        ├── theme.py                        # 6 tema tanımı ve Windows başlık çubuğu rengi
        └── web/                            # Yerel istemci dosyaları (harici CDN/bağımlılık yok)
            ├── index.html                  # Tek sayfa uygulama iskeleti
            ├── style.css                   # Duyarlı stiller, 6 tema, özel oynatıcı ve modal düzenleri
            ├── app.js                      # Durum yönetimi, sekme/gezgin/oynatıcı, P2P, kurtarma ve kısayollar
            ├── sakura-bg.svg               # Sakura teması vektör arkaplanı
            ├── lunar-bg.svg                # Tsukimi teması vektör arkaplanı
            ├── bozkir-bg.svg               # Bozkır teması vektör arkaplanı
            └── anemovault.ico              # Windows uygulama ikonu
```

---

### Güvenlik, Katkı ve Lisans

- **Güvenlik:** AnemoVault kendi kriptografisini icat etmez; standart, yaygın olarak incelenmiş ilkeller kullanır. Proje henüz bağımsız bir üçüncü parti güvenlik denetiminden geçmemiştir; inceleme ve geri bildirimlere açıktır. Olası güvenlik açıklarını lütfen [SECURITY.md](SECURITY.md) dosyasındaki yönergeye göre gizli olarak bildirin.
- **Katkı:** [CONTRIBUTING.md](CONTRIBUTING.md) ve [CHANGELOG.md](CHANGELOG.md) dosyalarına göz atabilirsiniz.
- **Lisans:** **[PolyForm Noncommercial License 1.0.0](LICENSE)** altında sunulmaktadır (kişisel, eğitim ve ticari olmayan kullanımlar ücretsizdir). **Ticari / kurumsal lisans talepleri** için proje sahibiyle iletişime geçebilirsiniz.
- **Üçüncü Parti Bildirimleri:** [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) ve [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) dosyalarına (veya uygulama içinde *Ayarlar → Lisanslar & Bildirimler* ekranına) bakabilirsiniz.
