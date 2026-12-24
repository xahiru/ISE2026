"""The building blocks of the app: text, buttons, panels, input fields and choices.

Kivy's own widgets look grey and square. These small classes give them the same
mustard, ketchup and pickle colours as the QuickBite website.
"""
import os

from kivy.core.text import LabelBase
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior, ToggleButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex as rgb

MUSTARD, KETCHUP, KETCHUP_DARK = rgb("#f2b705"), rgb("#c8231b"), rgb("#9e1912")
PICKLE, PICKLE_PALE = rgb("#2f6f34"), rgb("#dcebd9")
INK, INK_SOFT = rgb("#2b1a10"), rgb("#6b5545")
PAPER, COUNTER, LINE = rgb("#ffffff"), rgb("#f6f3ee"), rgb("#e4ddd3")
WECHAT, ALIPAY = rgb("#0b7a0b"), rgb("#1677ff")

# On Windows use Microsoft YaHei, because it can also show Chinese names and addresses.
FONT = "Roboto"
if os.path.exists("C:/Windows/Fonts/msyh.ttc"):
    LabelBase.register("QuickBite", "C:/Windows/Fonts/msyh.ttc", fn_bold="C:/Windows/Fonts/msyhbd.ttc")
    FONT = "QuickBite"


def icon_path(name):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", name + ".png")


def yuan(fen):
    """Prices arrive in fen as whole numbers, e.g. 2150 -> '¥21.50'."""
    return f"¥{fen / 100:.2f}"


def paint(widget, colour, radius=0, border=None):
    """Draw a coloured, rounded background behind a widget. Returns a function that changes the colour."""
    with widget.canvas.before:
        fill = Color(*colour)
        shape = RoundedRectangle(radius=[dp(radius)])
        if border:
            edge = Color(*border)
            outline = Line(width=dp(1))

    def follow(*_):
        shape.pos, shape.size = widget.pos, widget.size
        if border:
            outline.rounded_rectangle = (*widget.pos, *widget.size, dp(radius))
    widget.bind(pos=follow, size=follow)

    def recolour(new_colour, new_border=None):
        fill.rgba = new_colour
        if border and new_border:
            edge.rgba = new_border
    return recolour


class Text(Label):
    """A label that wraps its text and grows as tall as it needs to be."""

    def __init__(self, text="", size=15, colour=INK, align="left", **kwargs):
        super().__init__(text=text, font_name=FONT, font_size=sp(size), color=colour, halign=align,
                         valign="middle", size_hint_y=None, **kwargs)
        self.bind(width=lambda *_: setattr(self, "text_size", (self.width, None)),
                  texture_size=lambda *_: setattr(self, "height", self.texture_size[1]))


class Stack(BoxLayout):
    """Puts widgets under each other and is exactly as tall as its content."""

    def __init__(self, gap=10, pad=0, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(gap), padding=dp(pad), size_hint_y=None, height=0,
                         **kwargs)
        self.bind(minimum_height=self.setter("height"))


class Panel(Stack):
    """A white card with a thin border."""

    def __init__(self, gap=8, pad=14, **kwargs):
        super().__init__(gap=gap, pad=pad, **kwargs)
        paint(self, PAPER, radius=14, border=LINE)


class Row(BoxLayout):
    """Puts widgets next to each other."""

    def __init__(self, height=40, gap=10, **kwargs):
        super().__init__(spacing=dp(gap), size_hint_y=None, height=dp(height), **kwargs)


class AppButton(ButtonBehavior, Label):
    """A rounded button. Use ghost=True for the less important choice."""

    def __init__(self, text, on_tap, colour=KETCHUP, ghost=False, height=48, size=16, **kwargs):
        super().__init__(text=text, bold=True, font_name=FONT, font_size=sp(size), size_hint_y=None,
                         height=dp(height), color=KETCHUP_DARK if ghost else PAPER, **kwargs)
        normal = PAPER if ghost else colour
        pressed = [part * 0.85 for part in normal[:3]] + [1]
        recolour = paint(self, normal, radius=10, border=KETCHUP_DARK if ghost else colour)
        self.bind(state=lambda _button, state: recolour(pressed if state == "down" else normal),
                  on_release=lambda _button: on_tap())


class Tappable(ButtonBehavior, BoxLayout):
    """A whole card that can be tapped, such as a menu item."""

    def __init__(self, on_tap, **kwargs):
        super().__init__(**kwargs)
        self.bind(on_release=lambda _card: on_tap())


