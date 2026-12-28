# bt-kvm — Windows Bluetooth Keyboard and Mouse Switcher

Turn your Windows PC into a standard **BLE Bluetooth keyboard and mouse (HID over GATT)**. Use a keyboard shortcut to switch your PC's keyboard and five-button mouse input to an **Android or iPhone**—useful for screen mirroring, typing on your phone, and switching between multiple devices.

* No app is required on your phone, and USB debugging / ADB is not needed.
* Runs in the Windows system tray without a console window.
* Supports multiple connected devices (Android and iPhone) and lets you choose the active target.
* Includes English and Simplified Chinese tray menus; the startup language follows the Windows display language, and can be changed from the tray menu.
* Shows the Windows computer name used for BLE discovery in the tray status.
* Includes single-instance protection, an option to launch at startup, and rotating logs (2 MB × 5 files).

---

## System requirements

* **Operating system:** Windows 10 (19041+) or Windows 11
* **Hardware:** A Bluetooth adapter that supports the **BLE peripheral role** (supported by most built-in laptop adapters)

---

## Quick start (using the `.exe`)

1. **Download and launch**
   * Place `bt-kvm.exe` in a permanent folder and double-click it. It runs without a window; its icon appears in the system tray.
   * To launch the app at startup, right-click the tray icon and enable **Start with Windows**.

2. **Pair your phone for the first time (important: launch `bt-kvm.exe` before pairing or connecting)**
   * **iPhone / iPad:** Open **Settings → Bluetooth**, find your **computer's name**, and tap it to pair.
   * **Android (including Xiaomi, HyperOS, Huawei, OPPO, vivo, and others):**
     1. Open **Settings → Bluetooth → Pair new device**, then tap your **computer's name**.
     2. After pairing, open the settings for the computer and make sure **Input device** is enabled.
     3. ⚠️ **If this Android phone was paired with your computer before:** Android may cache an old service list (GATT cache) for connected BLE devices. With `bt-kvm.exe` running, disconnect and reconnect to the computer from Android's Bluetooth settings. If the HID device still does not appear, unpair the computer on Android, remove the phone in Windows Bluetooth settings, and pair again.

3. **Tray icon status**
   * **Gray:** No phone connected
   * **Green:** A phone is connected; input is in **PC mode**
   * **Blue:** **Phone mode** is active; keyboard and mouse input is forwarded to the phone
   * At startup, the app selects Simplified Chinese if the Windows display language is Chinese; otherwise it selects English. Choose **Language / 语言** in the tray menu to switch languages manually.
   * The tray status shows **Advertising as** followed by the Windows computer name phones see when discovering the Bluetooth keyboard. To change it, rename the PC in **Settings → System → About**, then restart `bt-kvm.exe`.

---

## Keyboard shortcuts

| Shortcut | Action |
| :--- | :--- |
| **`Alt` + the key directly above `Tab`** | Toggle between **PC mode** and **Phone mode** (high beep = phone; low beep = PC) |
| **`Alt + Shift` + the key directly above `Tab`** | Cycle through connected Bluetooth devices and change the active target |
| **Press `Esc` 3 times** | Emergency escape in Phone mode; force a switch back to PC mode |

> Note: The tray menu detects the active Windows keyboard layout at startup and shows the corresponding unshifted key label for the key directly above `Tab` (for example, `` ` `` on US layouts and `^` on German layouts). Restart the app after changing keyboard layouts. On most laptop and external keyboards, the `Fn` key is handled by the keyboard firmware and cannot be captured by Windows.
>
> Phone mode forwards physical key positions so the phone can interpret them with its own keyboard layout. To type as on your Windows keyboard, set the same layout on the phone (for example, German).

---

## FAQ

### 1. My Android device does not appear in the target device list.

* Make sure `bt-kvm.exe` is **running before** you connect or reconnect from Android.
* If the phone was paired before, Android may reuse an old Bluetooth session without rescanning for service `0x1812` (HID). While `bt-kvm.exe` is running, disconnect and reconnect the computer (or unpair and pair again). You can also right-click the tray icon and choose **Refresh Bluetooth advertisement**.

### 2. A black mouse pointer appears in a mobile game, and I cannot move the camera by moving the mouse.

* The pointer indicates that the Bluetooth mouse is working.
* Mobile games are generally designed for touch or controllers and may not support pointer lock (`requestPointerCapture` / `GCMouse`). The phone therefore treats the Bluetooth mouse as a regular pointer. **Hold the left mouse button and drag** to move the camera, just as you would with a physical Bluetooth mouse.

### 3. Where can I find the logs?

Right-click the tray icon and choose **Open log folder**. Logs are saved next to `bt-kvm.exe` at `logs\bt-kvm.log`. Each log file is limited to 2 MB, and up to five rotated backups are kept.

---

## Run from source and build

This project uses [`uv`](https://docs.astral.sh/uv/) to manage dependencies (Python >= 3.11):

```powershell
# Install dependencies
uv sync

# Run in development mode
.\.venv\Scripts\python.exe -m bt_kvm.main

# Build a single-file, windowless executable (output: dist\bt-kvm.exe)
.\.venv\Scripts\pyinstaller.exe src\bt_kvm\main.py --noconfirm --clean --onefile --noconsole --name bt-kvm --collect-all winrt --paths src
```
