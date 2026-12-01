"""Integration tests: real GTK 3 widgets and disposable native MDSplus trees.

Run with a display (or xvfb-run on Linux) and MDSplus native libraries loaded:
    python -m pytest testing/gtk3 -v
"""
from pathlib import Path
import hashlib
import sys
import threading
import xml.etree.ElementTree as ET

import pytest
from MDSplus import Tree, Data, Action, TreeNOWRITEMODEL
from MDSplus.widgets import (
    GladeCompatibilityError, convert_glade, load_device_setup, MDSplusDigChansWidget, MDSplusNidOptionWidget, MDSplusXdBox,
)
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

ROOT = Path(__file__).resolve().parents[2]
DEVICE_DIR = ROOT / 'pydevices' / 'MitDevices'
FORM = DEVICE_DIR / 'ACQ196.glade'
sys.path.insert(0, str(DEVICE_DIR))
from acq196 import ACQ196


@pytest.fixture(autouse=True)
def gtk_errors():
    """GI callback exceptions must fail tests, not disappear into stderr."""
    exceptions = []
    messages = []
    def gtk_log(domain, level, message, data):
        messages.append(message)
    handler = GLib.log_set_handler('Gtk', GLib.LogLevelFlags.LEVEL_CRITICAL, gtk_log, None)
    original = sys.excepthook
    sys.excepthook = lambda *exc: exceptions.append(exc)
    yield
    for window in Gtk.Window.list_toplevels():
        window.destroy()
    while Gtk.events_pending():
        Gtk.main_iteration_do(False)
    sys.excepthook = original
    GLib.log_remove_handler('Gtk', handler)
    assert not exceptions, exceptions
    assert not messages, messages


@pytest.fixture
def device(tmp_path, monkeypatch):
    monkeypatch.setenv('gtk3test_path', str(tmp_path))
    with Tree('gtk3test', -1, 'new') as tree:
        device = ACQ196.Add(tree.top, 'ACQ')
        tree.write()
        yield device


@pytest.fixture
def setup(device):
    window = load_device_setup(FORM, device, 'acq196')
    yield window
    window.destroy()


def test_unchanged_form_bindings_and_channels(device, setup):
    original = FORM.read_bytes()
    assert hashlib.sha256(original).hexdigest() == '68e5c0556678161f4ec473df2350620d85f2fc003e222a7ec965ae64a996ae55'
    builder = setup.setup_builder
    xml = ET.fromstring(original)
    count = 0
    for element in xml.iter('widget'):
        if element.get('class', '').startswith('MDSplus') and element.get('id', '').startswith(':'):
            widget = builder.get_object(element.get('id'))
            assert widget.node.nid_number == device.getNode(element.get('id')).nid_number
            count += 1
    assert count == 34
    channels = builder.get_object(':input_01')
    assert isinstance(channels, MDSplusDigChansWidget)
    assert len(channels.channels) == 96
    for index, channel in enumerate(channels.channels, 1):
        for key, suffix in [('dataNode', ''), ('startIdxNode', ':STARTIDX'),
                            ('endIdxNode', ':ENDIDX'), ('incNode', ':INC')]:
            assert channel[key].nid_number == device.getNode(':INPUT_%02d%s' % (index, suffix)).nid_number
    assert FORM.read_bytes() == original


def test_expression_apply_reset_and_empty(device, setup):
    field = setup.setup_builder.get_object(':clock_freq')
    field.set_text('12345')
    field.apply()
    assert int(device.clock_freq.data()) == 12345
    field.set_text('999')
    field.reset()
    assert field.get_text() == '12345'
    field.set_text('')
    field.apply()
    assert field.record is None
    expr = setup.setup_builder.get_object(':comment')
    expr.set_text('"Unicode: αβ"')
    expr.apply()
    assert 'αβ' in str(device.comment.data())


def test_options_references_undefined_and_computed(device, setup):
    choice = setup.setup_builder.get_object(':clock_out')
    assert isinstance(choice, MDSplusNidOptionWidget)
    assert choice.values[0] == ''
    choice.set_active(1)
    choice.apply()
    assert device.clock_out.record.nid_number == device.di0.nid_number
    choice.set_active(0)
    choice.apply()
    assert choice.record is None
    device.clock_out.record = Data.compile('42')
    choice.reset()
    assert choice.get_active_text() == 'Computed'
    choice.initXdbox()
    choice.xdbox.expr.set_text('43')
    choice.apply()
    assert int(device.clock_out.data()) == 43


