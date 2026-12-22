from unittest.mock import patch

import astra as a
import settings as hw

w = a.Center()
w.show_all()
w.tabs[1].clicked()
assert w.stack.get_visible_child_name() == "settings"
assert w.old == hw.snapshot()
assert w.applybtn.get_sensitive()
w.power[0].set_value(111)
w.power[1].set_value(261)
assert [p.get_value() for p in w.power] == [110, 260]
w.power[0].set_value(99)
with (
    patch.object(a.Gtk.MessageDialog, "run", return_value=a.Gtk.ResponseType.CANCEL),
    patch.object(w, "commit") as job,
):
    w.applybtn.clicked()
    job.assert_not_called()
w.populate(hw.DEFAULTS)
w.tabs[0].clicked()
assert w.stack.get_visible_child_name() == "view"
print("tabs, sensor snapshot, OEM bounds, canceled confirmation and staged defaults passed")
for _ in range(3):
    w.tick()
assert 0 <= w.t.cpu.use <= 100 and 0 < w.t.cpu.temp < w.t.cpu.crit and w.t.cpu.id == "000406F1"
print(w.t.cpu.name, w.t.cpu.temp, w.t.cpu.crit, w.t.cpu.id)

with patch.object(w.infer, "request") as request:
    w.tabs[2].clicked()
    assert w.stack.get_visible_child_name() == "inference"
    w.infer.update(dict(phase="Generating", stop=True), None, False)
    request.reset_mock()
    with patch.object(a.Gtk.MessageDialog, "run", return_value=a.Gtk.ResponseType.CANCEL):
        w.infer.stop.clicked()
    request.assert_not_called()
    for action in ["stop", "start"]:
        with (
            patch.object(a.Gtk.MessageDialog, "run", return_value=a.Gtk.ResponseType.OK),
            patch.object(a.GLib, "timeout_add", side_effect=lambda ms, fn: fn()),
        ):
            getattr(w.infer, action).clicked()
        request.assert_called_once_with(action)
        request.reset_mock()
        w.infer.update(dict(phase="Inactive", start=True), action, False)
print("Inference navigation, cancellation and service commands passed")