class Field(Stack):
    """A label with a text box under it."""

    def __init__(self, title, value="", hint="", numbers=False, secret=False, **kwargs):
        super().__init__(gap=4, **kwargs)
        self.title = title
        self.add_widget(Text(title, size=13, bold=True))
        self.box = TextInput(text=value, hint_text=hint, multiline=False, font_name=FONT, font_size=sp(16),
                             size_hint_y=None, height=dp(44), padding=(dp(10), dp(10)), password=secret,
                             input_type="number" if numbers else "text", background_normal="", background_active="",
                             background_color=COUNTER, foreground_color=INK, cursor_color=KETCHUP, write_tab=False)
        self.add_widget(self.box)

    @property
    def value(self):
        return self.box.text.strip()


class Choice(ToggleButtonBehavior, BoxLayout):
    """One answer in a list. Choices with the same group name act like radio buttons."""

    def __init__(self, title, note="", price="", icon=None, group=None, chosen=False, on_change=None, **kwargs):
        super().__init__(spacing=dp(12), padding=(dp(12), dp(6)), size_hint_y=None, group=group,
                         height=dp(66 if note else 46), allow_no_selection=group is None, **kwargs)
        self.title = title
        self.recolour = paint(self, PAPER, radius=10, border=LINE)
        self.mark = Label(size_hint_x=None, width=dp(22))
        self.add_widget(self.mark)
        if icon:
            self.add_widget(Image(source=icon_path(icon), size_hint_x=None, width=dp(40)))
        words = BoxLayout(orientation="vertical", padding=(0, dp(4)))
        words.add_widget(one_line(title, 15, INK, bold=bool(note)))
        if note:
            words.add_widget(one_line(note, 12, INK_SOFT))
        self.add_widget(words)
        if price:
            self.add_widget(Label(text=price, font_name=FONT, font_size=sp(14), color=INK,
                                  size_hint_x=None, width=dp(64)))
        self.mark.bind(pos=self.show_state, size=self.show_state)
        self.bind(state=self.show_state)
        self.state = "down" if chosen else "normal"
        if on_change:
            self.bind(state=lambda *_: on_change())

    @property
    def chosen(self):
        return self.state == "down"

    def show_state(self, *_):
        """Colour the row and draw its mark: round for "choose one", square for "choose any"."""
        self.recolour(rgb("#fff1ee") if self.chosen else PAPER, KETCHUP if self.chosen else LINE)
        size, dot = dp(20), dp(10)
        x, y = self.mark.center_x - size / 2, self.mark.center_y - size / 2
        self.mark.canvas.after.clear()
        with self.mark.canvas.after:
            Color(*(KETCHUP if self.chosen else INK_SOFT))
            if self.group:
                Line(circle=(self.mark.center_x, self.mark.center_y, size / 2), width=dp(1.3))
                if self.chosen:
                    Ellipse(pos=(x + dot / 2, y + dot / 2), size=(dot, dot))
            else:
                Line(rounded_rectangle=(x, y, size, size, dp(4)), width=dp(1.3))
                if self.chosen:
                    RoundedRectangle(pos=(x + dot / 2, y + dot / 2), size=(dot, dot), radius=[dp(2)])


class Stepper(Row):
    """Minus and plus buttons around a number."""

    def __init__(self, value, highest, on_change, **kwargs):
        super().__init__(height=38, gap=6, size_hint_x=None, width=dp(126), **kwargs)
        self.value, self.highest, self.on_change = value, highest, on_change
        self.number = Label(text=str(value), font_name=FONT, font_size=sp(17), bold=True, color=INK)
        self.add_widget(AppButton("-", lambda: self.move(-1), ghost=True, height=38, size=20))
        self.add_widget(self.number)
        self.add_widget(AppButton("+", lambda: self.move(1), ghost=True, height=38, size=20))

    def move(self, step):
        new = self.value + step
        if 1 <= new <= self.highest:
            self.value = new
            self.number.text = str(new)
            self.on_change(new)


def one_line(text, size, colour, bold=False, align="left", **kwargs):
    """A label that stays on one line and ends with ... when the text is too long."""
    label = Label(text=text, font_name=FONT, font_size=sp(size), color=colour, bold=bold, halign=align,
                  valign="middle", shorten=True, shorten_from="right", **kwargs)
    label.bind(size=lambda _label, size: setattr(label, "text_size", size))
    return label


def price_row(name, amount, bold=False):
    """One line of a bill: the name on the left and the amount on the right."""
    row = Row(height=32 if bold else 26)
    size = 18 if bold else 14
    row.add_widget(one_line(name, size, INK, bold, size_hint_x=0.7))
    row.add_widget(one_line(amount, size, INK, bold, align="right", size_hint_x=0.3))
    return row
