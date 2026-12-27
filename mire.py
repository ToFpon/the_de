"""Une fenêtre à rayures à faire glisser sous le dock pour juger le vrai flou."""
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

win = Gtk.Window(title="Mire de flou")
win.set_icon_name("video-display")
win.set_decorated(False)
win.set_resizable(False)
win.set_keep_above(False)
win.connect("destroy", Gtk.main_quit)
win.connect("key-press-event", lambda w, e: w.destroy() if e.keyval == Gdk.KEY_Escape else False)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
win.add(box)
head = Gtk.EventBox()
header = Gtk.Box(spacing=10, margin=8)
text = Gtk.Label(label="   Flou  •  Glisse cette fenêtre sous le dock")
header.pack_start(text, False, False, 0)
close = Gtk.Button.new_from_icon_name("window-close-symbolic", Gtk.IconSize.BUTTON)
close.set_relief(Gtk.ReliefStyle.NONE)
close.connect("clicked", lambda b: win.destroy())
header.pack_end(close, False, False, 0)
head.add(header)
head.connect("button-press-event", lambda _, e: win.begin_move_drag(
    e.button, int(e.x_root), int(e.y_root), e.time))
box.pack_start(head, False, False, 0)


# Trois groupes alternant une bande claire et une bande colorée de 6 pixels.
ligne = b"".join((bytes((255, 242, 255))*6 + bytes(c)*6)*15 for c in
                 [(59, 31, 145), (186, 59, 156), (31, 107, 199)])
pix = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(ligne*144), GdkPixbuf.Colorspace.RGB,
                                      False, 8, 540, 144, 540*3)
box.pack_start(Gtk.Image.new_from_pixbuf(pix), False, False, 0)
monitor = win.get_display().get_monitor(0).get_geometry()
win.show_all()
win.move((monitor.width-540)//2, monitor.height-win.get_size()[1]-3)
Gtk.main()
