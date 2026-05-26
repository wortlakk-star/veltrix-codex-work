# Dung GitHub de luu va cap nhat project Codex

## Nen day len GitHub

- PDF bao cao.
- Script audit va script tao PDF.
- File ket qua CSV/JSON.
- HTML snapshot.
- Thu muc `codex-transfer` de giu script export/import.

## Khong nen day len GitHub

- `codex-transfer/exports/`, vi co file snapshot lich su chat dung luong lon.
- `~/.codex`, `auth.json`, token dang nhap, SSH key, `.env`.
- File `.tar.gz` snapshot Codex.

Ly do: lich su chat Codex nam trong SQLite va co the chua noi dung nhay cam. File snapshot hien tai khoang 1.3GB, khong phu hop de commit truc tiep vao GitHub.

## Lan dau tao repo tren GitHub

Tao mot repo private tren GitHub, vi du:

```text
veltrix-codex-work
```

Sau do chay trong thu muc project nay:

```bash
git remote add origin git@github.com:YOUR_USER/veltrix-codex-work.git
git branch -M main
git push -u origin main
```

Neu dung HTTPS:

```bash
git remote add origin https://github.com/YOUR_USER/veltrix-codex-work.git
git branch -M main
git push -u origin main
```

## Cap nhat sau moi lan sua

```bash
git status
git add .
git commit -m "Update Veltrix audit files"
git push
```

## May khac tai ve

```bash
git clone git@github.com:YOUR_USER/veltrix-codex-work.git
```

Hoac neu dung HTTPS:

```bash
git clone https://github.com/YOUR_USER/veltrix-codex-work.git
```

## Chuyen lich su chat Codex

GitHub chi nen dung cho project/file. Neu can chuyen lich su chat Codex, dung snapshot:

```bash
bash codex-transfer/export_codex_snapshot.sh
```

Sau do copy file `.tar.gz` sang may moi bang AirDrop, USB, Google Drive, iCloud Drive hoac o cung ngoai. Khong commit file snapshot nay vao GitHub.

