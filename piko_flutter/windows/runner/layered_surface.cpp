#include "layered_surface.h"

namespace piko {

LayeredSurface::LayeredSurface() : dc_(CreateCompatibleDC(nullptr)) {}

LayeredSurface::~LayeredSurface() {
  if (bitmap_) {
    SelectObject(dc_, original_);
    DeleteObject(bitmap_);
  }
  if (dc_) DeleteDC(dc_);
}

bool LayeredSurface::Resize(int width, int height) {
  if (width == width_ && height == height_) return true;
  if (!dc_) return false;
  BITMAPINFO info{};
  info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
  info.bmiHeader.biWidth = width;
  info.bmiHeader.biHeight = -height;
  info.bmiHeader.biPlanes = 1;
  info.bmiHeader.biBitCount = 32;
  void* data = nullptr;
  HBITMAP next = CreateDIBSection(dc_, &info, DIB_RGB_COLORS, &data, nullptr, 0);
  if (!next) return false;
  HGDIOBJ previous = SelectObject(dc_, next);
  if (!previous || previous == HGDI_ERROR) {
    DeleteObject(next);
    return false;
  }
  if (bitmap_) {
    DeleteObject(bitmap_);
  } else {
    original_ = previous;
  }
  bitmap_ = next;
  pixels_ = static_cast<uint8_t*>(data);
  width_ = width;
  height_ = height;
  return true;
}

bool LayeredSurface::Present(HWND window, const uint8_t* rgba, size_t count,
                             int width, int height, POINT position, bool input) {
  if (width <= 0 || width > 4096 || height <= 0 || height > 4096 ||
      count != static_cast<size_t>(width) * height * 4 || !Resize(width, height)) {
    return false;
  }
  for (size_t i = 0; i < count; i += 4) {
    pixels_[i] = rgba[i + 2];
    pixels_[i + 1] = rgba[i + 1];
    pixels_[i + 2] = rgba[i];
    pixels_[i + 3] = rgba[i + 3];
  }
  const LONG_PTR style = kOverlayStyle | (input ? 0 : WS_EX_TRANSPARENT) |
                         (GetWindowLongPtr(window, GWL_EXSTYLE) & WS_EX_TOPMOST);
  if (GetWindowLongPtr(window, GWL_EXSTYLE) != style) {
    SetWindowLongPtr(window, GWL_EXSTYLE, style);
  }
  SIZE size{width, height};
  POINT source{};
  BLENDFUNCTION blend{AC_SRC_OVER, 0, 255, AC_SRC_ALPHA};
  return UpdateLayeredWindow(window, nullptr, &position, &size, dc_, &source,
                             0, &blend, ULW_ALPHA) != FALSE;
}

}  // namespace piko
