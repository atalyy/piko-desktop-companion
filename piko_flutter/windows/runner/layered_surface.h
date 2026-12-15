#ifndef PIKO_LAYERED_SURFACE_H_
#define PIKO_LAYERED_SURFACE_H_

#include <windows.h>

#include <cstddef>
#include <cstdint>

namespace piko {

class LayeredSurface {
 public:
  LayeredSurface();
  ~LayeredSurface();
  LayeredSurface(const LayeredSurface&) = delete;
  LayeredSurface& operator=(const LayeredSurface&) = delete;

  // Flutter supplies premultiplied RGBA. Windows expects premultiplied BGRA.
  bool Present(HWND window, const uint8_t* rgba, size_t count,
               int width, int height, POINT position, bool input = true);

 private:
  bool Resize(int width, int height);
  HDC dc_ = nullptr;
  HBITMAP bitmap_ = nullptr;
  HGDIOBJ original_ = nullptr;
  uint8_t* pixels_ = nullptr;
  int width_ = 0;
  int height_ = 0;
};

constexpr DWORD kOverlayStyle =
    WS_EX_LAYERED | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW;

}  // namespace piko

#endif
