import 'dart:math' as math;
import 'dart:typed_data';

Uint8List chirp(int volume, int pitch) {
  const rate = 16000;
  const duration = .13;
  const count = 2080;
  final data = ByteData(44 + count * 2);
  void tag(int offset, String value) {
    for (var i = 0; i < value.length; i++) {
      data.setUint8(offset + i, value.codeUnitAt(i));
    }
  }

  void word(int offset, int value) =>
      data.setUint16(offset, value, Endian.little);
  void dword(int offset, int value) =>
      data.setUint32(offset, value, Endian.little);
  tag(0, 'RIFF');
  dword(4, 36 + count * 2);
  tag(8, 'WAVE');
  tag(12, 'fmt ');
  dword(16, 16);
  word(20, 1);
  word(22, 1);
  dword(24, rate);
  dword(28, rate * 2);
  word(32, 2);
  word(34, 16);
  tag(36, 'data');
  dword(40, count * 2);
  for (var i = 0; i < count; i++) {
    final t = i / count;
    final sample =
        5000 *
        volume /
        100 *
        math.sin(2 * math.pi * (pitch + 160 * t) * t * duration) *
        math.min(1, t * 16) *
        (1 - t) *
        (1 - t);
    data.setInt16(44 + i * 2, sample.truncate(), Endian.little);
  }
  return data.buffer.asUint8List();
}
