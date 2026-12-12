<div align="center">

<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 920 220" role="img" aria-labelledby="title desc">
  <title id="title">CITYDATAPEOPLE</title>
  <desc id="desc">Minimal dark green technical banner for a local encrypted record management desktop application.</desc>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#101a18"/>
      <stop offset="1" stop-color="#172522"/>
    </linearGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#55e69a"/>
      <stop offset="1" stop-color="#50dcff"/>
    </linearGradient>
  </defs>
  <rect width="920" height="220" rx="18" fill="url(#bg)"/>
  <path d="M0 176H920" stroke="#31443d" stroke-width="1"/>
  <g transform="translate(54 54)" fill="none" stroke="url(#accent)" stroke-width="3">
    <rect x="0" y="0" width="92" height="92" rx="18"/>
    <path d="M25 29h42M25 46h42M25 63h25" stroke-linecap="round"/>
    <circle cx="69" cy="68" r="13" fill="#172522" stroke="#55e69a"/>
    <path d="m63 68 4 4 8-9" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
  <text x="178" y="100" fill="#f2f7f4" font-family="Segoe UI,Arial,sans-serif" font-size="35" font-weight="700" letter-spacing="1.5">CITYDATAPEOPLE</text>
  <text x="180" y="132" fill="#a8bbb2" font-family="Segoe UI,Arial,sans-serif" font-size="16" letter-spacing="2">LOCAL RECORD MANAGEMENT</text>
  <text x="180" y="184" fill="#55e69a" font-family="Consolas,monospace" font-size="12" letter-spacing="2">PRIVATE BY DESIGN  /  ENCRYPTED STORAGE</text>
  <g transform="translate(790 64)" fill="none" stroke="#426257" stroke-width="1.5">
    <path d="M0 0h66v66H0z" rx="8"/>
    <path d="M13 18h40M13 33h40M13 48h25" stroke-linecap="round"/>
  </g>
</svg>

