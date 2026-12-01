#
# Copyright (c) 2017, Massachusetts Institute of Technology All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# Redistributions of source code must retain the above copyright notice, this
# list of conditions and the following disclaimer.
#
# Redistributions in binary form must reproduce the above copyright notice, this
# list of conditions and the following disclaimer in the documentation and/or
# other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
#

"""Load legacy libglade device forms without changing their source files.

Public API: convert_glade(xml) and load_device_setup(filename, device_node,
root_id=None). GTK widgets must be created and accessed on the main thread.
"""
from pathlib import Path
import threading
import xml.etree.ElementTree as ET
from typing import Callable, Mapping, Optional, Union
from MDSplus import TreeNode

from ._gtk import Gtk, GObject
from .mdspluswidget import MDSplusWidget


class GladeCompatibilityError(ValueError):
    """A legacy form cannot be converted or instantiated faithfully."""


def convert_glade(xml: str) -> str:
    """Return GtkBuilder XML for a libglade or GtkBuilder document.

    Preserve IDs, expressions, blank option values and packing. Unsupported
    elements fail explicitly. This is a format adapter, not a GTK 2 emulator.
    """
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise GladeCompatibilityError(str(exc)) from exc
    if root.tag == 'interface':
        return xml
    if root.tag != 'glade-interface':
        raise GladeCompatibilityError('Expected glade-interface or interface')
    root.tag = 'interface'
    ET.SubElement(root, 'requires', lib='gtk+', version='3.0')
    allowed = {'interface', 'requires', 'widget', 'property', 'child',
               'packing', 'signal', 'placeholder', 'accessibility',
               'atkproperty', 'atkaction', 'accelerator'}
    for element in root.iter():
        if element.tag not in allowed:
            raise GladeCompatibilityError('Unsupported element <%s>' % element.tag)
        if element.tag == 'widget':
            element.tag = 'object'
    # Some old forms repeat decorative container IDs. Builder requires unique
    # IDs. Preserve binding IDs and reject ambiguous references; rename only
    # unreferenced, ordinary layout widgets.
    seen = set()
    referenced = {e.get('object') for e in root.iter('signal') if e.get('object')}
    referenced.update((e.text or '').strip() for e in root.iter('property'))
    for obj in root.iter('object'):
        ident = obj.get('id')
        if not ident:
            raise GladeCompatibilityError('Legacy widgets must have an ID')
        if ident in seen:
            if ident in referenced or obj.get('class') not in {'GtkVBox', 'GtkHBox', 'GtkTable', 'GtkLabel'}:
                raise GladeCompatibilityError('Ambiguous duplicate object ID %s' % ident)
            count = 2
            replacement = '%s_legacy_%d' % (ident, count)
            while replacement in seen or any(e.get('id') == replacement for e in root.iter('object')):
                count += 1
                replacement = '%s_legacy_%d' % (ident, count)
            obj.set('id', replacement)
            ident = replacement
        seen.add(ident)
    # libglade's ComboBox "items" is not a GTK 3 property. The MDSplus
    # option widget deliberately exposes its own items string property.
    for obj in root.iter('object'):
        kind = obj.get('class', '')
        ident = obj.get('id', '<unnamed>')
        if kind == 'GtkComboBox':
            obj.set('class', 'GtkComboBoxText')
        for prop in list(obj.findall('property')):
            if prop.get('name') == 'tooltip':
                prop.set('name', 'tooltip-text')
            if prop.get('name') == 'items' and kind == 'GtkComboBox':
                items = ET.SubElement(obj, 'items')
                for line in (prop.text or '').split('\n'):
                    item = ET.SubElement(items, 'item', **{
                        k: v for k, v in prop.attrib.items() if k != 'name'})
                    item.text = line
                obj.remove(prop)
            elif prop.get('name') == 'events' and not (prop.text or '').strip():
                obj.remove(prop)
        # Reject property duplicates rather than silently choosing a value.
        names = [p.get('name') for p in obj.findall('property')]
        if len(names) != len(set(names)):
            raise GladeCompatibilityError('Duplicate property on %s (%s)' % (ident, kind))
    return ET.tostring(root, encoding='unicode')


