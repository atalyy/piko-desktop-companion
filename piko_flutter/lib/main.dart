import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';

import 'app/desktop_companion.dart';
import 'core/pet.dart';
import 'persistence/save_store.dart';
import 'platform/windows/desktop.dart';
import 'ui/desktop_controls.dart';
import 'ui/in_app_pet.dart';

Future<void> main(List<String> arguments) async {
  WidgetsFlutterBinding.ensureInitialized();
  final words = (jsonDecode(
    await rootBundle.loadString('assets/tr.json'),
  ) as Map).cast<String, String>();
  if (!Platform.isWindows) {
    runApp(InAppPet(Pet(lastActive: wallTime()), words));
    return;
  }
  final desktop = WindowsDesktop();
  final isolated = arguments
      .where((value) => value.startsWith('--data-dir='))
      .firstOrNull;
  final local =
      Platform.environment['LOCALAPPDATA'] ??
      '${Platform.environment['USERPROFILE']}/AppData/Local';
  final store = SaveStore(
    Directory(
      isolated?.substring('--data-dir='.length) ?? '$local/Piko Flutter',
    ),
  );
  try {
    if (!store.lock()) {
      await desktop.quit();
      return;
    }
    final time = wallTime();
    if (isolated == null) store.importPython(Directory(local), time);
    final pet = store.load(time);
    final companion = DesktopCompanion(desktop, store, pet, words);
    runApp(DesktopControls(companion));
    await companion.start(applyStartup: isolated == null);
  } catch (exception, trace) {
    store.close();
    debugPrint('$exception\n$trace');
    await desktop.fatal(
      words[exception is FutureSave ? 'future_save' : 'load_error']!,
    );
    await desktop.quit();
  }
}
