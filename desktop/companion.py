from datetime import datetime
from math import hypot
from time import monotonic, time

from PySide6.QtCore import QObject, QPoint, Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMessageBox

from core.behavior import HIGH_FALL_HEIGHT, Behavior
from core.state_machine import State
from desktop.audio import Audio
from desktop.fullscreen_detector import FullscreenDetector
from desktop.overlay import HEADROOM, Overlay
from desktop.screen_manager import ScreenManager, clamp
from desktop.startup import apply_startup
from desktop.tray import create_tray
from locales import tr
from rendering.animator import Animator
from rendering.effects import Bubble
from ui.interaction_menu import choose_outfit, interaction_menu
from ui.settings import edit_settings
from ui.status_panel import show_status


class Companion(QObject):
    def __init__(self, app, store, pet):
        super().__init__(app)
        self.app, self.store, self.pet = app, store, pet
        now = monotonic()
        self.behavior = Behavior(pet, now)
        self.fsm = self.behavior.fsm
        self.audio = Audio()
        self.screens = ScreenManager(app)
        self.detector = FullscreenDetector()
        self.overlay = Overlay(pet, self.fsm, Animator(now))
        self.bubble = Bubble()
        self.manual_hidden = False
        self.fullscreen = False
        self.dialog_open = False
        self.last_motion = now
        self.last_needs = time()
        self.last_spoken = {}
        self.next_speech = now + 70
        self.vertical_speed = 0.0
        self.release_y = 0
        if pet.position:
            self.overlay.move(QPoint(*pet.position))
            self.snap_to_screen()
        else:
            self.overlay.move(self.screens.default_position(self.overlay.size()))
        self.fx = float(self.overlay.x())
        self.fy = float(self.overlay.y())

        self.menu = interaction_menu(self.overlay, self.care, self.status, self.wardrobe,
                                     self.settings, app.quit)
        self.tray, self.visibility = create_tray(self.overlay, self.toggle, self.status,
                                                 self.wardrobe, self.settings, app.quit)
        self.overlay.loved.connect(lambda: self.care("love"))
        self.overlay.status_requested.connect(self.status)
        self.overlay.menu_requested.connect(self.menu.popup)
        self.overlay.drag_started.connect(self.drag_start)
        self.overlay.drag_moved.connect(self.drag_move)
        self.overlay.drag_finished.connect(self.drag_end)
        self.screens.changed.connect(self.snap_to_screen)

        self.frame = QTimer(self)
        self.frame.timeout.connect(self.tick)
        self.health = self.timer(1000, self.housekeeping)
        self.saving = self.timer(60_000, self.save)
        self.flush = QTimer(self, singleShot=True)
        self.flush.timeout.connect(self.save)
        self.bubble_timeout = QTimer(self, singleShot=True)
        self.bubble_timeout.timeout.connect(self.bubble.hide)
        self.refresh_visibility()
        self.housekeeping()
        QTimer.singleShot(1600, self.greet)
        app.aboutToQuit.connect(self.close)

    def timer(self, interval, handler):
        timer = QTimer(self)
        timer.setTimerType(Qt.TimerType.CoarseTimer)
        timer.timeout.connect(handler)
        timer.start(interval)
        return timer

    def snap_to_screen(self):
        work = self.screens.work_at(self.overlay.geometry().center())
        current = self.overlay.pos()
        if self.fsm.state not in {State.DRAGGED, State.FALLING}:
            current.setY(work.bottom())
        self.overlay.move(clamp(current, work, self.overlay.size()))
        self.fx, self.fy = float(self.overlay.x()), float(self.overlay.y())

    def drag_start(self):
        self.fsm.enter(State.DRAGGED, monotonic())
        self.bubble.hide()
        self.frame.start(25)

    def drag_move(self, position, cursor):
        work = self.screens.work_at(cursor)
        self.overlay.move(clamp(position, work, self.overlay.size()))

    def drag_end(self):
        self.fx, self.fy = float(self.overlay.x()), float(self.overlay.y())
        self.release_y = self.overlay.y()
        self.vertical_speed = 0
        self.overlay.fall_pitch = 0
        self.fsm.enter(State.FALLING, monotonic())
        if self.overlay.isVisible():
            self.frame.start(25)
        self.flush.start(5000)

    def tick(self):
        now = monotonic()
        elapsed = min(.25, now - self.last_motion)
        self.last_motion = now
        overlay = self.overlay
        center = overlay.geometry().center() + QPoint(0, round(4 * overlay.scale))
        cursor = QCursor.pos() - center
        nearby = hypot(cursor.x(), cursor.y()) < 145 * overlay.scale
        self.behavior.tick(now, cursor_near=nearby and not self.menu.isVisible())
        state = self.fsm.state
        work = self.screens.work_at(center)
        size = overlay.size()
        if self.behavior.speed:
            direction = self.behavior.direction
            self.fx += direction * self.behavior.speed * elapsed * overlay.scale
            end = max(work.left(), work.right() - size.width() + 1)
            if (direction < 0 and self.fx <= work.left()) or (direction > 0 and self.fx >= end):
                self.behavior.direction *= -1
                self.fx = max(work.left(), min(end, self.fx))
            overlay.move(round(self.fx), work.bottom() - size.height() + 1)
        elif state is State.FALLING:
            self.vertical_speed = min(1400, self.vertical_speed + 1500 * elapsed)
            self.fy += self.vertical_speed * elapsed
            floor = work.bottom() - size.height() + 1
            drop_height = (floor - self.release_y) / overlay.scale
            remaining = max(0, floor - self.fy) / overlay.scale
            overlay.fall_pitch = max(0, 1 - remaining / 110) if drop_height >= HIGH_FALL_HEIGHT else 0
            if self.fy >= floor:
                self.fy = floor
                self.behavior.land(now, drop_height)
            overlay.move(clamp(QPoint(overlay.x(), round(self.fy)), work, size))
        overlay.facing = self.behavior.direction
        if nearby and not self.pet.settings.quiet:
            overlay.gaze = (max(-4.3, min(4.3, cursor.x() / 21)),
                            max(-3.3, min(3.3, cursor.y() / 29)))
        else:
            overlay.gaze = (2.8 * overlay.facing, 0) if self.behavior.speed else (0, 0)
        if self.bubble.isVisible() and (self.behavior.speed or state is State.FALLING):
            self.bubble.follow(overlay, work)
        overlay.update()
        animate = state in {State.WALKING, State.RUNNING, State.DRAGGED, State.FALLING,
                            State.LANDING, State.FAINTED, State.HAPPY, State.PLAYING, State.EATING,
                            State.YAWNING}
        blinking = -.18 <= now - overlay.animator.next_blink <= .25
        interval = 25 if animate or blinking else 84 if nearby else 150
        if state is State.CRYING:
            interval = 50
        if self.frame.interval() != interval:
            self.frame.setInterval(interval)

    def housekeeping(self):
        now = time()
        elapsed = max(0, now - self.last_needs)
        self.last_needs = now
        if not self.overlay.isVisible() and self.fsm.expired(monotonic()):
            self.behavior.tick(monotonic(), cursor_near=False)
        self.pet.age_seconds += elapsed
        self.pet.needs.advance(elapsed, sleeping=self.fsm.state is State.SLEEPING and elapsed < 5,
                               offline=elapsed > 60)
        fullscreen = self.pet.settings.hide_fullscreen and self.detector.active_on(int(self.overlay.winId()))
        if fullscreen != self.fullscreen:
            self.fullscreen = fullscreen
            self.refresh_visibility()
        if self.overlay.isVisible() and monotonic() >= self.next_speech:
            needs = self.pet.needs
            if needs.satiety < 40:
                line = "hungry"
            elif self.fsm.state is State.YAWNING or needs.energy < 35:
                line = "tired"
            elif self.fsm.state is State.CURIOUS:
                line = "curious_chat"
            else:
                line = "idle_chat"
            self.speak(line)
            self.next_speech = monotonic() + 90 + (100 - self.pet.settings.speech) * 3

    def greet(self):
        self.speak("morning" if 5 <= datetime.now().hour < 11 else "greeting")

    def speak(self, key):
        now = monotonic()
        if (self.pet.settings.quiet or not self.pet.settings.speech or not self.overlay.isVisible()
                or self.fsm.state in {State.DRAGGED, State.SLEEPING, State.FAINTED, State.CRYING}
                or self.bubble.isVisible() or now - self.last_spoken.get(key, -1000) < 300):
            return
        self.last_spoken[key] = now
        work = self.screens.work_at(self.overlay.geometry().center())
        self.bubble.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self.pet.settings.topmost)
        self.bubble.speak(tr(key), self.overlay, work)
        self.bubble_timeout.start(2800)

    def care(self, action):
        if not self.behavior.interact(action, monotonic()):
            return
        if action == "love":
            self.speak("happy_chat")
        elif action == "sleep":
            self.speak("tired")
        if not self.pet.settings.quiet:
            self.audio.play(self.pet.settings.volume, pitch=440 if action == "sleep" else 640)
        self.flush.start(3000)
        if self.overlay.isVisible():
            self.frame.start(25)

    def toggle(self):
        self.manual_hidden = not self.manual_hidden
        self.refresh_visibility()

    def refresh_visibility(self):
        self.visibility.setText(tr("show" if self.manual_hidden else "hide"))
        if self.manual_hidden or self.fullscreen:
            self.frame.stop()
            self.bubble.hide()
            self.overlay.hide()
            if self.fsm.state is State.FALLING:
                self.behavior.rest(monotonic())
                self.snap_to_screen()
        else:
            self.last_motion = monotonic()
            self.overlay.show()
            self.frame.start(150)

    def open_dialog(self, handler):
        if not self.dialog_open:
            self.dialog_open = True
            try:
                return handler(self.overlay, self.pet)
            finally:
                self.dialog_open = False
        return None

    def status(self):
        self.open_dialog(show_status)

    def wardrobe(self):
        outfit = self.open_dialog(choose_outfit)
        if outfit and outfit != self.pet.outfit:
            self.pet.outfit = outfit
            self.overlay.update()
            self.flush.start(3000)

    def settings(self):
        result = self.open_dialog(edit_settings)
        if result is None:
            return
        name, settings = result
        old = self.pet.settings
        if settings.startup != old.startup:
            try:
                apply_startup(settings.startup)
            except OSError:
                settings.startup = old.startup
                QMessageBox.warning(self.overlay, tr("app"), tr("startup_error"))
        self.pet.name, self.pet.settings = name, settings
        if settings.quiet or not settings.speech or settings.topmost != old.topmost:
            self.bubble.hide()
        self.overlay.configure()
        if settings.size != old.size:
            self.snap_to_screen()
        self.housekeeping()
        self.refresh_visibility()
        self.save()

    def save(self):
        position = self.overlay.pos()
        self.pet.position = position.x(), position.y()
        self.pet.last_active = self.last_needs
        try:
            self.store.save(self.pet)
        except (OSError, ValueError) as error:
            print(f"{tr('save_error')} {error}", flush=True)

    def close(self):
        self.frame.stop()
        self.health.stop()
        self.saving.stop()
        self.flush.stop()
        self.bubble_timeout.stop()
        self.housekeeping()
        self.frame.stop()
        self.save()
        self.tray.hide()
        self.bubble.hide()
        self.overlay.hide()
        self.audio.close()
