#ifndef PIKO_DESKTOP_HOST_H_
#define PIKO_DESKTOP_HOST_H_

#include <windows.h>

#include <flutter/encodable_value.h>
#include <flutter/method_channel.h>

#include <shellapi.h>

#include "layered_surface.h"

namespace piko {

class DesktopHost {
 public:
  DesktopHost(HWND controls, flutter::BinaryMessenger* messenger);
  ~DesktopHost();
  bool available() const { return overlay_ && bubble_; }
  void CloseControls();

 private:
  using Value = flutter::EncodableValue;
  using Call = flutter::MethodCall<Value>;
  using Result = flutter::MethodResult<Value>;

  static LRESULT CALLBACK WindowProc(HWND hwnd, UINT message, WPARAM wparam,
                                     LPARAM lparam);
  LRESULT Handle(HWND hwnd, UINT message, WPARAM wparam, LPARAM lparam);
  void CallDart(const std::string& method, Value value = Value());
  void OnCall(const Call& call, std::unique_ptr<Result> result);
  void AddTray();
  void Menu(bool tray);
  void MovePointer();
  void ReleasePointer();
  Value DesktopSnapshot(bool full) const;

  HWND controls_;
  HWND overlay_ = nullptr;
  HWND bubble_ = nullptr;
  LayeredSurface character_surface_;
  LayeredSurface bubble_surface_;
  NOTIFYICONDATAW tray_{};
  UINT taskbar_created_ = 0;
  bool have_frame_ = false;
  bool visible_ = false;
  bool manually_hidden_ = false;
  bool topmost_ = true;
  bool tracking_ = false;
  POINT last_move_{};
  std::vector<uint8_t> audio_;
  flutter::MethodChannel<Value> channel_;
};

}  // namespace piko
#endif
