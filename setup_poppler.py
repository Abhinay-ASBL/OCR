#!/usr/bin/env python3
"""
Helper script to set up Poppler path in config.py
"""
import os
from pathlib import Path
import re

def find_poppler():
    """Try to find Poppler installation"""
    common_paths = [
        r"C:\poppler\Library\bin",
        r"C:\Program Files\poppler\Library\bin",
        r"C:\Program Files (x86)\poppler\Library\bin",
        Path.home() / "poppler" / "Library" / "bin",
        Path.home() / "poppler" / "bin",
    ]
    
    home = Path.home()
    for poppler_dir in home.glob("poppler*"):
        bin_path = poppler_dir / "Library" / "bin"
        if bin_path.exists():
            common_paths.append(bin_path)
        bin_path = poppler_dir / "bin"
        if bin_path.exists():
            common_paths.append(bin_path)
    
    for path in common_paths:
        path = Path(path)
        if path.exists():
            pdftoppm = path / "pdftoppm.exe"
            if pdftoppm.exists():
                return str(path)
    
    return None

def update_config(poppler_path):
    """Update config.py with Poppler path"""
    config_file = Path(__file__).parent / "config.py"
    
    if not config_file.exists():
        print("❌ config.py not found!")
        return False
    
    # Read config file
    with open(config_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find and replace POPPLER_PATH line
    pattern = r'POPPLER_PATH\s*=\s*.*'
    replacement = f'POPPLER_PATH = r"{poppler_path}"'
    
    if re.search(pattern, content):
        new_content = re.sub(pattern, replacement, content)
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(new_content)
        return True
    else:
        print("❌ Could not find POPPLER_PATH in config.py")
        return False

def main():
    print("="*70)
    print("🔧 Poppler Path Setup Helper")
    print("="*70)
    print()
    
    # Try to auto-detect
    print("🔍 Searching for Poppler installation...")
    detected_path = find_poppler()
    
    if detected_path:
        print(f"✅ Found Poppler at: {detected_path}")
        response = input(f"\nUse this path? (y/n): ").strip().lower()
        if response == 'y':
            if update_config(detected_path):
                print(f"\n✅ Updated config.py with Poppler path!")
                print(f"   Path: {detected_path}")
                print("\n🎉 Done! Restart your application to use Poppler.")
                return
            else:
                print("\n❌ Failed to update config.py")
                return
    else:
        print("❌ Poppler not found in common locations.")
        print()
    
    # Manual entry
    print("📝 Manual Setup:")
    print("   1. Download Poppler: https://github.com/oschwartz10612/poppler-windows/releases/")
    print("   2. Extract to a folder (e.g., C:\\poppler)")
    print("   3. Enter the path to the 'bin' folder below")
    print()
    
    path = input("Enter Poppler bin path (e.g., C:\\poppler\\Library\\bin): ").strip()
    
    if not path:
        print("\n❌ No path entered. Cancelled.")
        return
    
    # Validate path
    path_obj = Path(path)
    if not path_obj.exists():
        print(f"\n⚠️  Warning: Path does not exist: {path}")
        response = input("Continue anyway? (y/n): ").strip().lower()
        if response != 'y':
            return
    
    pdftoppm = path_obj / "pdftoppm.exe"
    if not pdftoppm.exists():
        print(f"\n⚠️  Warning: pdftoppm.exe not found at: {pdftoppm}")
        response = input("Continue anyway? (y/n): ").strip().lower()
        if response != 'y':
            return
    
    # Update config
    if update_config(path):
        print(f"\n✅ Updated config.py with Poppler path!")
        print(f"   Path: {path}")
        print("\n🎉 Done! Restart your application to use Poppler.")
    else:
        print("\n❌ Failed to update config.py")
        print("\n💡 Manual fix: Edit config.py and set:")
        print(f"   POPPLER_PATH = r\"{path}\"")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Cancelled by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")


