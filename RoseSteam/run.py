import ctypes
import os
from pathlib import Path
import shutil
import sys


def show_message(title: str, text: str, flags: int = 0x40) -> None:
    """Penceresiz (.exe --noconsole) modda bilgi/uyarı/hata kutusu gösterir."""
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, flags)
    except Exception:
        pass


def get_resource_dir() -> Path:
    """--onefile exe içindeki geçici dizini veya script klasörünü döndürür."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent


def get_desktop_path() -> Path:
    """Kullanıcının Masaüstü klasör yolunu döndürür."""
    onedrive = os.environ.get("OneDrive")
    if onedrive:
        for candidate in (Path(onedrive) / "Desktop", Path(onedrive) / "Masaüstü"):
            if candidate.exists() and candidate.is_dir():
                return candidate

    for candidate in (Path.home() / "Desktop", Path.home() / "Masaüstü"):
        if candidate.exists() and candidate.is_dir():
            return candidate

    return Path.home() / "Desktop"


def resolve_source_folder() -> Path | None:
    """Sürükle-bırak ile gelen argümandan klasör yolunu alır."""
    if len(sys.argv) <= 1:
        show_message(
            "RoseSteam",
            "Bir klasörü tutup doğrudan RoseSteam.exe üzerine sürükleyip bırakın.",
            0x30,
        )
        return None

    raw_arg = " ".join(sys.argv[1:]).strip().strip('"').strip("'")
    if not raw_arg:
        show_message("RoseSteam - Hata", "Klasör yolu boş bırakılamaz.", 0x10)
        return None

    p = Path(raw_arg)
    if not p.exists() or not p.is_dir():
        show_message(
            "RoseSteam - Hata",
            f"Geçerli bir klasör bulunamadı -> {p}",
            0x10,
        )
        return None
    return p


def get_unique_backup_path(backup_dir: Path, filename: str) -> Path:
    """yedekdll içinde isim çakışması olursa bozmadan benzersiz hedef yol üretir."""
    candidate = backup_dir / filename
    if not candidate.exists():
        return candidate
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    idx = 1
    while True:
        alt = backup_dir / f"{stem}_{idx}{suffix}"
        if not alt.exists():
            return alt
        idx += 1


def main() -> None:
    base_dir = get_resource_dir()
    source_folder = resolve_source_folder()
    if source_folder is None:
        return

    desktop_dir = get_desktop_path()
    copied_folder = desktop_dir / source_folder.name

    # 1. Klasörü içindekilerle birlikte birebir Masaüstüne kopyala
    if copied_folder.exists():
        shutil.copytree(source_folder, copied_folder, dirs_exist_ok=True)
    else:
        shutil.copytree(source_folder, copied_folder)

    # 2. Kopyalanan klasör içinde dll dosyalarını tara
    found_64 = [
        p
        for p in copied_folder.rglob("*")
        if p.is_file() and p.name.lower() == "steam_api64.dll"
    ]
    found_32 = [
        p
        for p in copied_folder.rglob("*")
        if p.is_file() and p.name.lower() == "steam_api.dll"
    ]

    if found_64:
        target_dll_name = "steam_api64.dll"
        found_targets = found_64
    elif found_32:
        target_dll_name = "steam_api.dll"
        found_targets = found_32
    else:
        show_message(
            "RoseSteam - Uyarı",
            "Kopyalanan klasörde steam_api64.dll veya steam_api.dll bulunamadı.",
            0x30,
        )
        return

    replacement_dll = base_dir / target_dll_name
    if not replacement_dll.is_file():
        show_message(
            "RoseSteam - Hata",
            f"RoseSteam içinde '{target_dll_name}' bulunamadı -> {replacement_dll}",
            0x10,
        )
        return

    # 3. yedekdll klasörünü oluştur, orijinali taşı ve gömülü dll'i yerine koy
    backup_dir = copied_folder / "yedekdll"
    backup_dir.mkdir(parents=True, exist_ok=True)

    for original_dll_path in found_targets:
        backup_target = get_unique_backup_path(backup_dir, original_dll_path.name)
        shutil.move(str(original_dll_path), str(backup_target))
        shutil.copy2(str(replacement_dll), str(original_dll_path))

    show_message(
        "RoseSteam - Tamamlandı",
        f"Hedef: {copied_folder}\nAlgılanan: {target_dll_name} ({len(found_targets)} adet)\nYedek: {backup_dir}",
        0x40,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        show_message("RoseSteam", "İşlem iptal edildi.", 0x30)
    except Exception as exc:
        show_message("RoseSteam - Hata", f"Hata oluştu: {exc}", 0x10)