<br/>

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52?style=flat-square&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Cryptography](https://img.shields.io/badge/Security-Fernet-55A889?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows%20Desktop-0078D4?style=flat-square&logo=windows&logoColor=white)

**A bilingual desktop application for managing local records with encrypted storage.**

</div>

---

## Overview

**CITYDATAPEOPLE** is a Python desktop application for creating, editing, searching, and organizing locally stored person records.

The application combines a PySide6 interface with an encrypted SQLite data store. It includes dedicated searches for profile data, vehicle plates, national IDs, and phone numbers, alongside an image-based face-similarity search page.

The interface supports Persian and English, configurable typography, three appearance themes, and encrypted backup and restore.

> **Scope:** The supplied project is a local desktop application. Its vehicle, national-ID, and phone searches query records saved in its own database; the code does not connect to external registries.

## Features

| Area | Implemented functionality |
|---|---|
| Dashboard | Profile totals, visible-result count, recent profile cards, and shortcuts to common pages |
| Profiles | Create, edit, delete, and browse saved records |
| Profile search | Search saved profile information using the application's keyed search index |
| Vehicle search | Search vehicle-plate entries saved in local records |
| National ID search | Search saved national-ID values |
| Phone search | Search saved contact numbers |
| Face similarity | Compare a selected image with the main and gallery images stored in records |
| Image gallery | Store a profile image and multiple gallery images with each record |
| Localization | Persian and English interface text |
| Appearance | Cyber Green, Emerald Glass, and Graphite themes |
| Typography | Select an installed interface font and font size |
| Search feedback | Animated search activity indicators with a configurable minimum display duration |
| Backup | Create encrypted `.enc` backups |
| Restore | Restore a backup by replacing current records or merging records into the database |

## Interface and appearance

The main window uses a sidebar and a stacked page layout. It adapts the sidebar width and profile-card layout as the window changes size.

### Navigation

| Page | Purpose |
|---|---|
| Dashboard | Overview and recent records |
| Profiles | Browse, search, create, edit, and delete records |
| Vehicle search | Search saved vehicle plates |
| National ID search | Search saved national IDs |
| Phone search | Search saved phone numbers |
| Face ID | Find records by image similarity |
| Settings | Configure language, font, font size, theme, and search animation |
| Backups | Create and restore encrypted backups |

### Appearance themes

The settings page defines three selectable themes:

| Theme key | Display name |
|---|---|
| `cyber` | Cyber Green / سبز سایبری |
| `emerald` | Emerald Glass / زمردی |
| `graphite` | Graphite / گرافیتی |

### Settings

Settings are stored through Qt's `QSettings` using the organization name `CITYDATAPEOPLE` and application name `Desktop`.

| Setting key | Available values / behavior |
|---|---|
| `language` | `fa` or `en` |
| `font` | Selected interface font family |
| `font_size` | 9–16 pt |
| `theme` | `cyber`, `emerald`, or `graphite` |
| `search_animation_ms` | 1000 or 2000 milliseconds |

The font selector lists installed font families and includes preferred choices such as Vazirmatn, Tahoma, Segoe UI, Arial, and B Nazanin when available. A font file can be placed in the project's `fonts` folder as indicated by the application's font-loading messages.

## Architecture

The application is organized into focused Python modules:

```mermaid
flowchart TD
    A["main.py<br/>PySide6 application and UI"] --> B["database.py<br/>PeopleDatabase"]
    A --> C["face_page.py<br/>Face similarity UI"]
    A --> D["fx.py<br/>Visual effects"]
    B --> E["security.py<br/>Authentication and encryption"]
    B --> F["backup_store.py<br/>Backup serialization"]
    C --> G["face_engine.py<br/>InsightFace embeddings"]
    B --> H[("SQLite database")]
    E --> H
    F --> I["Encrypted .enc backup"]
```

### Module responsibilities

| File | Responsibility |
|---|---|
| `main.py` | Application entry point, main window, navigation, profile dialogs and cards, search workers, settings, and backup actions |
| `config.py` | Application name and local data, backup, log, database, and authentication paths |
| `database.py` | SQLite schema and access, encrypted profile storage, keyed search indexes, gallery persistence, and backup/restore coordination |
| `security.py` | Master-password setup and authentication, key derivation, and Fernet encryption/decryption helpers |
| `backup_store.py` | Versioned backup format, compression, encryption, and validation |
| `face_page.py` | Face-similarity search interface, progress stages, result cards, and worker thread |
| `face_engine.py` | InsightFace engine initialization, image decoding, face embeddings, embedding cache, and cosine similarity |
| `fx.py` | HUD overlay, glitch flash, and staggered reveal effects |

### Search and record data flow

```mermaid
flowchart TD
    A["User enters a search query"] --> B["Search worker"]
    B --> C["PeopleDatabase"]
    C --> D["Normalize query"]
    D --> E["Create keyed token hashes"]
    E --> F["Match search_index in SQLite"]
    F --> G["Load encrypted profile payload"]
    G --> H["Decrypt profile and gallery images"]
    H --> I["Render matching profile cards"]
```

The database builds keyed hashes for searchable tokens rather than storing the indexed name and identifier tokens as plain text. Prefix hashes support partial word searches. Numeric indexing also accounts for Persian and Arabic digit forms.

## Data storage and security

The application stores its working data under paths derived from the directory containing `config.py`.

| Path | Purpose |
|---|---|
| `data/citydata.db` | SQLite database |
| `data/auth.json` | Password-verifier and salt metadata |
| `backups/` | Generated encrypted backup files |
| `logs/` | Application log directory defined in configuration |
| `fonts/` | Project font directory referenced by the font-loading flow |

The directories are created as needed by the relevant application components. The supplied archive does not include populated runtime data directories.

### Profile storage

- Profile payloads are encrypted before being written to SQLite.
- Gallery images are encrypted individually and stored in the `gallery_images` table.
- The profile's featured image and gallery images are stored as image data, not as references to their original file paths.
- The database uses a separate keyed search index to support searches without keeping indexed tokens in plaintext.
- The database schema sets SQLite foreign-key enforcement and a busy timeout on connections.

### Authentication and encryption

The security module derives key material from the master password using PBKDF2-HMAC-SHA256 with **600,000 iterations** and a per-installation random salt.

The derived material is separated for encryption and authentication. The application uses Fernet for encrypted data and a keyed HMAC verifier for password authentication.

The setup dialog enforces an eight-character password consisting of lowercase English letters and digits.

### Encrypted backups

Backup files use the `.enc` extension and the version-2 format defined in `backup_store.py`.

The backup process:

1. Exports profile data, featured images, gallery images, and timestamps.
2. Serializes the export as JSON.
3. Compresses the serialized data with zlib.
4. Encrypts the compressed payload with a backup-specific Fernet key.
5. Prefixes the encrypted payload with the versioned backup marker.

Restore supports two modes:

| Mode | Result |
|---|---|
| Replace | Deletes the current profiles and restores the backup records |
| Merge | Adds backup records alongside existing records |

Before either restore mode is applied, the application creates a safety backup of the current database state. The restore implementation also handles the earlier encrypted SQLite backup format.

## Face similarity search

The Face ID page uses InsightFace with the `buffalo_l` model to extract normalized face embeddings from images.

The search flow:

1. The user selects an image.
2. The face engine processes the selected image.
3. The application loads local records and their featured and gallery images.
4. Valid face embeddings are compared using cosine similarity.
5. Matching records are displayed with similarity indicators and progress information.

The engine requests the CUDA execution provider first and includes CPU as a fallback. If engine initialization with both providers fails, it retries with CPU only.

Embeddings are cached in memory using a record identifier and an image-content-derived key. The cache is not the profile database.

**Important:** Similarity results are image-comparison results, not proof of a person's identity. The feature operates on images available in the application's local records.

## Installation

### Requirements

The supplied source imports the following external Python packages:

| Package | Used by |
|---|---|
| `PySide6` | Desktop UI, widgets, Qt signals, threads, and settings |
| `cryptography` | Fernet encryption and decryption |
| `numpy` | Image arrays and embedding calculations |
| `opencv-python` (`cv2`) | Image decoding for face processing |
| `insightface` | Face analysis and embedding extraction |

The project also uses Python standard-library modules, including `sqlite3`, `hashlib`, `hmac`, `json`, `pathlib`, `threading`, and `zlib`.

### Setup

1. Install Python.
2. Extract the project files into one folder.
3. Open a terminal in the folder containing `main.py`.
4. Install the external packages:

```bash
python -m pip install PySide6 cryptography numpy opencv-python insightface
```

5. Start the application:

```bash
python main.py
```

On first launch, the application asks you to create a master password. On later launches, it asks you to authenticate with that password.

> The archive does not include a `requirements.txt`, packaging configuration, installer, or pinned dependency versions. The installation command above lists the external packages imported by the supplied source; it is not a tested lockfile.

### Face-analysis model

The face engine requests the InsightFace model named `buffalo_l`. Model availability and any model files required by InsightFace must be handled by the InsightFace installation/runtime environment. The supplied project archive does not bundle model weights.

## Using the application

### Create a profile

1. Open **Dashboard** or **Profiles**.
2. Select **New profile**.
3. Enter at least a first name or a last name.
4. Add the available profile details and images.
5. Save the profile.

### Search records

Use the Profiles page for general profile searches. Use the dedicated Vehicle, National ID, and Phone pages for field-specific searches.

The field-specific search pages wait for at least two characters before starting a search. Search input is debounced before the worker begins.

### Manage images

The profile editor supports selecting a featured image and selecting multiple gallery images. Images are encoded and saved through the database layer; their original filesystem paths are not persisted.

### Configure the interface

Open **Settings**, choose the desired language, font, font size, theme, and search-animation duration, then apply the settings.

### Create or restore a backup

Open **Backups** and choose **Create encrypted backup** to generate a `.enc` file.

To restore, select a backup file and choose either **Replace current data** or **Add alongside current data**. Read the confirmation prompt carefully before choosing Replace.

## Project structure

```text
main_final_3/
├── main.py
├── config.py
├── database.py
├── security.py
├── backup_store.py
├── face_engine.py
├── face_page.py
└── fx.py
```

Runtime directories are configured relative to the project folder:

```text
data/
├── citydata.db
└── auth.json

backups/
logs/
fonts/
```

The runtime directory tree above describes configured paths; these folders and files are created or populated as the application runs.

## Notes and limitations

- The application is designed around local SQLite storage; the supplied source does not implement a remote server or synchronization service.
- Vehicle-plate, national-ID, and phone searches are limited to data stored in the local application database.
- The supplied archive contains Python source files only. It does not contain a dependency lockfile, test suite, bundled face model, or ready-made installer.
- The application uses Qt's `QSettings` for interface preferences. These settings are separate from the encrypted profile database.
- Keep the master password and encrypted backups in secure locations. The source does not provide a password-reset workflow.

---

<div align="center">

**CITYDATAPEOPLE**

Local records. Encrypted storage. A focused desktop workflow.

</div>
