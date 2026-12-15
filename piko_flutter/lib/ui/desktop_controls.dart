import 'package:material_ui/material_ui.dart';

import '../app/desktop_companion.dart';
import '../core/pet.dart';

ThemeData pikoTheme() => ThemeData(
  brightness: Brightness.dark,
  scaffoldBackgroundColor: const Color(0xff281f1d),
  colorScheme: ColorScheme.fromSeed(
    seedColor: const Color(0xffffcd62),
    brightness: Brightness.dark,
    surface: const Color(0xff281f1d),
    onSurface: const Color(0xffffedd1),
  ),
);

class DesktopControls extends StatelessWidget {
  const DesktopControls(this.companion, {super.key});

  final DesktopCompanion companion;

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: pikoTheme(),
    home: ValueListenableBuilder(
      valueListenable: companion.control,
      builder: (context, section, _) => Scaffold(
        appBar: section == null
            ? null
            : AppBar(
                automaticallyImplyLeading: false,
                title: Text(
                  section == 'status'
                      ? companion.pet.name
                      : companion.tr(section),
                ),
                actions: [
                  IconButton(
                    onPressed: companion.closeControls,
                    tooltip: companion.tr('close'),
                    icon: const Icon(Icons.close),
                  ),
                ],
              ),
        body: switch (section) {
          'status' => _Status(companion),
          'wardrobe' => _Wardrobe(companion),
          'settings' => _Settings(companion),
          _ => const SizedBox.shrink(),
        },
      ),
    ),
  );
}

class _Status extends StatelessWidget {
  const _Status(this.companion);
  final DesktopCompanion companion;

  @override
  Widget build(BuildContext context) => ValueListenableBuilder(
    valueListenable: companion.status,
    builder: (context, _, _) {
      final pet = companion.pet;
      return ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(
            companion
                .tr('age_xp')
                .replaceAll('{days}', '${pet.ageSeconds ~/ 86400}')
                .replaceAll('{xp}', '${pet.xp}'),
          ),
          const SizedBox(height: 16),
          for (final need in Need.values)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 7),
              child: Row(
                children: [
                  SizedBox(width: 90, child: Text(companion.tr(need.name))),
                  Expanded(
                    child: LinearProgressIndicator(
                      semanticsLabel: companion.tr(need.name),
                      value: pet.needs[need]! / 100,
                    ),
                  ),
                  SizedBox(
                    width: 40,
                    child: Text(
                      '${pet.needs[need]!.round()}',
                      textAlign: TextAlign.end,
                    ),
                  ),
                ],
              ),
            ),
        ],
      );
    },
  );
}

class _Wardrobe extends StatelessWidget {
  const _Wardrobe(this.companion);
  final DesktopCompanion companion;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(20),
    children: [
      for (final value in ['plain', 'leaf'])
        ListTile(
          title: Text(companion.tr(value)),
          subtitle: companion.pet.inventory.contains(value)
              ? null
              : Text(companion.tr('locked_leaf')),
          trailing: value == companion.pet.outfit
              ? const Icon(Icons.check)
              : null,
          enabled: companion.pet.inventory.contains(value),
          onTap: () {
            companion.outfit(value);
            companion.closeControls();
          },
        ),
    ],
  );
}

class _Settings extends StatefulWidget {
  const _Settings(this.companion);
  final DesktopCompanion companion;

  @override
  State<_Settings> createState() => _SettingsState();
}

class _SettingsState extends State<_Settings> {
  late final _name = TextEditingController(text: widget.companion.pet.name);
  late final _draft = widget.companion.pet.settings.copy();
  bool _saving = false;

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final app = widget.companion;
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        TextField(
          controller: _name,
          maxLength: 24,
          decoration: InputDecoration(labelText: app.tr('name')),
        ),
        for (final key in defaultNumbers.keys) ...[
          Text(
            '${app.tr(key)}  ${_draft.numbers[key]}${key == 'size' ? ' px' : ' %'}',
          ),
          Slider(
            value: _draft.numbers[key]!.toDouble(),
            min: key == 'size' ? 64 : 0,
            max: key == 'size' ? 180 : 100,
            divisions: key == 'size' ? 116 : 100,
            onChanged: _saving
                ? null
                : (value) =>
                      setState(() => _draft.numbers[key] = value.round()),
          ),
        ],
        for (final key in defaultSwitches.keys)
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(app.tr(key)),
            value: _draft.switches[key]!,
            onChanged: _saving
                ? null
                : (value) => setState(() => _draft.switches[key] = value),
          ),
        ValueListenableBuilder(
          valueListenable: app.error,
          builder: (context, value, _) => value == null
              ? const SizedBox.shrink()
              : Padding(padding: const EdgeInsets.all(8), child: Text(value)),
        ),
        Align(
          alignment: Alignment.centerRight,
          child: FilledButton(
            onPressed: _saving
                ? null
                : () async {
                    setState(() => _saving = true);
                    try {
                      if (await app.settings(_name.text, _draft))
                        await app.closeControls();
                    } finally {
                      if (mounted) setState(() => _saving = false);
                    }
                  },
            child: Text(app.tr('apply')),
          ),
        ),
      ],
    );
  }
}