def test_channel_roundtrip(device, setup):
    channels = setup.setup_builder.get_object(':input_01')
    for index in (0, 95):
        row = channels.channels[index]
        row['startIdx'].set_text('-100')
        row['endIdx'].set_text('200')
        row['inc'].set_text('2')
        row['on'].set_active(False)
    channels.apply()
    for index in (1, 96):
        node = device.getNode(':INPUT_%02d' % index)
        assert not node.on
        assert int(node.getNode(':STARTIDX').data()) == -100
        assert int(node.getNode(':ENDIDX').data()) == 200
        assert int(node.getNode(':INC').data()) == 2
    channels.reset()
    assert channels.channels[95]['startIdx'].get_text() == '-100'


def test_action_editors_roundtrip(device, setup):
    for part in (':init_action', ':store_action'):
        field = setup.setup_builder.get_object(part)
        before = field.node.record.decompile()
        field.popupXd(field.button)
        assert isinstance(field.xdbox.value, Action)
        assert field.xdbox.value.decompile() == before
        field.apply()
        assert field.node.record.decompile() == before


def test_multiple_windows_and_lifecycle(device, setup):
    other = ACQ196.Add(device.tree.top, 'OTHER')
    second = load_device_setup(FORM, other, 'acq196')
    field = second.setup_builder.get_object(':clock_freq')
    field.set_text('555')
    field.apply()
    assert int(other.clock_freq.data()) == 555
    assert int(device.clock_freq.data()) != 555
    second.destroy()
    assert setup.setup_builder.get_object(':clock_freq').node.nid_number == device.clock_freq.nid_number


def test_invalid_expression_and_failed_write_keep_ok_open(device, setup, monkeypatch):
    buttons = setup.setup_builder.get_object('hbuttonbox1')
    field = setup.setup_builder.get_object(':clock_freq')
    closed = []
    monkeypatch.setattr(buttons, 'closeTop', lambda: closed.append(True))
    field.set_text(')invalid(')
    buttons.ok_pressed(None)
    assert not closed
    field.set_text('123')
    device.clock_freq.no_write_model = True
    buttons.ok_pressed(None)
    assert not closed
    assert int(device.clock_freq.data()) != 123


def test_thread_ownership(device):
    errors = []
    def worker():
        try:
            load_device_setup(FORM, device)
        except RuntimeError as exc:
            errors.append(str(exc))
    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert errors and 'main thread' in errors[0]


def test_converter_rejects_bad_input():
    for xml in ('<wrong/>', '<glade-interface><unsupported/></glade-interface>', '<broken'):
        with pytest.raises(GladeCompatibilityError):
            convert_glade(xml)


def test_plain_builder_input():
    xml = '<interface><object class="GtkWindow" id="window"/></interface>'
    assert convert_glade(xml) == xml


