# Chuyen du lieu Codex sang may khac

Bo script nay dung de chuyen du lieu Codex local sang may Mac khac.

## Nen dung cach nao?

### 1. Lam song song tren file cong viec

Dung script nay neu chi can chuyen PDF, script audit, file HTML snapshot va cac file trong workspace hien tai:

```bash
bash codex-transfer/export_current_project.sh
```

File `.tar.gz` se nam trong:

```text
codex-transfer/exports/
```

Day la cach an toan nhat de lam song song, vi hai may co the xu ly file rieng. Neu muon dong bo that su giua hai may, nen dung Git, iCloud Drive, Google Drive hoac Dropbox cho thu muc project.

### 2. Chuyen lich su chat va workspace Codex

Dung script nay neu can chuyen ca lich su chat, session, config va toan bo thu muc `Documents/Codex`:

```bash
bash codex-transfer/export_codex_snapshot.sh
```

Script se tao snapshot gom:

- `$HOME/.codex` nhung mac dinh KHONG copy `auth.json`.
- `$HOME/Documents/Codex`.
- Ban backup SQLite an toan cua `logs_2.sqlite` va `state_5.sqlite`.

Mac dinh script loai bot:

- `auth.json` de khong chuyen token dang nhap.
- cache/tmp de giam dung luong.
- cac file `.tar.gz` cu trong thu muc export.

Neu that su muon copy ca token dang nhap, chay:

```bash
INCLUDE_AUTH=1 bash codex-transfer/export_codex_snapshot.sh
```

Khong nen lam cach nay neu gui file cho nguoi khac.

## Import tren may moi

1. Cai Codex tren may moi.
2. Copy file `.tar.gz` va thu muc `codex-transfer` sang may moi.
3. Dong Codex tren may moi.
4. Chay:

```bash
bash codex-transfer/import_codex_snapshot.sh /path/to/codex-local-snapshot-YYYYMMDD-HHMMSS.tar.gz
```

Script import se tu dong di chuyen du lieu Codex cu tren may moi vao:

```text
$HOME/codex-import-backups/
```

Sau do mo lai Codex. Neu snapshot khong co `auth.json`, ban can dang nhap lai.

## Luu y quan trong

Khong sync live thu muc `$HOME/.codex` bang iCloud/Dropbox/Drive khi Codex dang mo tren hai may. Lich su chat nam trong SQLite, neu hai may cung ghi vao cung mot database co the bi hong session hoac mat du lieu.

Mo hinh an toan:

- Dong bo file project bang Git/cloud.
- Moi may dung Codex rieng.
- Khi can chuyen lich su chat, tao snapshot bang `export_codex_snapshot.sh`, copy sang may moi, roi import.