def _validate_numeric_properties(root):
    # GObject may warn and replace out-of-range values with defaults. A device
    # form must fail instead of silently selecting a different node/count.
    for obj in root.iter('object'):
        kind = obj.get('class', '')
        if not kind.startswith('MDSplus'):
            continue
        try:
            gtype = GObject.type_from_name(kind)
        except RuntimeError:
            continue  # GtkBuilder will report an unknown widget class.
        specs = {spec.name: spec for spec in GObject.list_properties(gtype)}
        for prop in obj.findall('property'):
            spec = specs.get(prop.get('name', '').replace('_', '-'))
            if spec is not None and spec.value_type.name in {
                    'gint', 'guint', 'gint64', 'guint64',
                    'glong', 'gulong', 'gchar', 'guchar'}:
                try:
                    value = int((prop.text or '').strip())
                except ValueError as exc:
                    raise GladeCompatibilityError('Invalid integer %s on %s' %
                                                  (prop.get('name'), obj.get('id'))) from exc
                if not spec.minimum <= value <= spec.maximum:
                    raise GladeCompatibilityError('Out-of-range %s on %s' %
                                                  (prop.get('name'), obj.get('id')))


def load_device_setup(filename: Union[str, Path], device_node: TreeNode,
                      root_id: Optional[str] = None,
                      handlers: Optional[Mapping[str, Callable]] = None) -> Gtk.Window:
    """Load a form, bind its original IDs to a device, reset and return a window.

    The returned window owns its builder as ``setup_builder``. No tree records
    are written while loading. Raises on conversion, GTK or reset failures.
    """
    if threading.current_thread() is not threading.main_thread():
        raise RuntimeError('Device setup must be loaded on the GTK main thread')
    if not Gtk.init_check()[0]:
        raise RuntimeError('GTK 3 could not connect to a display')
    filename = Path(filename)
    builder = Gtk.Builder()
    # PyGObject normally logs Python property/constructor exceptions instead
    # of propagating them through add_from_string. Validate below as well.
    try:
        xml = convert_glade(filename.read_text(encoding='utf-8'))
        root = ET.fromstring(xml)
        _validate_numeric_properties(root)
        required_handlers = {signal.get('handler') for signal in root.iter('signal')}
        if required_handlers and (handlers is None or any(
                not callable(handlers.get(name)) for name in required_handlers)):
            raise GladeCompatibilityError('Provide callable handlers for: %s' %
                                          ', '.join(sorted(str(name) for name in required_handlers)))
        builder.add_from_string(xml)
        if required_handlers:
            builder.connect_signals(handlers)
        if root_id is None:
            windows = [o for o in builder.get_objects() if isinstance(o, Gtk.Window)]
            if len(windows) != 1:
                raise GladeCompatibilityError('Specify root_id when a form has multiple windows')
            window = windows[0]
        else:
            window = builder.get_object(root_id)
        if not isinstance(window, Gtk.Window):
            raise GladeCompatibilityError('Setup root %r is not a GtkWindow' % root_id)
        window.device_node = device_node
        window.setup_builder = builder
        for obj in builder.get_objects():
            if isinstance(obj, MDSplusWidget):
                name = Gtk.Buildable.get_name(obj)
                obj.set_name(name)
                # Force node resolution before showing a partially bound form.
                obj.node
        if not MDSplusWidget.doToAll(window, 'reset'):
            raise GladeCompatibilityError('Unable to reset device setup %s' % filename)
        return window
    except Exception as exc:
        for obj in builder.get_objects():
            if isinstance(obj, Gtk.Window):
                obj.destroy()
        raise GladeCompatibilityError('%s: %s' % (filename, exc)) from exc


_standalone_loop_running = False


def setup_window_closed(window: Gtk.Window) -> None:
    """Quit an owned standalone loop after the last setup closes.

    An embedding application's main loop is never stopped by this callback.
    """
    remaining = [w for w in Gtk.Window.list_toplevels()
                 if w is not window and w.get_visible() and hasattr(w, 'device_node')]
    if _standalone_loop_running and not remaining:
        Gtk.main_quit()


def wait_for_setups() -> None:
    """Run an owned GTK loop on the main thread until setup windows close."""
    global _standalone_loop_running
    if threading.current_thread() is not threading.main_thread():
        raise RuntimeError('waitForSetups must run on the GTK main thread')
    if Gtk.main_level():
        raise RuntimeError('An existing GTK main loop already owns the setups')
    if any(w.get_visible() and hasattr(w, 'device_node')
           for w in Gtk.Window.list_toplevels()):
        _standalone_loop_running = True
        try:
            Gtk.main()
        finally:
            _standalone_loop_running = False
