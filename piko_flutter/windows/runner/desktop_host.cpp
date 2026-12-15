#include "desktop_host.h"

#include <flutter/standard_method_codec.h>
#include <flutter_windows.h>
#include <mmsystem.h>

#include <algorithm>
#include <cwchar>
#include <utility>

#include "resource.h"

namespace piko {
namespace {

using Value = flutter::EncodableValue;
using Map = flutter::EncodableMap;
using List = flutter::EncodableList;
constexpr UINT kTray = WM_APP + 12;
constexpr UINT_PTR kDragTimer = 1;
constexpr wchar_t kClass[] = L"PikoFlutterOverlay";
constexpr wchar_t kBubbleClass[] = L"PikoFlutterBubble";
constexpr wchar_t kRunKey[] = L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
constexpr wchar_t kStartupName[] = L"Piko Flutter Desktop Companion";

const Value& Get(const Map& map, const char* key) {
  static const Value empty;
  const auto item = map.find(Value(key));
  return item == map.end() ? empty : item->second;
}

int Number(const Map& map, const char* key) {
  const auto* value = std::get_if<int32_t>(&Get(map, key));
  return value ? *value : 0;
}

bool Flag(const Map& map, const char* key) {
  const auto* value = std::get_if<bool>(&Get(map, key));
  return value && *value;
}

void ShowWithoutActivation(HWND window) {
  SetWindowPos(window, nullptr, 0, 0, 0, 0,
               SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW);
}

Value Bounds(const RECT& r) {
  return Value(List{Value(static_cast<int>(r.left)), Value(static_cast<int>(r.top)),
                    Value(static_cast<int>(r.right)), Value(static_cast<int>(r.bottom))});
}

BOOL CALLBACK CollectMonitor(HMONITOR monitor, HDC, LPRECT, LPARAM param) {
  auto& screens = *reinterpret_cast<List*>(param);
  MONITORINFO info{sizeof(MONITORINFO)};
  if (!GetMonitorInfoW(monitor, &info)) return TRUE;
  const UINT dpi = FlutterDesktopGetDpiForMonitor(monitor);
  screens.emplace_back(Map{{Value("bounds"), Bounds(info.rcMonitor)},
                           {Value("work"), Bounds(info.rcWork)},
                           {Value("dpi"), Value(static_cast<int>(dpi ? dpi : 96))},
                           {Value("primary"), Value((info.dwFlags & MONITORINFOF_PRIMARY) != 0)}});
  return TRUE;
}

bool Fullscreen(HWND overlay, HWND controls) {
  const HWND foreground = GetForegroundWindow();
  if (!foreground || foreground == controls || foreground == overlay ||
      foreground == GetDesktopWindow() || foreground == GetShellWindow()) return false;
  wchar_t klass[96]{};
  GetClassNameW(foreground, klass, ARRAYSIZE(klass));
  for (const auto* excluded : {L"Progman", L"WorkerW", L"Shell_TrayWnd", L"Shell_SecondaryTrayWnd"}) {
    if (wcscmp(klass, excluded) == 0) return false;
  }
  const auto style = GetWindowLongPtrW(foreground, GWL_STYLE);
  if ((style & WS_CAPTION) == WS_CAPTION && (style & WS_MAXIMIZE)) return false;
  RECT rect{};
  MONITORINFO info{sizeof(MONITORINFO)};
  if (!GetWindowRect(foreground, &rect) ||
      !GetMonitorInfoW(MonitorFromWindow(overlay, MONITOR_DEFAULTTONEAREST), &info)) return false;
  const RECT& screen = info.rcMonitor;
  return rect.left <= screen.left + 2 && rect.top <= screen.top + 2 &&
         rect.right >= screen.right - 2 && rect.bottom >= screen.bottom - 2;
}

bool Startup(bool enabled) {
  HKEY key = nullptr;
  if (RegCreateKeyExW(HKEY_CURRENT_USER, kRunKey, 0, nullptr, 0, KEY_SET_VALUE,
                      nullptr, &key, nullptr) != ERROR_SUCCESS) return false;
  LONG status;
  if (enabled) {
    std::wstring path(32768, L'\0');
    const DWORD size = GetModuleFileNameW(nullptr, path.data(), static_cast<DWORD>(path.size()));
    if (size == 0 || size == path.size()) {
      RegCloseKey(key);
      return false;
    }
    path.resize(size);
    const std::wstring command = L"\"" + path + L"\"";
    status = RegSetValueExW(key, kStartupName, 0, REG_SZ,
        reinterpret_cast<const BYTE*>(command.c_str()),
        static_cast<DWORD>((command.size() + 1) * sizeof(wchar_t)));
  } else {
    status = RegDeleteValueW(key, kStartupName);
    if (status == ERROR_FILE_NOT_FOUND) status = ERROR_SUCCESS;
  }
  RegCloseKey(key);
  return status == ERROR_SUCCESS;
}

}  // namespace

DesktopHost::DesktopHost(HWND controls, flutter::BinaryMessenger* messenger)
    : controls_(controls),
      channel_(messenger, "piko/desktop", &flutter::StandardMethodCodec::GetInstance()) {
  const HINSTANCE instance = GetModuleHandleW(nullptr);
  WNDCLASSW klass{};
  klass.style = CS_DBLCLKS;
  klass.lpfnWndProc = WindowProc;
  klass.hInstance = instance;
  klass.hCursor = LoadCursor(nullptr, IDC_ARROW);
  klass.lpszClassName = kClass;
  RegisterClassW(&klass);
  klass.lpszClassName = kBubbleClass;
  RegisterClassW(&klass);
  overlay_ = CreateWindowExW(kOverlayStyle, kClass, L"Piko", WS_POPUP,
                            0, 0, 0, 0, nullptr, nullptr, instance, this);
  bubble_ = CreateWindowExW(kOverlayStyle | WS_EX_TRANSPARENT, kBubbleClass, L"",
                           WS_POPUP, 0, 0, 0, 0, nullptr, nullptr, instance, this);
  taskbar_created_ = RegisterWindowMessageW(L"TaskbarCreated");
  AddTray();
  channel_.SetMethodCallHandler([this](const Call& call, auto result) {
    OnCall(call, std::move(result));
  });
}

DesktopHost::~DesktopHost() {
  channel_.SetMethodCallHandler(nullptr);
  PlaySoundW(nullptr, nullptr, 0);
  Shell_NotifyIconW(NIM_DELETE, &tray_);
  if (bubble_) DestroyWindow(bubble_);
  if (overlay_) DestroyWindow(overlay_);
}

void DesktopHost::AddTray() {
  if (!overlay_) return;
  tray_.cbSize = sizeof(tray_);
  tray_.hWnd = overlay_;
  tray_.uID = 1;
  tray_.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
  tray_.uCallbackMessage = kTray;
  tray_.hIcon = LoadIconW(GetModuleHandleW(nullptr), MAKEINTRESOURCEW(IDI_APP_ICON));
  wcscpy_s(tray_.szTip, ARRAYSIZE(tray_.szTip), L"Piko — Desktop Companion");
  Shell_NotifyIconW(NIM_ADD, &tray_);
}

void DesktopHost::CallDart(const std::string& method, Value value) {
  channel_.InvokeMethod(method, std::make_unique<Value>(std::move(value)));
}

void DesktopHost::CloseControls() {
  ShowWindow(controls_, SW_HIDE);
  CallDart("closeControls");
}

Value DesktopHost::DesktopSnapshot(bool full) const {
  POINT cursor{};
  GetCursorPos(&cursor);
  Map result{{Value("x"), Value(static_cast<int>(cursor.x))},
             {Value("y"), Value(static_cast<int>(cursor.y))}};
  if (full) {
    List monitors;
    EnumDisplayMonitors(nullptr, nullptr, CollectMonitor, reinterpret_cast<LPARAM>(&monitors));
    result.emplace(Value("screens"), Value(std::move(monitors)));
    result.emplace(Value("fullscreen"), Value(Fullscreen(overlay_, controls_)));
  }
  return Value(std::move(result));
}

void DesktopHost::OnCall(const Call& call, std::unique_ptr<Result> result) {
  const auto& method = call.method_name();
  const auto* args = call.arguments() ? std::get_if<Map>(call.arguments()) : nullptr;
  if (method == "sample") {
    result->Success(DesktopSnapshot(true));
    return;
  }
  if (method == "present" || method == "bubble") {
    if (!args) {
      result->Error("argument", "Missing frame");
      return;
    }
    const auto* bytes = std::get_if<std::vector<uint8_t>>(&Get(*args, "pixels"));
    const bool bubble = method == "bubble";
    HWND window = bubble ? bubble_ : overlay_;
    auto& surface = bubble ? bubble_surface_ : character_surface_;
    if (!window || !bytes || !surface.Present(window, bytes->data(), bytes->size(),
        Number(*args, "width"), Number(*args, "height"),
        {Number(*args, "x"), Number(*args, "y")}, !bubble)) {
      result->Error("present", "UpdateLayeredWindow failed");
      return;
    }
    if (!bubble) have_frame_ = true;
    if (visible_ && !IsWindowVisible(window)) ShowWithoutActivation(window);
    result->Success(DesktopSnapshot(false));
    return;
  }
  if (method == "hideBubble") {
    ShowWindow(bubble_, SW_HIDE);
  } else if (method == "configure" && args) {
    visible_ = Flag(*args, "visible");
    manually_hidden_ = Flag(*args, "manual");
    topmost_ = Flag(*args, "topmost");
    for (HWND window : {overlay_, bubble_}) {
      SetWindowPos(window, topmost_ ? HWND_TOPMOST : HWND_NOTOPMOST,
                   0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    }
    if (visible_ && have_frame_) ShowWithoutActivation(overlay_);
    if (!visible_) {
      if (tracking_) ReleasePointer();
      ShowWindow(overlay_, SW_HIDE);
      ShowWindow(bubble_, SW_HIDE);
    }
  } else if (method == "controls") {
    ShowWindow(controls_, SW_RESTORE);
    SetForegroundWindow(controls_);
  } else if (method == "closeControls") {
    ShowWindow(controls_, SW_HIDE);
  } else if (method == "startup" && args) {
    if (!Startup(Flag(*args, "enabled"))) {
      result->Error("startup", "Could not change Windows startup");
      return;
    }
  } else if (method == "sound" && call.arguments()) {
    const auto* bytes = std::get_if<std::vector<uint8_t>>(call.arguments());
    if (bytes && !bytes->empty()) {
      PlaySoundW(nullptr, nullptr, 0);
      audio_ = *bytes;
      PlaySoundW(reinterpret_cast<LPCWSTR>(audio_.data()), nullptr,
                 SND_ASYNC | SND_MEMORY | SND_NODEFAULT);
    }
  } else if (method == "fatal" && call.arguments()) {
    const auto* message = std::get_if<std::string>(call.arguments());
    if (message) {
      const int count = MultiByteToWideChar(CP_UTF8, 0, message->c_str(), -1, nullptr, 0);
      if (count > 0) {
        std::wstring wide(count, L'\0');
        MultiByteToWideChar(CP_UTF8, 0, message->c_str(), -1, wide.data(), count);
        MessageBoxW(nullptr, wide.c_str(), L"Piko", MB_OK | MB_ICONERROR);
      }
    }
  } else if (method == "quit") {
    result->Success();
    PostQuitMessage(0);
    return;
  } else {
    result->NotImplemented();
    return;
  }
  result->Success();
}

void DesktopHost::Menu(bool tray) {
  const HMENU menu = CreatePopupMenu();
  if (!menu) return;
  if (tray) {
    AppendMenuW(menu, MF_STRING, 1, manually_hidden_ ? L"Piko’yu göster" : L"Piko’yu gizle");
  } else {
    AppendMenuW(menu, MF_STRING, 2, L"Besle");
    AppendMenuW(menu, MF_STRING, 3, L"Sev");
    AppendMenuW(menu, MF_STRING, 4, L"Oyna");
    AppendMenuW(menu, MF_STRING, 5, L"Temizle");
    AppendMenuW(menu, MF_STRING, 6, L"Uyut");
  }
  AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
  AppendMenuW(menu, MF_STRING, 7, L"Durum");
  AppendMenuW(menu, MF_STRING, 8, L"Gardırop");
  AppendMenuW(menu, MF_STRING, 9, L"Ayarlar");
  AppendMenuW(menu, MF_SEPARATOR, 0, nullptr);
  AppendMenuW(menu, MF_STRING, 10, L"Çıkış");
  POINT pointer{};
  GetCursorPos(&pointer);
  const HWND previous = GetForegroundWindow();
  SetForegroundWindow(overlay_);
  const UINT action = TrackPopupMenu(menu, TPM_RETURNCMD | TPM_RIGHTBUTTON,
      pointer.x, pointer.y, 0, overlay_, nullptr);
  PostMessageW(overlay_, WM_NULL, 0, 0);
  if (GetForegroundWindow() == overlay_ && previous && previous != overlay_) {
    SetForegroundWindow(previous);
  }
  DestroyMenu(menu);
  constexpr const char* actions[] = {
      "", "toggle", "feed", "love", "play", "clean", "sleep",
      "status", "wardrobe", "settings", "quit"};
  if (action > 0 && action < ARRAYSIZE(actions)) CallDart("action", Value(actions[action]));
}

void DesktopHost::MovePointer() {
  POINT point{};
  GetCursorPos(&point);
  if (point.x == last_move_.x && point.y == last_move_.y) return;
  last_move_ = point;
  CallDart("move", DesktopSnapshot(false));
}

void DesktopHost::ReleasePointer() {
  if (!tracking_) return;
  tracking_ = false;
  KillTimer(overlay_, kDragTimer);
  if (GetCapture() == overlay_) ReleaseCapture();
  CallDart("up", DesktopSnapshot(false));
}

LRESULT CALLBACK DesktopHost::WindowProc(HWND hwnd, UINT message,
                                        WPARAM wparam, LPARAM lparam) {
  if (message == WM_NCCREATE) {
    const auto* create = reinterpret_cast<CREATESTRUCTW*>(lparam);
    SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(create->lpCreateParams));
  }
  auto* host = reinterpret_cast<DesktopHost*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
  return host ? host->Handle(hwnd, message, wparam, lparam)
              : DefWindowProcW(hwnd, message, wparam, lparam);
}

LRESULT DesktopHost::Handle(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam) {
  if (message == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
  if (hwnd != overlay_) return DefWindowProcW(hwnd, message, wparam, lparam);
  if (message == taskbar_created_) {
    AddTray();
    return 0;
  }
  if (message == kTray) {
    if (lparam == WM_LBUTTONUP) CallDart("action", Value("toggle"));
    if (lparam == WM_RBUTTONUP) Menu(true);
    return 0;
  }
  switch (message) {
    case WM_CLOSE:
      CallDart("action", Value("quit"));
      return 0;
    case WM_LBUTTONDOWN:
    case WM_LBUTTONDBLCLK:
      tracking_ = true;
      GetCursorPos(&last_move_);
      SetCapture(hwnd);
      // The overlay has no foreground focus. Poll during a drag so movement
      // beyond the window still arrives when Windows limits mouse capture.
      SetTimer(hwnd, kDragTimer, 16, nullptr);
      CallDart(message == WM_LBUTTONDOWN ? "down" : "double", DesktopSnapshot(false));
      return 0;
    case WM_MOUSEMOVE:
      if (tracking_) MovePointer();
      return 0;
    case WM_LBUTTONUP:
      ReleasePointer();
      return 0;
    case WM_TIMER:
      if (wparam == kDragTimer && tracking_) {
        MovePointer();
        const int button = GetSystemMetrics(SM_SWAPBUTTON) ? VK_RBUTTON : VK_LBUTTON;
        if (!(GetAsyncKeyState(button) & 0x8000)) ReleasePointer();
      }
      return 0;
    case WM_RBUTTONUP:
      Menu(false);
      return 0;
    default:
      return DefWindowProcW(hwnd, message, wparam, lparam);
  }
}

}  // namespace piko
