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

from .mdspluswidget import compile_expression
from ._gtk import Gtk, GObject
from .mdspluswidget import MDSplusWidget
from .mdspluserrormsg import MDSplusErrorMsg
from .mdsplusexpr import MDSplusExprWidget
import sys


class props(object):
    __gproperties__ = {
        'putOnApply': (GObject.TYPE_BOOLEAN, 'putOnApply', 'put when apply button pressed', True, GObject.ParamFlags.READWRITE),
        'nidOffset': (GObject.TYPE_INT, 'nidOffset', 'Offset of nid in tree', -1, 100000, -1, GObject.ParamFlags.READWRITE),
        'values': (GObject.TYPE_STRING, 'values', 'Value expressions', '', GObject.ParamFlags.READWRITE),
        'items': (GObject.TYPE_STRING, 'items', 'Choice labels', '', GObject.ParamFlags.READWRITE),
    }


class MDSplusNidOptionWidget(props, MDSplusWidget, Gtk.ComboBoxText):

    __gtype_name__ = 'MDSplusNidOptionWidget'
    __gproperties__ = props.__gproperties__

    def __init__(self):
        Gtk.ComboBoxText.__init__(self)
        MDSplusWidget.__init__(self)
        self.items = ''
        self.values = ''
        self._resetting = False
        self.connect("changed", self.choice_changed)

    def xdbox_cancel(self, button):
        self.xdbox.set_modal(False)
        self.xdbox.expr.set_text(self.node_value())
        button.get_toplevel().hide()

    def xdbox_close(self, button):
        try:
            self.getValue()
            self.xdbox.set_modal(False)
            button.get_toplevel().hide()
        except:
            pass

    def xdbox_redo(self, button):
        self.xdbox.expr.set_text(self.node_value())

    def choice_changed(self, combo):
        if self._resetting or self.get_active_text() != 'Computed':
            return
        if not hasattr(self, 'xdbox'):
            self.initXdbox()
        self.xdbox.show_all()
        self.xdbox.present()

    def node_value(self):
        value = self.record
        if value is None:
            value = ''
        else:
            value = str(value.decompile())
        return value

    def fixValues(self):
        self.values = [value.replace('<DEVTOP>', str(self.devnode))
                       for value in self.values]

    def updateItems(self):
        self.remove_all()
        labels = self.items.split('\n')
        if isinstance(self.values, str):
            self.values = self.values.split('\n')
        if len(labels) != len(self.values):
            raise ValueError("Choice labels and values have different lengths for %s" % self.get_name())
        self.fixValues()
        for label in labels:
            self.append_text(label)
        self.append_text('Computed')

    def initXdbox(self):
        self.xdbox = Gtk.Window()
        self.xdbox.set_transient_for(self.get_toplevel())
        self.xdbox.set_destroy_with_parent(True)
        self.xdbox.connect("delete-event", lambda window, event: window.hide_on_delete())
        self.xdbox.setup_tree = self.node.tree
        try:
            self.xdbox.set_title(str(self.node))
        except:
            pass
        vbox = Gtk.VBox()
        self.xdbox.expr = MDSplusExprWidget()
        vbox.pack_start(self.xdbox.expr, True, True, 20)
        close = Gtk.Button(label="_Close", use_underline=True)
        close.connect("clicked", self.xdbox_close)
        redo = Gtk.Button(label="_Reset", use_underline=True)
        redo.connect("clicked", self.xdbox_redo)
        cancel = Gtk.Button(label="_Cancel", use_underline=True)
        cancel.connect("clicked", self.xdbox_cancel)
        hbox = Gtk.HBox()
        hbox.pack_start(close, False, False, 20)
        hbox.pack_start(redo, False, False, 20)
        hbox.pack_start(cancel, False, False, 20)
        vbox.pack_start(hbox, False, False, 20)
        self.xdbox.add(vbox)
        self.xdbox.expr.set_text(self.node_value())

    def reset(self):
        value = self.node_value()
        self._resetting = True
        try:
            if not hasattr(self, 'has_been_initialized'):
                self.updateItems()
                self.has_been_initialized = True
            self.set_active(len(self.values))
            for idx, expression in enumerate(self.values):
                candidate = compile_expression(self, expression).decompile() if expression else ''
                if value == str(candidate):
                    self.set_active(idx)
                    break
            if hasattr(self, 'xdbox'):
                self.xdbox.expr.set_text(value)
        finally:
            self._resetting = False

    def getValue(self):
        idx = self.get_active()
        if 0 <= idx < len(self.values):
            value = self.values[idx]
        elif hasattr(self, 'xdbox'):
            value = self.xdbox.expr.get_text()
        else:
            value = self.node_value()
        if value == '':
            return None
        else:
            try:
                return compile_expression(self, value)
            except Exception:
                MDSplusErrorMsg('Invalid value', 'Invalid value specified.\n\n%s\n\n%s' % (
                    value, sys.exc_info()))
                raise

    value = property(getValue)


GObject.type_register(MDSplusNidOptionWidget)