def test_main_loop_entry_and_shutdown(device):
    # GTK's process-global main loop is tested in a fresh application process.
    import os
    import subprocess
    code = """
from MDSplus import Tree
from acq196 import ACQ196
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
with Tree('gtk3test', -1) as tree:
    device = ACQ196(tree.getNode('ACQ'))
    device.dw_setup()
    def close_windows():
        for window in Gtk.Window.list_toplevels():
            window.destroy()
        return GLib.SOURCE_REMOVE
    GLib.idle_add(close_windows)
    device.waitForSetups()
"""
    env = dict(os.environ, G_DEBUG='fatal-criticals')
    result = subprocess.run([sys.executable, '-c', code], env=env,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert 'Gtk-CRITICAL' not in result.stderr


@pytest.mark.parametrize('form', sorted(DEVICE_DIR.glob('*.glade')), ids=lambda p: p.name)
def test_all_shipped_glade_files_construct_unchanged(form):
    before = form.read_bytes()
    builder = Gtk.Builder()
    builder.add_from_string(convert_glade(before.decode('utf-8')))
    assert form.read_bytes() == before
    for obj in builder.get_objects():
        if isinstance(obj, Gtk.Window):
            obj.destroy()


@pytest.mark.parametrize('expression', [
    '*', '1 + 2', 'BUILD_RANGE(*, *, 2)', 'BUILD_WINDOW(-10, 100, 0.)',
    'BUILD_METHOD(*, "INIT", 1, 4, *, 6)',
    'BUILD_ROUTINE(*, "image", "routine", 4, *, 6)',
    'BUILD_DISPATCH(2, "SERVER", "INIT", 50, "done")',
    'BUILD_DISPATCH(1, "SERVER", "INIT", 50, "done")',
    'BUILD_METHOD(*, "INIT", 1, 1, 2, 3, 4, 5, 6, 7, 8, 9)',
    'BUILD_ACTION(BUILD_DISPATCH(2,"S","INIT",1,*),BUILD_METHOD(*,"INIT",1),"errors","done",42)',
])
def test_value_only_popup_roundtrips(expression):
    value = None if expression == '*' else Data.compile(expression)
    popup = MDSplusXdBox(value=value)
    result = popup.value
    if value is None:
        assert result is None
    else:
        assert value.compare(result)
    popup.destroy()


def test_channel_write_failure_is_propagated(device, setup):
    widget = setup.setup_builder.get_object(':input_01')
    node = device.getNode(':INPUT_96:INC')
    node.no_write_model = True
    widget.channels[95]['inc'].set_text('7')
    with pytest.raises(TreeNOWRITEMODEL):
        widget.apply()


def test_action_write_failure_is_propagated(device, setup):
    field = setup.setup_builder.get_object(':init_action')
    field.popupXd(field.button)
    field.xdbox.action.dispatch.dispatch.sequence.set_text('77')
    field.node.no_write_model = True
    with pytest.raises(TreeNOWRITEMODEL):
        field.apply()


def test_gobject_properties():
    widget = MDSplusDigChansWidget()
    for name, value in [('numChannels', 96), ('nodesPerChannel', 4), ('incNidOffset', 3), ('putOnApply', False)]:
        widget.set_property(name, value)
        assert widget.get_property(name) == value
        assert getattr(widget, name) == value
    widget.destroy()


def test_computed_selection_opens_reusable_editor(setup):
    choice = setup.setup_builder.get_object(':clock_out')
    choice.set_active(1)
    choice.set_active(len(choice.values))
    assert choice.xdbox.get_visible()
    choice.xdbox.hide_on_delete()
    choice.set_active(1)
    choice.set_active(len(choice.values))
    assert choice.xdbox.get_visible()


def test_optional_channel_vin(device):
    from acq216_ftp import ACQ216_FTP
    second = ACQ216_FTP.Add(device.tree.top, 'ACQ216')
    window = load_device_setup(DEVICE_DIR / 'ACQ216_FTP.glade', second, 'acq216_ftp')
    widget = window.setup_builder.get_object(':input_01')
    assert len(widget.channels) == 16
    widget.channels[15]['vin'].set_text('5')
    widget.apply()
    assert int(second.getNode(':INPUT_16:VIN').data()) == 5
    window.destroy()


def test_declared_callbacks_require_explicit_handlers(device, tmp_path):
    form = tmp_path / 'signals.glade'
    form.write_text('''<glade-interface><widget class="GtkWindow" id="window"><child>
        <widget class="GtkButton" id="button"><signal name="clicked" handler="clicked"/>
        </widget></child></widget></glade-interface>''')
    with pytest.raises(GladeCompatibilityError, match='handlers'):
        load_device_setup(form, device)
    clicks = []
    window = load_device_setup(form, device, handlers={'clicked': lambda button: clicks.append(True)})
    window.setup_builder.get_object('button').clicked()
    assert clicks == [True]
    window.destroy()


def test_duplicate_binding_ids_are_rejected():
    xml = '''<glade-interface><widget class="GtkWindow" id="w"><child>
        <widget class="MDSplusExprFieldWidget" id=":comment"/></child><child>
        <widget class="MDSplusExprFieldWidget" id=":comment"/></child></widget></glade-interface>'''
    with pytest.raises(GladeCompatibilityError, match='duplicate'):
        convert_glade(xml)


def test_loading_and_cancel_do_not_write(device, setup):
    assert int(device.clock_freq.data()) == 1000000
    setup.setup_builder.get_object(':clock_freq').set_text('98765')
    setup.setup_builder.get_object('hbuttonbox1').cancel_pressed(None)
    assert int(device.clock_freq.data()) == 1000000


def test_two_open_trees_compile_references_in_their_own_context(device, setup, tmp_path, monkeypatch):
    other_path = tmp_path / 'other'
    other_path.mkdir()
    monkeypatch.setenv('gtk3other_path', str(other_path))
    with Tree('gtk3other', -1, 'new') as tree:
        other = ACQ196.Add(tree.top, 'ACQ')
        second = load_device_setup(FORM, other, 'acq196')
        for window, owner in [(setup, device), (second, other)]:
            choice = window.setup_builder.get_object(':clock_out')
            choice.set_active(1)
            choice.apply()
            assert owner.clock_out.record.tree == owner.tree
            assert owner.clock_out.record.nid_number == owner.di0.nid_number
        second.destroy()


def test_action_apply_then_reset_does_not_restore_stale_record(device, setup):
    field = setup.setup_builder.get_object(':init_action')
    field.popupXd(field.button)
    field.xdbox.action.dispatch.dispatch.sequence.set_text('77')
    field.xdbox.do_ok(None)
    field.apply()
    assert int(device.init_action.record.dispatch.when) == 77
    field.reset()
    field.apply()
    assert int(device.init_action.record.dispatch.when) == 77


def test_popup_cancel_restores_staged_action(device, setup):
    field = setup.setup_builder.get_object(':init_action')
    field.popupXd(field.button)
    before = field.xdbox.value.decompile()
    field.xdbox.action.dispatch.dispatch.sequence.set_text('77')
    field.xdbox.on.set_active(False)
    field.xdbox.do_cancel(None)
    field.apply()
    assert device.init_action.record.decompile() == before
    assert device.init_action.on


def test_exported_widgets_construct_and_expose_properties():
    import MDSplus.widgets as widgets
    for name in widgets.__all__:
        cls = getattr(widgets, name)
        if isinstance(cls, type) and issubclass(cls, Gtk.Widget):
            widget = cls()
            if hasattr(widget, 'putOnApply') and name != 'MDSplusPathWidget':
                widget.set_property('putOnApply', False)
                assert not widget.get_property('putOnApply')
            widget.destroy()


def test_embedded_host_loop_is_not_quit_when_setup_closes(device):
    import os
    import subprocess
    code = """
from MDSplus import Tree
from acq196 import ACQ196
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
continued = []
with Tree('gtk3test', -1) as tree:
    device = ACQ196(tree.getNode('ACQ'))
    device.dw_setup()
    def host_continues():
        continued.append(True)
        Gtk.main_quit()
        return GLib.SOURCE_REMOVE
    def close_setup():
        for window in Gtk.Window.list_toplevels():
            window.destroy()
        GLib.idle_add(host_continues)
        return GLib.SOURCE_REMOVE
    GLib.idle_add(close_setup)
    Gtk.main()
assert continued
"""
    result = subprocess.run([sys.executable, '-c', code],
                            env=dict(os.environ, G_DEBUG='fatal-criticals'),
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_channel_defaults_do_not_overlap_the_next_channel():
    widget = MDSplusDigChansWidget()
    assert widget.numChannels == widget.get_property('numChannels') == 8
    offsets = [widget.dataNidOffset] + [offset for field, label, offset in widget.channel_fields()]
    assert max(offsets) < widget.nodesPerChannel
    widget.destroy()


def test_invalid_channel_offsets_fail_before_writes(setup):
    widget = setup.setup_builder.get_object(':input_01')
    widget.nodesPerChannel = 3
    with pytest.raises(ValueError, match='offsets'):
        widget.setupChannels()


def test_out_of_range_properties_do_not_silently_use_defaults(device, tmp_path):
    form = tmp_path / 'invalid.glade'
    form.write_text('''<glade-interface><widget class="GtkWindow" id="window"><child>
        <widget class="MDSplusDigChansWidget" id=":input_01">
        <property name="numChannels">1001</property>
        </widget></child></widget></glade-interface>''')
    with pytest.raises(GladeCompatibilityError, match='Out-of-range numChannels'):
        load_device_setup(form, device)
