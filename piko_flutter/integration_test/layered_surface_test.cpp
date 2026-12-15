#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#include "../windows/runner/layered_surface.h"

#include <dwmapi.h>

#include <cstdio>
#include <vector>

namespace {
COLORREF ScreenPixel(int x, int y) {
  HDC screen = GetDC(nullptr);
  HDC memory = CreateCompatibleDC(screen);
  HBITMAP pixel = CreateCompatibleBitmap(screen, 1, 1);
  HGDIOBJ original = SelectObject(memory, pixel);
  const auto color = BitBlt(memory, 0, 0, 1, 1, screen, x, y, SRCCOPY | CAPTUREBLT)
                         ? GetPixel(memory, 0, 0) : CLR_INVALID;
  SelectObject(memory, original);
  DeleteObject(pixel);
  DeleteDC(memory);
  ReleaseDC(nullptr, screen);
  return color;
}

LRESULT CALLBACK OverlayProc(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam) {
  if (message == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
  return DefWindowProcW(hwnd, message, wparam, lparam);
}
}

int main() {
  SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
  const HINSTANCE instance = GetModuleHandleW(nullptr);
  WNDCLASSW klass{};
  klass.lpfnWndProc = OverlayProc;
  klass.hInstance = instance;
  klass.hbrBackground = reinterpret_cast<HBRUSH>(COLOR_WINDOW + 1);
  klass.lpszClassName = L"PikoLayeredSurfaceTest";
  if (!RegisterClassW(&klass)) return 1;
  HWND base = CreateWindowExW(WS_EX_TOPMOST, klass.lpszClassName, L"", WS_POPUP,
                             60, 60, 120, 120, nullptr, nullptr, instance, nullptr);
  HWND overlay = CreateWindowExW(piko::kOverlayStyle | WS_EX_TOPMOST,
      klass.lpszClassName, L"", WS_POPUP, 0, 0, 0, 0,
      nullptr, nullptr, instance, nullptr);
  if (!base || !overlay) return 2;
  ShowWindow(base, SW_SHOWNOACTIVATE);
  UpdateWindow(base);
  DwmFlush();
  Sleep(80);
  const COLORREF previous_corner = ScreenPixel(70, 70);
  HWND foreground = GetForegroundWindow();
  piko::LayeredSurface surface;
  std::vector<uint8_t> pixels(100 * 100 * 4);
  for (int y = 30; y < 70; ++y) {
    for (int x = 30; x < 70; ++x) {
      const int i = (y * 100 + x) * 4;
      pixels[i] = 255;
      pixels[i + 1] = 200;
      pixels[i + 3] = 255;
    }
  }
  if (!surface.Present(overlay, pixels.data(), pixels.size(), 100, 100, {65, 65})) {
    return 3;
  }
  SetWindowPos(overlay, HWND_TOPMOST, 0, 0, 0, 0,
               SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW);
  DwmFlush();
  Sleep(80);
  const bool transparent = WindowFromPoint({70, 70}) == base;
  const bool solid = WindowFromPoint({115, 115}) == overlay;
  const auto corner = ScreenPixel(70, 70);
  const auto color = ScreenPixel(115, 115);
  const bool pixels_correct = previous_corner != CLR_INVALID &&
      corner == previous_corner && color == RGB(255, 200, 0);
  const bool no_activation = foreground == GetForegroundWindow() &&
      SendMessageW(overlay, WM_MOUSEACTIVATE, 0, 0) == MA_NOACTIVATE;
  std::printf("transparent=%d solid=%d no_activation=%d correct_pixels=%d\n",
              transparent, solid, no_activation, pixels_correct);
  if (!pixels_correct) std::printf("before=%06lx corner=%06lx body=%06lx\n",
                                  previous_corner, corner, color);
  DestroyWindow(overlay);
  DestroyWindow(base);
  return transparent && solid && no_activation && pixels_correct ? 0 : 4;
}
